from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass
class ExtractedChunk:
    """A single chunk produced by splitting a document."""

    title: str
    content: str
    order_index: int
    reading_time_seconds: int
    key_points: list[str]


class PdfProcessor(ABC):
    """Abstraction over PDF text extraction and chunking.

    Phase 1: local PyMuPDF.
    Phase 2: cloud-based document intelligence (Azure, AWS Textract).
    """

    @abstractmethod
    async def extract_text(self, file_content: bytes) -> str: ...

    @abstractmethod
    async def chunk_text(
        self,
        text: str,
        max_chunk_words: int = 400,
        overlap_words: int = 50,
    ) -> list[ExtractedChunk]: ...
