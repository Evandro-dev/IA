from anyio import CancelScope
from starlette.responses import StreamingResponse
from starlette.types import Send


class ManagedStream(StreamingResponse):
    async def stream_response(self, send: Send) -> None:
        try:
            await super().stream_response(send)
        finally:
            with CancelScope(shield=True):
                close = getattr(self.body_iterator, "aclose", None)
                if close:
                    await close()
