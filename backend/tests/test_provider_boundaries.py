"""Provider contract regression tests. All transports are in memory."""

import unittest
from io import BytesIO
from types import SimpleNamespace
from unittest.mock import MagicMock

from app.ai.catalog import ASTRA, SOL
from app.ai.files import upload
from app.domain.exceptions import Fault
from app.domain.files import validate_documents
from app.domain.gif import require_static_gif

HEADER = bytes.fromhex("474946383961 01000100 800000 000000 ffffff")
FRAME = bytes.fromhex("2c000000000100010000 0202440100")


class ProviderBoundaries(unittest.TestCase):
    def test_long_context_includes_cache_and_output(self):
        for model, short, long, cached in (
            (ASTRA, 2_176_400, 4_352_616, 3_326_000),
            (SOL, 544_100, 1_088_154, 831_500),
        ):
            with self.subTest(model=model.id):
                self.assertEqual(model.estimate(272_000, 0, 0, 10), short)
                self.assertEqual(model.estimate(272_001, 0, 0, 10), long)
                self.assertEqual(model.estimate(300_000, 100_000, 10_000, 100), cached)

    def test_document_limit_distinguishes_image_and_sum(self):
        image = SimpleNamespace(mime="image/png", size=5_000_000)
        pdf = SimpleNamespace(mime="application/pdf", size=25_000_000)
        validate_documents([pdf, pdf, image])
        for batch in (
            [pdf, pdf, SimpleNamespace(mime="text/plain", size=1)],
            [SimpleNamespace(mime="application/pdf", size=50_000_000)],
        ):
            with self.assertRaises(Fault) as caught:
                validate_documents(batch)
            self.assertEqual(caught.exception.status, 413)

    def test_gif_skips_extensions_and_color_tables_and_rewinds(self):
        comment = b"\x21\xfe\x03\x2c\x3b\x21\x00"
        local = FRAME[:9] + b"\x80" + bytes.fromhex("000000 ffffff") + FRAME[10:]
        for frame in (FRAME, local):
            stream = BytesIO(HEADER + comment + frame + comment + b";")
            require_static_gif(stream)
            self.assertEqual(stream.tell(), 0)

    def test_gif_rejects_ambiguous_truncated_and_animated_data(self):
        for blob in (
            b"GIF8",
            HEADER + b";",
            HEADER + FRAME,
            HEADER + FRAME[:8],
            HEADER + FRAME + FRAME + b";",
            HEADER + FRAME + b";junk",
            HEADER + b"\x21\xfe\x05abc",
            HEADER + FRAME[:-2] + b";",
        ):
            with self.subTest(length=len(blob)):
                stream = BytesIO(blob)
                with self.assertRaises(Fault) as caught:
                    require_static_gif(stream)
                self.assertEqual(caught.exception.status, 415)
                self.assertEqual(stream.tell(), 0)


class ProviderUpload(unittest.IsolatedAsyncioTestCase):
    async def test_file_outside_remote_limit_never_reaches_transport(self):
        client = MagicMock()
        for size in (0, 512_000_001):
            with self.assertRaises(Fault) as caught:
                await upload(client, BytesIO(b"test"), "test.txt", "text/plain", size)
            self.assertEqual(caught.exception.status, 413)
        client.files.create.assert_not_called()
