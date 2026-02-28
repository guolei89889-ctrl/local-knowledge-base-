"""
Document parsing using process-docs.

Replaces the previous DoclingParser with process-docs integration,
providing multi-backend PDF extraction and better error handling.
"""

import sys
from pathlib import Path
from typing import List, Dict, Optional, Any

# Add process-docs to path
PROCESS_DOCS_PATH = Path(__file__).parent.parent.parent.parent.parent / "process-docs"
if str(PROCESS_DOCS_PATH) not in sys.path:
    sys.path.insert(0, str(PROCESS_DOCS_PATH))

from process_docs import DocumentProcessor
from process_docs.extractors import AutoExtractor
from ..core.models import Document


class ProcessDocsAdapter:
    """
    Adapter that uses process-docs for document parsing.

    Provides backward-compatible interface with the original DoclingParser
    while using process-docs extractors internally.
    """

    SUPPORTED_FORMATS = {
        '.pdf', '.docx', '.doc', '.pptx', '.ppt',
        '.xlsx', '.xls', '.html', '.htm', '.md', '.txt'
    }

    def __init__(self, enable_ocr: bool = True):
        """
        Initialize parser.

        Args:
            enable_ocr: Enable OCR fallback for scanned documents
        """
        self.processor = DocumentProcessor(
            config=type('Config', (), {'enable_ocr': enable_ocr})()
        )
        self._extractor = AutoExtractor(enable_ocr=enable_ocr)

    def parse(self, file_path: Path) -> Document:
        """
        Parse a document file.

        Args:
            file_path: Path to document

        Returns:
            Document model with content and metadata
        """
        file_path = Path(file_path)
        ext = file_path.suffix.lower()

        # Handle plain text directly for efficiency
        if ext == '.txt':
            return self._parse_txt(file_path)

        # Use process-docs
        result = self.processor.process(file_path)

        if not result.success:
            raise ValueError(f"Failed to parse {file_path}: {result.error}")

        # Convert process-docs Document to local Document model
        doc = result.document

        # Ensure metadata has expected fields
        extra = doc.metadata or {}
        extra.setdefault('page_count', extra.get('pages', 1))
        extra.setdefault('tables_count', extra.get('tables', 0))
        extra.setdefault('images_count', extra.get('images', 0))
        extra['extractor_method'] = result.extractor_used

        return Document.create(
            source_file=doc.source_file,
            format=doc.format,
            content=doc.content,
            title=doc.title,
            extra=extra
        )

    def _parse_txt(self, file_path: Path) -> Document:
        """Parse plain text file directly."""
        content = file_path.read_text(encoding='utf-8')
        return Document.create(
            source_file=str(file_path),
            format='txt',
            content=content,
            title=file_path.stem,
            extra={"page_count": 1, "tables_count": 0, "images_count": 0}
        )

    def parse_batch(self, file_paths: List[Path]) -> List[Document]:
        """Parse multiple documents."""
        documents = []
        for file_path in file_paths:
            try:
                doc = self.parse(file_path)
                documents.append(doc)
            except Exception as e:
                print(f"[ERROR] Parse failed {file_path.name}: {e}")
        return documents

    def extract_tables(self, file_path: Path) -> List[Dict]:
        """
        Extract tables from document.

        Note: Table extraction is format-dependent.
        For best results with PDFs, ensure docling is installed.
        """
        try:
            from process_docs.extractors import DoclingPDFExtractor
            extractor = DoclingPDFExtractor()
            if extractor.is_available():
                result = extractor.extract(file_path)
                # Tables are in metadata if available
                tables = result.metadata.get('tables', [])
                return [{"text": str(t)} for t in tables] if tables else []
        except Exception:
            pass
        return []

    def get_document_info(self, file_path: Path) -> Dict[str, Any]:
        """Get document info without full parsing."""
        file_path = Path(file_path)
        result = self.processor.process(file_path)

        if result.success:
            return {
                "file_name": file_path.name,
                "title": result.document.title,
                "page_count": result.document.metadata.get('page_count', 1),
                "has_tables": result.document.metadata.get('tables_count', 0) > 0,
                "has_images": result.document.metadata.get('images_count', 0) > 0,
                "extractor": result.extractor_used,
            }
        else:
            return {
                "file_name": file_path.name,
                "error": result.error,
            }


class DocumentParser:
    """
    Enhanced document parser with legal document support.

    Extends ProcessDocsAdapter with legal metadata extraction capabilities
    imported from legal_digital_factory.
    """

    def __init__(self, enable_ocr: bool = True, extract_legal_metadata: bool = False):
        """
        Initialize parser.

        Args:
            enable_ocr: Enable OCR fallback
            extract_legal_metadata: Enable legal document metadata extraction
        """
        self.base_parser = ProcessDocsAdapter(enable_ocr=enable_ocr)
        self.extract_legal_metadata = extract_legal_metadata
        self._legal_extractor = None

        if extract_legal_metadata:
            try:
                from .legal_metadata import LegalMetadataExtractor
                self._legal_extractor = LegalMetadataExtractor()
            except ImportError:
                print("[WARN] Legal metadata extraction not available")

    def parse(self, file_path: Path) -> Document:
        """Parse document with optional legal metadata."""
        document = self.base_parser.parse(file_path)

        # Extract legal metadata if enabled
        if self.extract_legal_metadata and self._legal_extractor:
            try:
                legal_meta = self._legal_extractor.extract(document.content, file_path)
                document.metadata.extra['legal'] = legal_meta
            except Exception as e:
                print(f"[WARN] Legal metadata extraction failed: {e}")

        return document

    def parse_batch(self, file_paths: List[Path]) -> List[Document]:
        """Parse multiple documents."""
        return self.base_parser.parse_batch(file_paths)

    def get_supported_formats(self) -> List[str]:
        """Get list of supported file formats."""
        return list(self.base_parser.SUPPORTED_FORMATS)


# Backward compatibility alias
DoclingParser = ProcessDocsAdapter
