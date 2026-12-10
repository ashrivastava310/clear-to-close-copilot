"""Plain text out of uploaded .txt and .pdf files."""

from __future__ import annotations

import io
import logging

from clear_to_close.application.errors import ExternalServiceError, InvalidInputError

logger = logging.getLogger(__name__)
MAX_PDF_PAGES = 40


class DocumentTextExtractor:
    """UTF-8 text files and text-based PDFs. Scanned (image-only) PDFs yield no text."""

    def text_of(self, content: bytes, suffix: str) -> str:
        """Text of the document."""
        if suffix == ".txt":
            try:
                return content.decode("utf-8-sig")
            except UnicodeDecodeError as exc:
                raise InvalidInputError(
                    "The text file is not UTF-8.", code="INVALID_TEXT_ENCODING"
                ) from exc
        if suffix == ".pdf":
            return self._pdf_text(content)
        raise InvalidInputError("Unsupported file type.", code="UNSUPPORTED_FILE_TYPE")

    @staticmethod
    def _pdf_text(content: bytes) -> str:
        # Imported here so a running dev server keeps working until packages are reinstalled.
        try:
            from pypdf import PdfReader  # noqa: PLC0415
            from pypdf.errors import PdfReadError  # noqa: PLC0415
        except ImportError as exc:
            raise ExternalServiceError(
                "PDF support is not installed yet. Restart the backend (start-dev) to install it.",
                code="PDF_SUPPORT_MISSING",
            ) from exc
        try:
            reader = PdfReader(io.BytesIO(content))
            if reader.is_encrypted:
                raise InvalidInputError(
                    "Password-protected PDFs are not supported.", code="ENCRYPTED_PDF"
                )
            if len(reader.pages) > MAX_PDF_PAGES:
                raise InvalidInputError(
                    f"PDFs over {MAX_PDF_PAGES} pages are not supported.", code="PDF_TOO_LONG"
                )
            return "\n".join(page.extract_text() or "" for page in reader.pages)
        except InvalidInputError:
            raise
        except (PdfReadError, ValueError, KeyError, TypeError) as exc:
            logger.warning("PDF could not be read", extra={"error": type(exc).__name__})
            raise InvalidInputError("The PDF could not be read.", code="INVALID_PDF") from exc
