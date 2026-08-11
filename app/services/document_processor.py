import re
from dataclasses import dataclass
from io import BytesIO

from pypdf import PdfReader

from app.core.exceptions import ValidationError


@dataclass
class TextChunk:
    content: str
    chunk_index: int
    start_char: int
    end_char: int


class DocumentProcessor:
    SUPPORTED_EXTENSIONS = {".pdf", ".txt", ".md"}

    def validate_extension(self, filename: str) -> str:
        ext = "." + filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
        if ext not in self.SUPPORTED_EXTENSIONS:
            raise ValidationError(
                f"Unsupported file type '{ext}'. Supported: {', '.join(sorted(self.SUPPORTED_EXTENSIONS))}"
            )
        return ext

    def extract_text(self, filename: str, content: bytes) -> str:
        ext = self.validate_extension(filename)
        if ext == ".pdf":
            return self._extract_pdf(content)
        return content.decode("utf-8", errors="replace").strip()

    def _extract_pdf(self, content: bytes) -> str:
        reader = PdfReader(BytesIO(content))
        pages = [page.extract_text() or "" for page in reader.pages]
        text = "\n\n".join(pages).strip()
        if not text:
            raise ValidationError("Could not extract text from PDF")
        return text

    def chunk_text(
        self,
        text: str,
        chunk_size: int = 800,
        chunk_overlap: int = 150,
    ) -> list[TextChunk]:
        normalized = re.sub(r"\s+", " ", text).strip()
        if not normalized:
            return []

        chunks: list[TextChunk] = []
        start = 0
        index = 0

        while start < len(normalized):
            end = min(start + chunk_size, len(normalized))
            if end < len(normalized):
                boundary = normalized.rfind(" ", start + chunk_size // 2, end)
                if boundary > start:
                    end = boundary

            chunk_text = normalized[start:end].strip()
            if chunk_text:
                chunks.append(
                    TextChunk(
                        content=chunk_text,
                        chunk_index=index,
                        start_char=start,
                        end_char=end,
                    )
                )
                index += 1

            if end >= len(normalized):
                break
            start = max(end - chunk_overlap, start + 1)

        return chunks
