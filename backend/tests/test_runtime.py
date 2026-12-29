import asyncio
import unittest
from unittest.mock import AsyncMock, patch

from pydantic import SecretStr

from app.core import runtime
from app.core.config import Settings


class RuntimeTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        # No environment files, sockets or real SDK clients in lifecycle tests.
        self.cfg = Settings.model_construct(
            work_mode="test", openai_enabled=True, openai_api_key=SecretStr("test-only")
        )
        self.engine = AsyncMock()
        self.cache = AsyncMock()
        self.client = AsyncMock()
        self.enterContext(
            patch.object(runtime, "create_database", return_value=(self.engine, object()))
        )
        self.create_cache = self.enterContext(
            patch.object(runtime, "create_cache", return_value=self.cache)
        )
        self.create_client = self.enterContext(
            patch.object(runtime, "AsyncOpenAI", return_value=self.client)
        )

    async def test_provider_close_failure_still_releases_cache_and_database(self):
        self.client.close.side_effect = OSError("provider close")
        with self.assertRaisesRegex(OSError, "provider close"):
            async with runtime.resources(self.cfg) as rt:
                self.assertIs(rt.ai, self.client)
        self.client.close.assert_awaited_once_with()
        self.cache.aclose.assert_awaited_once_with()
        self.engine.dispose.assert_awaited_once_with()

    async def test_cache_close_failure_still_disposes_engine(self):
        self.cache.aclose.side_effect = OSError("cache close")
        with self.assertRaisesRegex(OSError, "cache close"):
            async with runtime.resources(self.cfg):
                pass
        self.client.close.assert_awaited_once_with()
        self.engine.dispose.assert_awaited_once_with()

    async def test_partial_startup_disposes_only_initialized_resources(self):
        self.create_cache.side_effect = OSError("cache startup")
        with self.assertRaisesRegex(OSError, "cache startup"):
            async with runtime.resources(self.cfg):
                self.fail("startup should have failed")
        self.create_client.assert_not_called()
        self.cache.aclose.assert_not_awaited()
        self.engine.dispose.assert_awaited_once_with()

    async def test_cancellation_in_mock_mode_releases_storage_without_openai(self):
        cfg = Settings.model_construct(work_mode="test", ai_provider="mock", openai_enabled=False)
        with self.assertRaises(asyncio.CancelledError):
            async with runtime.resources(cfg) as rt:
                self.assertIsNone(rt.provider)
                raise asyncio.CancelledError
        self.create_client.assert_not_called()
        self.cache.aclose.assert_awaited_once_with()
        self.engine.dispose.assert_awaited_once_with()
