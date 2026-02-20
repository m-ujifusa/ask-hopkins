"""Document Processor - Handles text extraction and intelligent chunking."""
import io
import logging
from dataclasses import dataclass
from typing import Dict, List

from PyPDF2 import PdfReader
from docx import Document
from bs4 import BeautifulSoup

from chunking_strategies import (
    ChunkConfig,
    smart_chunk,
    detect_document_type,
    DocumentType,
)

# Import shared config
try:
    from shared import chunking_config
except ImportError:
    @dataclass
    class ChunkingConfigFallback:
        chunk_size: int = 1000
        chunk_overlap: int = 200
        min_chunk_length: int = 200
    chunking_config = ChunkingConfigFallback()

logger = logging.getLogger(__name__)


class DocumentProcessor:
    """Processes documents by extracting text and creating semantic chunks."""

    SUPPORTED_EXTENSIONS = {'.pdf', '.docx', '.txt', '.html', '.htm'}

    def __init__(self):
        """Initialize with chunking configuration."""
        self._chunk_config = ChunkConfig(
            target_chunk_size=chunking_config.chunk_size,
            min_chunk_size=chunking_config.min_chunk_length,
            max_chunk_size=chunking_config.chunk_size * 2,
            overlap_size=chunking_config.chunk_overlap,
        )

    def process_document(
        self,
        content: bytes,
        file_extension: str,
        filename: str
    ) -> List[Dict]:
        """
        Process document and return chunks with metadata.

        Uses intelligent chunking based on document type detection.

        Args:
            content: Raw file content as bytes
            file_extension: File extension (e.g., '.pdf')
            filename: Original filename

        Returns:
            List of chunk dictionaries with text and metadata
        """
        logger.info(f"Processing document: {filename} ({file_extension})")

        # Extract text
        text = self._extract_text(content, file_extension)
        logger.info(f"Extracted {len(text)} characters from {filename}")

        # Detect document type and chunk accordingly
        doc_type = detect_document_type(text, file_extension)
        logger.info(f"Detected document type: {doc_type.value}")

        # Smart chunking based on document type
        chunks = smart_chunk(text, file_extension, self._chunk_config)
        logger.info(f"Created {len(chunks)} chunks from {filename}")

        # Build chunk metadata
        return [
            {
                "text": chunk,
                "metadata": {
                    "filename": filename,
                    "chunk_index": i,
                    "total_chunks": len(chunks),
                    "file_type": file_extension,
                    "document_type": doc_type.value,
                    "source": "city_documents",
                    "document_collection": self._infer_collection(filename, doc_type)
                }
            }
            for i, chunk in enumerate(chunks)
        ]

    def _infer_collection(self, filename: str, doc_type: DocumentType) -> str:
        """
        Infer document collection from filename and document type.

        Args:
            filename: Original filename
            doc_type: Detected document type

        Returns:
            Collection name string
        """
        filename_lower = filename.lower()

        # Check filename patterns first (most reliable)
        if "ordinance" in filename_lower or "code-of-ordinances" in filename_lower:
            return "municipal_ordinances"
        elif "development-code" in filename_lower or "zoning-code" in filename_lower:
            return "development_code"
        elif "2040" in filename or "comprehensive" in filename_lower:
            return "comprehensive_plan"

        # Fallback to document type detection
        if doc_type == DocumentType.MUNICIPAL_ORDINANCES:
            return "municipal_ordinances"
        elif doc_type == DocumentType.DEVELOPMENT_CODE:
            return "development_code"
        elif doc_type == DocumentType.COMPREHENSIVE_PLAN:
            return "comprehensive_plan"

        return "other"

    def _extract_text(self, content: bytes, file_extension: str) -> str:
        """
        Extract text from different file formats.

        Args:
            content: Raw file content
            file_extension: File extension

        Returns:
            Extracted text string

        Raises:
            ValueError: If file format is unsupported
        """
        extractors = {
            '.pdf': self._extract_from_pdf,
            '.docx': self._extract_from_docx,
            '.txt': self._extract_from_text,
            '.html': self._extract_from_html,
            '.htm': self._extract_from_html,
        }

        extractor = extractors.get(file_extension)
        if extractor:
            return extractor(content)

        try:
            return content.decode('utf-8')
        except UnicodeDecodeError:
            raise ValueError(f"Unsupported file format: {file_extension}")

    @staticmethod
    def _extract_from_pdf(content: bytes) -> str:
        """Extract text from PDF document with page markers for tracking."""
        pdf_file = io.BytesIO(content)
        reader = PdfReader(pdf_file)

        text_parts = []
        for page_num, page in enumerate(reader.pages):
            try:
                page_text = page.extract_text()
                if page_text:
                    # Add page marker at the start of each page
                    # Format: [PAGE:X] at the beginning of page content
                    text_parts.append(f"[PAGE:{page_num + 1}]\n{page_text}")
            except Exception as e:
                logger.warning(f"Error extracting page {page_num + 1}: {e}")
                continue

        return "\n\n".join(text_parts)

    @staticmethod
    def _extract_from_docx(content: bytes) -> str:
        """Extract text from DOCX document."""
        doc_file = io.BytesIO(content)
        doc = Document(doc_file)

        paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]
        return "\n\n".join(paragraphs)

    @staticmethod
    def _extract_from_text(content: bytes) -> str:
        """Extract text from plain text file."""
        return content.decode('utf-8')

    @staticmethod
    def _extract_from_html(content: bytes) -> str:
        """Extract text from HTML document."""
        soup = BeautifulSoup(content, 'html.parser')

        # Remove script, style, and navigation elements
        for element in soup(['script', 'style', 'nav', 'header', 'footer']):
            element.decompose()

        return soup.get_text(separator='\n')
