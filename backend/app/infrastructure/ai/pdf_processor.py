from __future__ import annotations

import asyncio
import logging
import re

from app.core.interfaces.pdf_processor import ExtractedChunk, PdfProcessor

logger = logging.getLogger(__name__)

WORDS_PER_MINUTE = 200


class LocalPdfProcessor(PdfProcessor):
    """PDF processor using PyMuPDF for text extraction and
    a simple word-boundary chunking strategy."""

    async def extract_text(self, file_content: bytes) -> str:
        return await asyncio.to_thread(self._sync_extract, file_content)

    async def chunk_text(
        self,
        text: str,
        max_chunk_words: int = 400,
        overlap_words: int = 50,
    ) -> list[ExtractedChunk]:
        return await asyncio.to_thread(
            self._sync_chunk, text, max_chunk_words, overlap_words
        )

    @staticmethod
    def _sync_extract(file_content: bytes) -> str:
        import fitz  # PyMuPDF — imported here so the dep is only needed at runtime

        doc = fitz.open(stream=file_content, filetype="pdf")
        pages: list[str] = []
        for page in doc:
            pages.append(page.get_text("text"))
        doc.close()

        text = "\n\n".join(pages)
        text = re.sub(r"\n{3,}", "\n\n", text)
        return text.strip()

    @staticmethod
    def _sync_chunk(
        text: str, max_chunk_words: int, overlap_words: int
    ) -> list[ExtractedChunk]:
        paragraphs = re.split(r"\n{2,}", text)
        paragraphs = [p.strip() for p in paragraphs if p.strip()]

        chunks: list[ExtractedChunk] = []
        current_words: list[str] = []
        chunk_index = 0

        for para in paragraphs:
            words = para.split()
            current_words.extend(words)

            if len(current_words) >= max_chunk_words:
                chunk_text = " ".join(current_words)
                chunks.append(_make_chunk(chunk_text, chunk_index))
                chunk_index += 1

                if overlap_words > 0:
                    current_words = current_words[-overlap_words:]
                else:
                    current_words = []

        if current_words:
            chunk_text = " ".join(current_words)
            if chunks and len(current_words) < max_chunk_words // 4:
                prev = chunks[-1]
                merged = prev.content + " " + chunk_text
                chunks[-1] = _make_chunk(merged, prev.order_index)
            else:
                chunks.append(_make_chunk(chunk_text, chunk_index))

        return chunks


def _make_chunk(text: str, index: int) -> ExtractedChunk:
    word_count = len(text.split())
    reading_seconds = max(60, int(word_count / WORDS_PER_MINUTE * 60))

    first_line = text.split("\n")[0][:80].strip()
    title = first_line if first_line else f"Section {index + 1}"

    return ExtractedChunk(
        title=title,
        content=text,
        order_index=index,
        reading_time_seconds=reading_seconds,
        key_points=[],
    )
