from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class PdfDocument:
    path: Path
    text: str
    pages: int | None
    quality: str
    extraction_method: str


class PdfAdapter:
    """Best-effort PDF text extraction with a clean fallback for OCR/vision."""

    def extract(self, path: Path) -> PdfDocument:
        try:
            from pypdf import PdfReader  # type: ignore
        except ImportError:
            return PdfDocument(
                path=path,
                text="",
                pages=None,
                quality="ocr_required",
                extraction_method="unavailable:pypdf",
            )

        reader = PdfReader(str(path))
        chunks: list[str] = []
        for page in reader.pages:
            chunks.append(page.extract_text() or "")
        text = "\n".join(chunks).strip()
        quality = "ok" if len(text) > 500 else "ocr_required"
        return PdfDocument(
            path=path,
            text=text,
            pages=len(reader.pages),
            quality=quality,
            extraction_method="pypdf",
        )

