---
name: local-knowledge-base
description: Local document knowledge base system with multi-format parsing (PDF/DOCX/PPTX/XLSX/TXT/MD), BGE embeddings, ChromaDB vector storage, and automatic file organization. Supports Docling for OCR-capable document parsing, semantic search, and intelligent document categorization.
version: 2.0.0
author: Claude Code
---

# Local Knowledge Base

本地文档知识库系统 - 支持多格式文档解析、向量化存储、语义检索，以及智能文件分类整理。

## 集成工具列表 (v2.0)

| 工具 | 文件 | 功能 |
|------|------|------|
| 一键处理 | `tools/auto_process_folder.py` | 批量处理整个文件夹 |
| 批量转MD | `tools/convert_all_to_md.py` | DOCX批量转Markdown |
| 媒体归档 | `tools/archive_video.py` | 视频/音频归档 |
| 实时监控 | `tools/auto_processor_daemon.py` | 监控文件夹自动处理 |
| 手动扫描 | `tools/auto_processor.py` | 手动扫描处理 |
| Excel处理 | `tools/process_excel_bankruptcy.py` | Excel表格处理 |
| PDF处理 | `tools/process_pdf_compliance.py` | PDF文档处理 |

**快速启动**: 双击运行 `启动知识库处理.bat`

## When to use

Use this skill when you need to:

1. **Build a local document knowledge base** from various file formats (PDF, DOCX, PPTX, XLSX, TXT, MD, HTML)
2. **Parse documents with OCR capabilities** using Docling for scanned PDFs and images
3. **Create semantic search** over document collections using BGE embeddings and ChromaDB
4. **Process documents in batch** or monitor folders for automatic indexing
5. **Implement RAG (Retrieval-Augmented Generation)** for document Q&A systems

## Prerequisites

```bash
pip install docling sentence-transformers chromadb watchdog tqdm
```

## Quick Start

```python
from main import DocumentKnowledgeBase

# Initialize knowledge base
kb = DocumentKnowledgeBase(
    db_path="./my_knowledge_base",
    embedding_model="BAAI/bge-base-zh-v1.5"
)

# Import a document
result = kb.import_document("path/to/document.pdf")
print(f"Imported: {result['chunks']} chunks")

# Search
results = kb.search("query text", top_k=5)
for r in results:
    print(f"[{r.score:.3f}] {r.chunk.content[:100]}...")
```

## Architecture

The system consists of three main modules:

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│ Document        │───▶│ Intelligent     │───▶│ Vector          │
│ Ingestion       │    │ Parsing         │    │ Storage         │
├─────────────────┤    ├─────────────────┤    ├─────────────────┤
│ • File Watcher  │    │ • Docling       │    │ • Text Chunker  │
│ • Batch Proc    │    │ • OCR (local)   │    │ • BGE Embedder  │
│ • Format Detect │    │ • Multi-format  │    │ • ChromaDB      │
└─────────────────┘    └─────────────────┘    └─────────────────┘
```

## API Reference

### DocumentKnowledgeBase

Main orchestrator class that coordinates all modules.

```python
class DocumentKnowledgeBase:
    def __init__(
        self,
        db_path: str = "./chroma_db",
        embedding_model: str = "BAAI/bge-base-zh-v1.5",
        chunk_size: int = 512,
        chunk_overlap: int = 50
    )

    # Core methods
    def import_document(self, file_path: str) -> dict
    def import_directory(self, dir_path: str, pattern: str = "*") -> dict
    def search(self, query: str, top_k: int = 5, filters: dict = None) -> list
    def delete_document(self, document_id: str) -> bool

    # Utility methods
    def get_stats(self) -> dict
    def list_documents(self) -> list
    def reset_database(self) -> bool
    def batch_import(self, file_paths: list, max_workers: int = 4) -> dict
```

### DoclingParser

Multi-format document parser with OCR support.

```python
from src.parsing.docling_parser import DoclingParser

