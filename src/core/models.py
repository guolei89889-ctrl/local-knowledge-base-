"""
数据模型定义
"""

from dataclasses import dataclass, field
from typing import List, Dict, Optional, Any
from datetime import datetime
import uuid


@dataclass
class DocumentMetadata:
    """文档元数据"""
    source_file: str
    format: str
    title: Optional[str] = None
    author: Optional[str] = None
    created_at: Optional[datetime] = None
    modified_at: Optional[datetime] = None
    file_size: int = 0
    extra: Dict[str, Any] = field(default_factory=dict)


@dataclass
class Document:
    """文档"""
    id: str
    content: str
    metadata: DocumentMetadata

    @classmethod
    def create(cls, content: str, source_file: str, format: str, **kwargs) -> "Document":
        """创建新文档"""
        doc_id = str(uuid.uuid4())[:8]
        metadata = DocumentMetadata(
            source_file=source_file,
            format=format,
            **kwargs
        )
        return cls(id=doc_id, content=content, metadata=metadata)


@dataclass
class Chunk:
    """文本块"""
    id: str
    document_id: str
    content: str
    index: int
    metadata: Dict[str, Any] = field(default_factory=dict)
    embedding: Optional[List[float]] = None

    @classmethod
    def create(cls, document_id: str, content: str, index: int, **kwargs) -> "Chunk":
        """创建新文本块"""
        chunk_id = f"{document_id}-{index}"
        return cls(
            id=chunk_id,
            document_id=document_id,
            content=content,
            index=index,
            metadata=kwargs
        )


@dataclass
class SearchResult:
    """搜索结果"""
    chunk: Chunk
    score: float
    rank: int = 0
