import ast
import importlib
import os
import pkgutil
import sys
import unittest
from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parents[1]
APP_ROOT = BACKEND_ROOT / "app"
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

os.environ["OPENAI_API_KEY"] = "test-key-local-only"
os.environ.setdefault("OPENAI_POLICY_EMBEDDING_BACKEND", "hashing")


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


class ArchitectureIntegrityTests(unittest.TestCase):
    def test_every_backend_module_imports(self):
        failures = []
        for module_name in iter_backend_modules():
            try:
                importlib.import_module(module_name)
            except Exception as exc:  # pragma: no cover - failure report path
                failures.append(f"{module_name}: {type(exc).__name__}: {exc}")

        self.assertEqual(failures, [])

    def test_init_barrels_import_as_packages(self):
        failures = []
        for init_file in APP_ROOT.rglob("__init__.py"):
            module_name = module_name_for_init(init_file)
            try:
                importlib.import_module(module_name)
            except Exception as exc:  # pragma: no cover - failure report path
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

    def test_package_directories_keep_single_responsibility(self):
        failures = []
        for directory in APP_ROOT.rglob("*"):
            if not directory.is_dir() or "__pycache__" in directory.parts:
                continue
            real_files = [
                path.name
                for path in directory.glob("*.py")
                if path.name != "__init__.py"
            ]
            if len(real_files) > 1:
                relative = directory.relative_to(BACKEND_ROOT)
                failures.append(f"{relative}: {', '.join(sorted(real_files))}")

        self.assertEqual(failures, [])

    def test_no_duplicate_import_statements(self):
        failures = []
        for path in iter_python_files():
            tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
            seen = {}
            for node in ast.walk(tree):
                keys = []
                if isinstance(node, ast.Import):
                    keys = [
                        ("import", alias.name, alias.asname or "")
                        for alias in node.names
                    ]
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
                            f"{relative}:{node.lineno} duplicates line {seen[key]} import {key}"
                        )
                    else:
                        seen[key] = node.lineno

        self.assertEqual(failures, [])


if __name__ == "__main__":
    unittest.main()