parser = DoclingParser()
document = parser.parse("path/to/file.pdf")

# Access content
print(document.content)           # Full text content
print(document.metadata.title)    # Document title
print(document.metadata.format)   # File format
```

**Supported Formats:**
- `.pdf` - PDF documents (with OCR for scanned pages)
- `.docx` - Microsoft Word documents
- `.pptx` - PowerPoint presentations
- `.xlsx` - Excel spreadsheets
- `.txt` - Plain text files
- `.md` - Markdown files
- `.html`, `.htm` - HTML documents

### LocalEmbedder

BGE-based local embedding model.

```python
from src.indexing.embedder import LocalEmbedder

# Available models
embedder = LocalEmbedder("BAAI/bge-large-zh-v1.5")   # Best for Chinese
embedder = LocalEmbedder("BAAI/bge-base-zh-v1.5")    # Lightweight Chinese
embedder = LocalEmbedder("BAAI/bge-m3")              # Multilingual

# Generate embeddings
embedding = embedder.embed("text to embed")
embeddings = embedder.embed_batch(["text1", "text2"])
```

### VectorStore

ChromaDB-based vector storage with metadata filtering.

```python
from src.indexing.vector_store import VectorStore

store = VectorStore(
    collection_name="documents",
    persist_directory="./chroma_db",
    embedding_dimension=768
)

# Add chunks
store.add_chunks(chunks_with_embeddings)

# Search
results = store.search(
    query_embedding=query_vec,
    top_k=5,
    filters={"source_file": {"$eq": "doc.pdf"}}
)

# Delete
store.delete_document(document_id)
```

## CLI Usage

The system provides a command-line interface via `main.py`:

```bash
# Import a document
python main.py import path/to/document.docx

# Import directory
python main.py import-dir ./documents --pattern "*.pdf"

# Search
python main.py search "保险条款解释"

# View statistics
python main.py stats

# List all documents
python main.py list

# Reset database
python main.py reset
```

## Usage Examples

### Example 1: Basic Document Import and Search

```python
from main import DocumentKnowledgeBase

kb = DocumentKnowledgeBase(db_path="./legal_docs")

# Import legal document
result = kb.import_document("G:/朱文选.docx")
print(f"Document split into {result['chunks']} chunks")

# Search for specific content
results = kb.search("停运损失赔偿", top_k=3)
for r in results:
    print(f"Score: {r.score:.3f}")
    print(f"Content: {r.chunk.content[:200]}...")
    print("---")
```

### Example 2: Batch Processing

```python
from main import DocumentKnowledgeBase
from pathlib import Path

kb = DocumentKnowledgeBase(db_path="./batch_kb")

# Get all supported files
docs_dir = Path("./documents")
files = list(docs_dir.glob("*.pdf")) + list(docs_dir.glob("*.docx"))

# Batch import with progress bar
result = kb.batch_import([str(f) for f in files], max_workers=4)
print(f"Success: {result['successful']}, Failed: {result['failed']}")
```

### Example 3: Folder Monitoring

```python
from src.ingestion.file_watcher import FileWatcher
import time

# Create watcher
watcher = FileWatcher(
    watch_path="./incoming_docs",
    on_file_created=lambda path: print(f"New file: {path}")
)

# Start monitoring
watcher.start()
try:
    while True:
        time.sleep(1)
except KeyboardInterrupt:
    watcher.stop()
```

### Example 4: Advanced Search with Filters

```python
from main import DocumentKnowledgeBase

kb = DocumentKnowledgeBase()

# Search with metadata filter
results = kb.search(
    query="保险责任",
    top_k=10,
    filters={"format": {"$eq": "docx"}}
)

# Get results from specific source
results = kb.search(
    query="合同条款",
    filters={"source_file": {"$contains": "合同"}}
)
```

### Example 5: Custom Chunking Strategy

```python
from src.indexing.chunker import TextChunker, ChunkingStrategy

