"""
文本分块模块 - 智能文本分块策略
"""
import re
from typing import List, Iterator
from ..core.models import Chunk, Document


class TextChunker:
    """文本分块器"""

    def __init__(self,
                 chunk_size: int = 512,
                 chunk_overlap: int = 50,
                 separators: List[str] = None):
        """
        Args:
            chunk_size: 每个块的最大字符数
            chunk_overlap: 块之间的重叠字符数
            separators: 分隔符优先级列表
        """
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        self.separators = separators or [
            "\n## ",      # Markdown h2
            "\n### ",     # Markdown h3
            "\n#### ",    # Markdown h4
            "\n\n",       # 段落
            "\n",         # 换行
            "。",          # 句号
            "！",          # 感叹号
            "？",          # 问号
            " ",          # 空格
            "",           # 字符
        ]

    def split(self, document: Document) -> List[Chunk]:
        """
        将文档分割成块

        Args:
            document: 文档对象

        Returns:
            块列表
        """
        chunks = []
        texts = self._split_text(document.content)

        for i, text in enumerate(texts):
            chunk = Chunk(
                id=f"{document.id}_chunk_{i}",
                document_id=document.id,
                content=text,
                index=i,
                metadata={
                    "source_file": document.metadata.source_file,
                    "chunk_index": i,
                    "total_chunks": len(texts),
                }
            )
            chunks.append(chunk)

        return chunks

    def _split_text(self, text: str) -> List[str]:
        """递归分割文本"""
        return list(self._recursive_split(text, self.separators))

    def _recursive_split(self, text: str, separators: List[str]) -> Iterator[str]:
        """递归分割"""
        if not text:
            return

        if len(text) <= self.chunk_size:
            yield text.strip()
            return

        if not separators:
            # 直接切割
            for i in range(0, len(text), self.chunk_size - self.chunk_overlap):
                chunk = text[i:i + self.chunk_size]
                if chunk.strip():
                    yield chunk.strip()
            return

        separator = separators[0]
        remaining_separators = separators[1:]

        if separator == "":
            # 字符级分割
            for i in range(0, len(text), self.chunk_size - self.chunk_overlap):
                chunk = text[i:i + self.chunk_size]
                if chunk.strip():
                    yield chunk.strip()
            return

        # 按当前分隔符分割
        parts = text.split(separator)

        current_chunk = ""
        for part in parts:
            part_with_sep = part + separator if part != parts[-1] else part

            if len(current_chunk) + len(part_with_sep) <= self.chunk_size:
                current_chunk += part_with_sep
            else:
                if current_chunk.strip():
                    if len(current_chunk) > self.chunk_size:
                        # 当前块太大，递归分割
                        yield from self._recursive_split(current_chunk, remaining_separators)
                    else:
                        yield current_chunk.strip()

                # 开始新块，考虑重叠
                if self.chunk_overlap > 0 and current_chunk:
                    overlap_text = current_chunk[-self.chunk_overlap:]
                    current_chunk = overlap_text + part_with_sep
                else:
                    current_chunk = part_with_sep

        if current_chunk.strip():
            if len(current_chunk) > self.chunk_size:
                yield from self._recursive_split(current_chunk, remaining_separators)
            else:
                yield current_chunk.strip()

    def split_by_heading(self, document: Document) -> List[Chunk]:
        """按Markdown标题分割"""
        pattern = r'\n(?=#{1,4}\s)'
        sections = re.split(pattern, document.content)

        chunks = []
        for i, section in enumerate(sections):
            section = section.strip()
            if not section:
                continue

            # 如果section太大，继续分割
            if len(section) > self.chunk_size:
                sub_chunks = self._split_large_section(section)
                for j, sub in enumerate(sub_chunks):
                    chunk = Chunk(
                        id=f"{document.id}_chunk_{i}_{j}",
                        document_id=document.id,
                        content=sub,
                        index=len(chunks),
                        metadata={
                            "source_file": document.metadata.source_file,
                            "section_index": i,
                            "subsection_index": j,
                        }
                    )
                    chunks.append(chunk)
            else:
                chunk = Chunk(
                    id=f"{document.id}_chunk_{i}",
                    document_id=document.id,
                    content=section,
                    index=len(chunks),
                    metadata={
                        "source_file": document.metadata.source_file,
                        "section_index": i,
                    }
                )
                chunks.append(chunk)

        return chunks

    def _split_large_section(self, text: str) -> List[str]:
        """分割大段落"""
        chunks = []
        sentences = re.split(r'(?<=[。！？\.\!\?])\s+', text)

        current_chunk = ""
        for sentence in sentences:
            if len(current_chunk) + len(sentence) <= self.chunk_size:
                current_chunk += sentence
            else:
                if current_chunk.strip():
                    chunks.append(current_chunk.strip())
                current_chunk = sentence

        if current_chunk.strip():
            chunks.append(current_chunk.strip())

        return chunks
