import ast
import importlib
import pkgutil
import unittest
from importlib.util import resolve_name
from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parents[1]
APP_ROOT = BACKEND_ROOT / "app"


def iter_backend_modules():
    yield "app"
    for module in pkgutil.walk_packages([str(APP_ROOT)], prefix="app."):
        yield module.name


def iter_python_files():
    for path in APP_ROOT.rglob("*.py"):
        if "__pycache__" not in path.parts:
            yield path


def module_name_for_init(init_file: Path) -> str:
    package_path = init_file.parent.relative_to(BACKEND_ROOT)
    return ".".join(package_path.parts)


def imported_modules(path: Path):
    package = ".".join(path.parent.relative_to(BACKEND_ROOT).parts)
    for node in ast.walk(ast.parse(path.read_text(encoding="utf8"))):
        if isinstance(node, ast.Import):
            for alias in node.names:
                yield alias.name
        elif isinstance(node, ast.ImportFrom):
            source = resolve_name("." * node.level + (node.module or ""), package)
            yield source
            for alias in node.names:
                yield source + "." + alias.name


class ArchitectureIntegrityTests(unittest.TestCase):
    def test_every_backend_module_imports(self):
        failures = []
        for module_name in iter_backend_modules():
            try:
                importlib.import_module(module_name)
            except (
                ImportError,
                AttributeError,
                ValueError,
                TypeError,
                RuntimeError,
            ) as exc:  # pragma: no cover - failure report path
                failures.append(f"{module_name}: {type(exc).__name__}: {exc}")

        self.assertEqual(failures, [])

    def test_init_barrels_import_as_packages(self):
        failures = []
        for init_file in APP_ROOT.rglob("__init__.py"):
            module_name = module_name_for_init(init_file)
            try:
                importlib.import_module(module_name)
            except (
                ImportError,
                AttributeError,
                ValueError,
                TypeError,
                RuntimeError,
            ) as exc:  # pragma: no cover - failure report path
                failures.append(f"{module_name}: {type(exc).__name__}: {exc}")

        self.assertEqual(failures, [])

    def test_public_exports_are_bound_and_unique(self):
        failures = []
        for module_name in iter_backend_modules():
            module = importlib.import_module(module_name)
            exported = getattr(module, "__all__", None)
            if exported is None:
                continue
            if not isinstance(exported, (list, tuple)):
                failures.append(f"{module_name}: __all__ must be list or tuple")
                continue

            seen = set()
            duplicates = []
            for name in exported:
                if name in seen:
                    duplicates.append(name)
                seen.add(name)
                if not isinstance(name, str):
                    failures.append(f"{module_name}: non-string export {name!r}")
                elif not hasattr(module, name):
                    failures.append(f"{module_name}: exported name is not bound: {name}")
            if duplicates:
                failures.append(f"{module_name}: duplicate exports: {sorted(set(duplicates))}")

        self.assertEqual(failures, [])

    def test_domain_is_independent_of_transport_and_storage(self):
        for path in (APP_ROOT / "domain").rglob("*.py"):
            for name in imported_modules(path):
                self.assertNotIn(
                    name.split(".")[0], {"fastapi", "sqlalchemy", "redis", "openai"}, path
                )
                self.assertFalse(
                    name.startswith(
                        (
                            "app.api",
                            "app.infra",
                            "app.db",
                            "app.services",
                            "app.core",
                            "app.entrypoints",
                            "app.schemas",
                        )
                    ),
                    (path, name),
                )

    def test_layer_boundaries(self):
        transport = (
            "fastapi",
            "starlette",
            "app.api",
            "app.entrypoints",
            "app.core.auth",
            "app.core.cors",
            "app.core.dependencies",
            "app.core.exceptions",
            "app.core.middlewares",
        )
        forbidden = {
            "services": transport,
            "entrypoints": ("app.db.models", "app.db.repositories"),
            "db": (*transport, "app.infra", "app.services", "app.schemas", "app.ai"),
            "schemas": (
                *transport,
                "app.infra",
                "app.services",
                "app.db",
                "sqlalchemy",
                "redis",
                "openai",
            ),
            "api": (
                "app.db",
                "sqlalchemy",
                "app.entrypoints",
                "app.infra",
                "app.policies",
                "app.ai",
            ),
            "infra": (*transport, "app.services", "app.db", "sqlalchemy"),
            "ai": (*transport, "app.services", "app.db", "sqlalchemy"),
            "policies": (*transport, "app.services", "app.db", "app.infra", "sqlalchemy"),
            "domain": (*transport, "app.policies", "app.ai"),
        }
        failures = []
        for path in iter_python_files():
            relative = path.relative_to(APP_ROOT)
            layer = relative.parts[0]
            blocked = forbidden.get(layer, ())
            if layer == "core":
                blocked = ("app.api", "app.entrypoints")
                if relative.as_posix() != "core/dependencies.py":
                    blocked += ("app.services",)
                if relative.as_posix() == "core/security.py":
                    blocked += transport
            for name in imported_modules(path):
                for prefix in blocked:
                    if name == prefix or name.startswith(prefix + "."):
                        failures.append((path.relative_to(APP_ROOT), name))
        self.assertEqual(failures, [])

    def test_services_use_repositories_for_queries(self):
        failures = []
        operations = {
            "execute",
            "get",
            "scalar",
            "scalars",
            "stream",
            "stream_scalars",
            "add",
            "delete",
            "add_all",
        }
        for path in (APP_ROOT / "services").rglob("*.py"):
            for name in imported_modules(path):
                if name in {
                    "sqlalchemy.select",
                    "sqlalchemy.insert",
                    "sqlalchemy.delete",
                    "sqlalchemy.update",
                    "sqlalchemy.text",
                    "sqlalchemy.dialects.postgresql.insert",
                }:
                    failures.append((path.name, 0, name))
            for node in ast.walk(ast.parse(path.read_text(encoding="utf8"))):
                if (
                    isinstance(node, ast.Call)
                    and isinstance(node.func, ast.Attribute)
                    and ast.unparse(node.func.value) in {"db", "session"}
                    and node.func.attr in operations
                ):
                    failures.append((path.name, node.lineno, node.func.attr))
        self.assertEqual(failures, [])

    def test_repositories_leave_transaction_control_to_services(self):
        operations = {"begin", "begin_nested", "flush", "commit", "rollback"}
        for path in (APP_ROOT / "db" / "repositories").rglob("*.py"):
            tree = ast.parse(path.read_text(encoding="utf8"))
            for node in ast.walk(tree):
                if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
                    self.assertNotIn(node.func.attr, operations, (path, node.lineno))

    def test_database_models_do_not_execute_queries(self):
        for path in (APP_ROOT / "db" / "models").rglob("*.py"):
            tree = ast.parse(path.read_text(encoding="utf8"))
            for node in ast.walk(tree):
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    self.assertNotIn(
                        "property", [ast.unparse(d) for d in node.decorator_list], path
                    )
                if isinstance(node, ast.Call):
                    self.assertNotIn(
                        ast.unparse(node.func), {"select", "update", "delete", "insert"}, path
                    )

    def test_application_root_only_contains_packages(self):
        self.assertEqual([p.name for p in APP_ROOT.glob("*.py")], ["__init__.py"])
        for file in iter_python_files():
            for name in imported_modules(file):
                self.assertNotIn(
                    name,
                    {
                        "app.main",
                        "app.manage",
                        "app.worker",
                        "app.config",
                        "app.auth",
                        "app.infra.resources",
                        "app.infra.models",
                        "app.infra.identity_models",
                        "app.domain.contracts",
                    },
                    file,
                )

    def test_no_duplicate_import_statements(self):
        failures = []
        for path in iter_python_files():
            tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
            seen = {}
            for node in ast.walk(tree):
                keys = []
                if isinstance(node, ast.Import):
                    keys = [("import", alias.name, alias.asname or "") for alias in node.names]
                elif isinstance(node, ast.ImportFrom):
                    keys = [
                        (
                            "from",
                            node.level,
                            node.module or "",
                            alias.name,
                            alias.asname or "",
                        )
                        for alias in node.names
                    ]

                for key in keys:
                    if key in seen:
                        relative = path.relative_to(BACKEND_ROOT)
                        failures.append(
                            f"{relative}:{getattr(node, 'lineno', 0)} duplicates line {seen[key]} import {key}"
                        )
                    else:
                        seen[key] = getattr(node, "lineno", 0)

        self.assertEqual(failures, [])


if __name__ == "__main__":
    unittest.main()