# Semantic chunking (preserves paragraph boundaries)
chunker = TextChunker(
    strategy=ChunkingStrategy.SEMANTIC,
    chunk_size=512,
    chunk_overlap=50
)

# Recursive character chunking
chunker = TextChunker(
    strategy=ChunkingStrategy.RECURSIVE,
    chunk_size=256,
    chunk_overlap=25
)
```

## Configuration

### Embedding Models

| Model | Dimension | Best For | VRAM Required |
|-------|-----------|----------|---------------|
| BAAI/bge-large-zh-v1.5 | 1024 | Chinese accuracy | ~2GB |
| BAAI/bge-base-zh-v1.5 | 768 | Chinese speed/accuracy balance | ~1GB |
| BAAI/bge-small-zh-v1.5 | 512 | Fast inference | ~500MB |
| BAAI/bge-m3 | 1024 | Multilingual | ~2GB |

### Chunking Parameters

- **chunk_size**: Number of tokens per chunk (default: 512)
  - Larger: Better context, fewer chunks
  - Smaller: More precise retrieval, more chunks

- **chunk_overlap**: Overlap between chunks (default: 50)
  - Prevents context loss at chunk boundaries
  - Typically 10-20% of chunk_size

## Troubleshooting

### Issue: "ChromaDB not installed"
```bash
pip install chromadb
```

### Issue: "sentence-transformers not installed"
```bash
pip install sentence-transformers
```

### Issue: Docling import errors
Newer versions of Docling changed import paths. Use:
```python
from docling.document_converter import DocumentConverter
```

### Issue: CUDA out of memory
Use CPU or smaller model:
```python
embedder = LocalEmbedder("BAAI/bge-small-zh-v1.5", device="cpu")
```

### Issue: Windows Unicode errors
If you see encoding errors on Windows, ensure your terminal supports UTF-8 or use the fixed versions of scripts that use ASCII-only output.

## File Structure

```
workspace/
├── main.py                          # CLI and main API
├── 启动知识库处理.bat              # Windows 一键启动脚本
├── requirements.txt                 # Dependencies
├── src/
│   ├── core/
│   │   └── models.py               # Document, Chunk, SearchResult
│   ├── ingestion/
│   │   ├── file_watcher.py         # File monitoring
│   │   └── batch_processor.py      # Batch processing
│   ├── parsing/
│   │   └── docling_parser.py       # Docling integration (已修复)
│   ├── indexing/
│   │   ├── chunker.py              # Text chunking (已修复)
│   │   ├── embedder.py             # BGE embeddings
│   │   └── vector_store.py         # ChromaDB storage
│   └── organization/
│       ├── file_organizer.py       # 文件分类整理
│       └── markdown_index.py       # Markdown索引生成
├── tools/                          # 一键处理工具 (新增)
│   ├── auto_process_folder.py      # 一键批量处理文件夹
│   ├── convert_all_to_md.py        # 批量DOCX转MD
│   ├── archive_video.py            # 视频/音频归档
│   ├── auto_processor.py           # 手动扫描模式
│   ├── auto_processor_daemon.py    # 实时监控模式
│   ├── process_excel_bankruptcy.py # Excel处理
│   └── process_pdf_compliance.py   # PDF处理
├── test_db/                        # Default database directory
└── local-knowledge-base/
    └── SKILL.md                    # This file
```

## Advanced: Custom Parser Integration

To use a custom OCR model with Docling:

```python
from docling.datamodel.base_models import InputFormat
from docling.datamodel.document import ConversionResult
from docling.document_converter import DocumentConverter

# Configure with custom OCR pipeline
from docling.pipeline.standard_model import StandardModelPipeline

