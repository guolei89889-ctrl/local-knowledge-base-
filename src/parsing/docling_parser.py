"""
Docling文档解析器 - 支持PDF/DOCX/PPTX/XLSX等多种格式
"""
from pathlib import Path
from typing import Dict, List, Optional, Any
import re

try:
    from docling.datamodel.base_models import InputFormat
    from docling.document_converter import DocumentConverter
    DOCLING_AVAILABLE = True
except ImportError:
    DOCLING_AVAILABLE = False
    print("[WARN] Docling not installed, run: pip install docling")

from ..core.models import Document


class DoclingParser:
    """基于Docling的文档解析器"""

    SUPPORTED_FORMATS = {
        '.pdf': InputFormat.PDF,
        '.docx': InputFormat.DOCX,
        '.doc': InputFormat.DOCX,
        '.pptx': InputFormat.PPTX,
        '.ppt': InputFormat.PPTX,
        '.xlsx': InputFormat.XLSX,
        '.xls': InputFormat.XLSX,
        '.html': InputFormat.HTML,
        '.htm': InputFormat.HTML,
        '.md': InputFormat.MD,
    }

    def __init__(self):
        if not DOCLING_AVAILABLE:
            raise ImportError("Docling not installed, run: pip install docling")
        self.converter = DocumentConverter()

    def parse(self, file_path: Path) -> Document:
        """
        解析文档

        Args:
            file_path: 文档路径

        Returns:
            Document对象
        """
        file_path = Path(file_path)
        ext = file_path.suffix.lower()

        # 处理纯文本文件
        if ext == '.txt':
            return self._parse_txt(file_path)

        if ext not in self.SUPPORTED_FORMATS:
            raise ValueError(f"Unsupported format: {ext}")

        # 使用Docling转换
        result = self.converter.convert(str(file_path))

        # 提取Markdown内容
        markdown_content = result.document.export_to_markdown()

        # 清理内容
        cleaned_content = self._clean_content(markdown_content)

        # 提取元数据
        extra = {
            "page_count": len(result.pages) if result.pages else 1,
            "tables_count": len(result.document.tables) if hasattr(result.document, 'tables') else 0,
            "images_count": len(result.document.images) if hasattr(result.document, 'images') else 0,
        }

        return Document.create(
            source_file=str(file_path),
            format=ext.lstrip('.'),
            content=cleaned_content,
            title=result.document.name,
            extra=extra
        )

    def _parse_txt(self, file_path: Path) -> Document:
        """解析纯文本文件"""
        content = file_path.read_text(encoding='utf-8')
        return Document.create(
            source_file=str(file_path),
            format='txt',
            content=content,
            title=file_path.stem,
            extra={"page_count": 1, "tables_count": 0, "images_count": 0}
        )

    def parse_batch(self, file_paths: List[Path]) -> List[Document]:
        """批量解析文档"""
        documents = []
        for file_path in file_paths:
            try:
                doc = self.parse(file_path)
                documents.append(doc)
            except Exception as e:
                print(f"[ERROR] Parse failed {file_path.name}: {e}")
        return documents

    def _clean_content(self, content: str) -> str:
        """清理文档内容"""
        # 移除多余的空行
        content = re.sub(r'\n{3,}', '\n\n', content)
        # 移除行尾空格
        content = '\n'.join(line.rstrip() for line in content.split('\n'))
        return content.strip()

    def extract_tables(self, file_path: Path) -> List[Dict]:
        """提取文档中的表格"""
        file_path = Path(file_path)
        result = self.converter.convert(str(file_path))

        tables = []
        if hasattr(result.document, 'tables'):
            for table in result.document.tables:
                try:
                    tables.append({
                        "markdown": table.export_to_markdown(),
                        "text": table.export_to_dataframe().to_string() if hasattr(table, 'export_to_dataframe') else ""
                    })
                except:
                    pass
        return tables

    def get_document_info(self, file_path: Path) -> Dict[str, Any]:
        """获取文档信息（不解析全文）"""
        file_path = Path(file_path)
        result = self.converter.convert(str(file_path))

        return {
            "file_name": file_path.name,
            "title": result.document.name,
            "page_count": len(result.pages) if result.pages else 1,
            "has_tables": hasattr(result.document, 'tables') and len(result.document.tables) > 0,
            "has_images": hasattr(result.document, 'images') and len(result.document.images) > 0,
        }
