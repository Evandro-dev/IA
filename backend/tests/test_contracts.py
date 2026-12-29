"""Reference contracts from c61824f. Review changes alongside migrations or API changes."""

import json
import subprocess
import sys
import unittest
from pathlib import Path

from sqlalchemy.dialects.postgresql import dialect
from sqlalchemy.schema import CreateIndex, CreateTable

from app.db.models import metadata
from app.entrypoints.main import create_app

FIXTURES = Path(__file__).parent / "contracts"


def persistence_contract():
    pg = dialect()
    return {
        name: {
            "ddl": str(CreateTable(table).compile(dialect=pg)).strip(),
            "indexes": sorted(str(CreateIndex(idx).compile(dialect=pg)) for idx in table.indexes),
        }
        for name, table in sorted(metadata.tables.items())
    }


class ContractTests(unittest.TestCase):
    def test_public_contract(self):
        expected = json.loads((FIXTURES / "openapi.json").read_text(encoding="utf8"))
        actual = create_app().openapi()
        self.assertEqual(list(expected["paths"]), list(actual["paths"]))
        for section, items in expected.items():
            with self.subTest(section=section):
                if isinstance(items, dict):
                    self.assertEqual(items.keys(), actual[section].keys())
                    for key, value in items.items():
                        with self.subTest(key=key):
                            self.assertEqual(value, actual[section][key])
                else:
                    self.assertEqual(items, actual[section])
        self.assertEqual(expected.keys(), actual.keys())

    def test_alembic_registry_in_clean_process(self):
        # Importing the app first can conceal missing model imports in Alembic.
        command = (
            "import json,sys;from app.db.models import metadata;"
            "assert 'app.entrypoints.main' not in sys.modules;"
            "print(json.dumps(sorted(metadata.tables)))"
        )
        result = subprocess.run(
            [sys.executable, "-B", "-c", command],
            capture_output=True,
            text=True,
            check=True,
            cwd=FIXTURES.parents[1],
            timeout=25,
        )
        expected = json.loads((FIXTURES / "postgres.json").read_text(encoding="utf8"))
        self.assertEqual(json.loads(result.stdout), sorted(expected))

    def test_tables_constraints_and_indexes(self):
        expected = json.loads((FIXTURES / "postgres.json").read_text(encoding="utf8"))
        actual = persistence_contract()
        self.assertEqual(expected.keys(), actual.keys())
        for name, entry in expected.items():
            with self.subTest(table=name):
                self.assertEqual(entry, actual[name])