converter = DocumentConverter(
    pipeline_options={
        "ocr_options": {
            "engine": "custom",  # Your local OCR model
            "lang": ["zh", "en"]
        }
    }
)
```

## 一键处理工具 (新增)

### 快速开始

最简单的方式是使用 Windows 批处理脚本:

```bash
# 双击运行
启动知识库处理.bat
```

### 命令行使用

#### 1. 一键处理文件夹

```bash
# 处理任意文件夹，自动完成：解析 → 生成MD → 导入知识库 → 分类归档
python tools/auto_process_folder.py "文件夹路径"

# 示例
python tools/auto_process_folder.py "G:\待处理文档"
python tools/auto_process_folder.py "j:\转存\法答 立案"
```

**处理流程：**
1. **文档** (PDF/DOCX/XLSX等): 解析 → 生成 `.md` 文件 → 导入知识库 → 分类归档
2. **图片** (JPG/PNG等): OCR识别 → 生成 `{文件名}_ocr.md` → 导入知识库 → 归档
3. **媒体** (MP4/MP3等): 仅归档到 `98-视频音频`

**生成的 Markdown 文件格式：**
```markdown
---
title: 文件名
source: 原始文件路径
converted_at: 2026-02-27T10:30:00
---

[文档内容...]
```

支持文件类型:
- **文档**: PDF, DOCX, DOC, XLSX, XLS, PPTX, PPT, TXT, MD, HTML
- **图片**: JPG, PNG, GIF, BMP, TIFF, WEBP (OCR识别)
- **媒体**: MP4, AVI, MKV, MOV, MP3, WAV, FLAC (仅归档)

#### 2. 批量转换 DOCX 为 Markdown

```bash
python tools/convert_all_to_md.py
```

此脚本会扫描分类目录中的 DOCX 文件，转换为 Markdown 并导入知识库。

#### 3. 视频/音频归档

```bash
python tools/archive_video.py
```

将媒体文件归档到 `98-视频音频` 目录并生成索引。

#### 4. 实时监控模式

```bash
python tools/auto_processor_daemon.py "监控文件夹路径"
```

监控指定文件夹，新文件自动处理。

#### 5. 手动扫描模式

```bash
python tools/auto_processor.py "扫描文件夹路径"
```

按 Enter 键重新扫描处理。

### 输出目录结构

```
F:\claude.整理 (2)\
├── 01-企业工商/          # 营业执照、工商信息
├── 02-合同协议/          # 合同文档
├── 03-法律诉讼/          # 判决书、诉讼文书
├── 04-财务税务/          # 财务报表、税务文件
├── 05-知识产权/          # 专利、商标
├── 06-人力资源/          # 人事档案
├── 07-图片资料/          # OCR图片结果
├── 08-电子表格/          # Excel/CSV
├── 09-演示文稿/          # PPT课件
├── 10-文本文档/          # TXT/Markdown
├── 98-视频音频/          # 音视频文件
├── 99-其他文档/          # 未分类文档
├── knowledge_base/       # 向量数据库 (ChromaDB)
└── 文档索引.md           # 自动生成的索引
```

### 故障排除

#### 问题1: 知识库索引错误

```bash
# 删除并重建知识库
rm -rf "F:\claude.整理 (2)\knowledge_base"
python tools/auto_process_folder.py "F:\claude.整理 (2)"
```

#### 问题2: 编码错误（Windows）

脚本已修复为使用 ASCII 字符 `[OK]` 替代 Unicode 符号，避免 Windows GBK 编码错误。

#### 问题3: 依赖缺失

```bash
pip install docling sentence-transformers chromadb watchdog pandas xlrd openpyxl
```

## Performance Tips

1. **Batch Processing**: Use `batch_import()` for multiple files to enable parallel processing
2. **GPU Acceleration**: Use CUDA for embedding generation if available
3. **Chunk Size**: Adjust based on your use case (512 for general, 256 for precise retrieval)
4. **Database Persistence**: ChromaDB automatically persists; no manual save needed
5. **Memory Management**: For large collections, process in batches and clear memory periodically

## Integration with LLMs

Use the search results for RAG:

```python
from main import DocumentKnowledgeBase

