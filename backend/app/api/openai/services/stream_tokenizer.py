from __future__ import annotations

from dataclasses import dataclass
from typing import Optional, List
import re


@dataclass(slots=True)
class FenceEvent:
    type: str                   # "text" | "open" | "delta" | "close"
    text: Optional[str] = None
    block_id: Optional[str] = None
    language: Optional[str] = None


class FenceTokenizer:
    """
    Tokeniza texto em streaming e separa fences markdown em eventos.

    Regras suportadas:
    - abertura: linha iniciando com ``` ou ~~~
    - linguagem opcional na mesma linha, ex: ```python
    - fechamento: linha iniciando com o mesmo marcador (``` fecha ```; ~~~ fecha ~~~)
    - tolera chunks quebrados no meio da fence
    - no flush(), fecha bloco aberto automaticamente
    """

    _OPEN_RE = re.compile(
        r"^(?P<marker>`{3}|~{3})\s*(?P<lang>[A-Za-z0-9_+\-.]*)[^\n]*\n$"
    )

    def __init__(self) -> None:
        self.mode = "text"               # "text" | "code"
        self.at_line_start = True

        self.collecting_header = False
        self.header_buf = ""

        self.code_at_line_start = True
        self.collecting_close = False
        self.close_buf = ""

        self.marker: Optional[str] = None
        self.language: Optional[str] = None
        self.block_id: Optional[str] = None
        self._seq = 0

    def _next_block_id(self) -> str:
        self._seq += 1
        return f"code-{self._seq}"

    @staticmethod
    def _push(
        out: List[FenceEvent],
        ev_type: str,
        *,
        text: Optional[str] = None,
        block_id: Optional[str] = None,
        language: Optional[str] = None,
    ) -> None:
        if ev_type in {"text", "delta"} and not text:
            return

        if out:
            last = out[-1]
            if (
                last.type == ev_type
                and last.block_id == block_id
                and last.language == language
                and ev_type in {"text", "delta"}
            ):
                last.text = (last.text or "") + (text or "")
                return

        out.append(
            FenceEvent(
                type=ev_type,
                text=text,
                block_id=block_id,
                language=language,
            )
        )

    def _reset_code_state(self) -> None:
        self.mode = "text"
        self.at_line_start = True
        self.code_at_line_start = True
        self.collecting_close = False
        self.close_buf = ""
        self.marker = None
        self.language = None
        self.block_id = None

    def feed(self, chunk: str) -> List[FenceEvent]:
        out: List[FenceEvent] = []
        text_buf: List[str] = []
        code_buf: List[str] = []

        def flush_text() -> None:
            nonlocal text_buf
            if text_buf:
                self._push(out, "text", text="".join(text_buf))
                text_buf = []

        def flush_code() -> None:
            nonlocal code_buf
            if code_buf:
                self._push(
                    out,
                    "delta",
                    text="".join(code_buf),
                    block_id=self.block_id,
                )
                code_buf = []

        for ch in str(chunk or ""):
            if self.mode == "text":
                if self.collecting_header:
                    self.header_buf += ch

                    if ch == "\n":
                        m = self._OPEN_RE.match(self.header_buf)
                        if m:
                            flush_text()
                            self.marker = m.group("marker")
                            self.language = (m.group("lang") or "").strip() or None
                            self.block_id = self._next_block_id()

                            self._push(
                                out,
                                "open",
                                block_id=self.block_id,
                                language=self.language,
                            )

                            self.mode = "code"
                            self.code_at_line_start = True
                            self.at_line_start = True
                        else:
                            text_buf.append(self.header_buf)
                            self.at_line_start = True

                        self.collecting_header = False
                        self.header_buf = ""

                    continue

                if self.at_line_start and ch in ("`", "~"):
                    flush_text()
                    self.collecting_header = True
                    self.header_buf = ch
                    continue

                text_buf.append(ch)
                self.at_line_start = (ch == "\n")
                continue

            # mode == "code"
            if self.collecting_close:
                self.close_buf += ch

                if ch == "\n":
                    close_re = rf"^{re.escape(self.marker or '')}[ \t]*\n$"
                    if re.match(close_re, self.close_buf):
                        flush_code()
                        self._push(out, "close", block_id=self.block_id)
                        self._reset_code_state()
                    else:
                        code_buf.append(self.close_buf)
                        self.code_at_line_start = True
                        self.collecting_close = False
                        self.close_buf = ""

                continue

            if self.code_at_line_start and ch == (self.marker or "")[:1]:
                flush_code()
                self.collecting_close = True
                self.close_buf = ch
                continue

            code_buf.append(ch)
            self.code_at_line_start = (ch == "\n")

        flush_text()
        flush_code()
        return out

    def flush(self) -> List[FenceEvent]:
        out: List[FenceEvent] = []

        if self.mode == "text":
            if self.collecting_header and self.header_buf:
                self._push(out, "text", text=self.header_buf)
                self.collecting_header = False
                self.header_buf = ""
            return out

        # Se terminou no meio de uma linha candidata a fechamento
        if self.collecting_close and self.close_buf:
            close_re = rf"^{re.escape(self.marker or '')}[ \t]*$"
            if re.match(close_re, self.close_buf):
                self._push(out, "close", block_id=self.block_id)
            else:
                self._push(
                    out,
                    "delta",
                    text=self.close_buf,
                    block_id=self.block_id,
                )
                self._push(out, "close", block_id=self.block_id)
        else:
            # Fecha automaticamente bloco incompleto
            self._push(out, "close", block_id=self.block_id)

        self._reset_code_state()
        return out


__all__ = ["FenceEvent", "FenceTokenizer"]
