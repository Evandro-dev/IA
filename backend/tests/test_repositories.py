import asyncio
from unittest.mock import patch

from sqlalchemy import func, select

from app.db.models import Audit
from app.db.repositories.accounts import require_account
from tests.test_platform import PlatformFixture


class PreferencesTransactions(PlatformFixture):
    async def snapshot(self):
        async with self.rt.db() as db:
            account = await require_account(db, self.account.id)
            changes = await db.scalar(
                select(func.count(Audit.id)).where(
                    Audit.owner == self.account.id, Audit.event == "settings.updated"
                )
            )
            return account.preferences, account.preferences_version, changes

    async def test_failed_audit_rolls_back_preferences(self):
        await self.login()
        before = await self.snapshot()
        with patch(
            "app.services.identity.preferences.record", side_effect=RuntimeError("unavailable")
        ):
            result = await self.client.put("settings", json={"mode": "thinking"})
        self.assertEqual(result.status_code, 500)
        self.assertEqual(await self.snapshot(), before)

    async def test_concurrent_updates_preserve_versions_and_audit(self):
        await self.login()
        _, version, _ = await self.snapshot()
        requests = [
            self.client.put("settings", json={"mode": mode}) for mode in ("fast", "thinking")
        ]
        responses = await asyncio.gather(*requests)
        self.assertEqual([r.status_code for r in responses], [200, 200])
        data, updated, events = await self.snapshot()
        self.assertIn(data["mode"], {"fast", "thinking"})
        self.assertEqual(updated, version + 2)
        self.assertEqual(events, 2)
