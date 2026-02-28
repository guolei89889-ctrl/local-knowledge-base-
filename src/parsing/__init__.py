"""
Document parsing module - Now uses process-docs for extraction.

This module provides backward-compatible wrappers around process-docs
to minimize changes to existing code.
"""

from .document_parser import DocumentParser, ProcessDocsAdapter

# Keep backward compatibility - DoclingParser is now an alias
from .document_parser import DoclingParser

__all__ = ["DocumentParser", "ProcessDocsAdapter", "DoclingParser"]