kb = DocumentKnowledgeBase()

# Retrieve relevant context
results = kb.search("user question", top_k=5)
context = "\n\n".join([r.chunk.content for r in results])

# Build prompt for LLM
prompt = f"""Based on the following context, answer the question:

Context:
{context}

Question: user question
Answer:"""

# Send to your local LLM or API
```

## File Organization Feature (NEW)

The system now includes intelligent file organization capabilities that automatically categorize and archive documents.

### Automatic Categories

| Category | Folder | Description |
|----------|--------|-------------|
| 企业工商信息 | 01-企业工商 | Business registration, licenses, shareholder info |
| 合同协议 | 02-合同协议 | Contracts and agreements |
| 法律诉讼 | 03-法律诉讼 | Legal documents, court decisions |
| 财务税务 | 04-财务税务 | Financial reports, tax documents |
| 知识产权 | 05-知识产权 | Patents, trademarks, copyrights |
| 人力资源 | 06-人力资源 | HR documents, employment contracts |
| 图片资料 | 07-图片资料 | Images and screenshots |
| 电子表格 | 08-电子表格 | Excel and CSV files |
| 演示文稿 | 09-演示文稿 | PowerPoint presentations |
| 文本文档 | 10-文本文档 | Text and Markdown files |
| 其他文档 | 99-其他文档 | Uncategorized files |

### Usage

#### Organize Single File

```python
from main import SimpleKnowledgeBase

kb = SimpleKnowledgeBase(organize_dir="./organized_documents")

# Organize a file (copy mode)
result = kb.organize_file("path/to/document.pdf", copy=True)
print(f"Organized to: {result['category']}")

# Move instead of copy
result = kb.organize_file("path/to/document.pdf", copy=False)
```

#### Batch Organize Directory

```python
from main import SimpleKnowledgeBase

kb = SimpleKnowledgeBase(organize_dir="./organized_documents")

# Organize all files in a directory
results = kb.organize_directory(
    "./documents",
    pattern="*",
    recursive=True,
    copy=True
)

# This will:
# 1. Categorize each file based on name and content
# 2. Copy files to appropriate subdirectories
# 3. Generate Markdown index file
```

#### CLI Usage

```bash
# Organize single file
python main.py organize path/to/file.pdf --output ./organized

# Batch organize directory
python main.py organize-dir ./documents --output ./organized

# Move files instead of copy
python main.py organize-dir ./documents --output ./organized --move

# Update index only
python main.py update-index --output ./organized
```

### Generated Index

After organization, a `文档索引.md` (Document Index) file is automatically generated:

```markdown
# 文档资料索引

> 生成时间: 2026年02月27日 10:30

## 概览

| 项目 | 数量 |
|------|------|
| 分类数 | 5 |
| 总文件数 | 23 |

## 目录

- [企业工商](#企业工商) (5 个文件)
- [合同协议](#合同协议) (8 个文件)
- [法律诉讼](#法律诉讼) (3 个文件)
...

## 企业工商

### PDF 文档
- [营业执照.pdf](01-企业工商/营业执照.pdf)
  - 大小: 1.2 MB | 修改时间: 2026-02-26 15:30
- [股东信息.pdf](01-企业工商/股东信息.pdf)
  - 大小: 856 KB | 修改时间: 2026-02-25 09:15
```

### Custom Categories

You can define custom categorization rules:

```python
from src.organization import FileOrganizer, CategoryRule

# Create custom organizer
organizer = FileOrganizer("./my_documents")

# Add custom rule
organizer.add_rule(CategoryRule(
    name="我的分类",
    folder_name="00-我的分类",
    extensions=[".pdf", ".docx"],
    keywords=["特定关键词", "项目代号"],
    priority=200  # Higher priority = checked first
))

# Organize
result = organizer.organize_file("document.pdf")
```
