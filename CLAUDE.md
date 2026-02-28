# Local Knowledge Base Skill

## Purpose

This skill provides a complete local document knowledge base system with:
- Multi-format document parsing (PDF, DOCX, PPTX, XLSX, TXT, MD, HTML)
- OCR capabilities via Docling
- BGE embedding models for semantic search
- ChromaDB vector storage
- File watching and batch processing

## Document Processing Rules

处理文档前必须遵守以下规则，防止报告中的反复出现问题：

### Rule 1: 中文路径编码验证
处理中文文档前，始终验证文件编码和路径。使用以下检查：

```python
import sys
import os

# 检查文件系统编码
print(f"File system encoding: {sys.getfilesystemencoding()}")

# 验证路径存在性和可读性
test_path = "你的中文路径"
print(f"Path exists: {os.path.exists(test_path)}")
print(f"Path is file: {os.path.isfile(test_path)}")

# Windows中文路径处理
if os.name == 'nt':
    # 使用原始字符串或正确编码
    safe_path = test_path.encode('utf-8').decode('utf-8')
```

### Rule 2: 功能实现验证
宣称功能前，必须通过阅读源码验证实现状态：
- 不要假设功能存在，必须阅读相关源码文件
- 特别注意：vector search、RAG、知识库功能必须验证实际代码
- 如果发现功能未实现，立即告知用户并讨论替代方案

验证检查清单：
- [ ] 搜索相关函数是否已定义
- [ ] 检查是否有占位符（stub/raise NotImplementedError）
- [ ] 验证导入的依赖是否已安装
- [ ] 测试单个文件验证端到端流程

### Rule 3: 旧格式自动转换
对旧格式(.doc/.ppt/.xls)立即提供转换工作流，而非直接处理：

**不支持格式 → 转换命令**
```bash
# .doc → .docx
libreoffice --headless --convert-to docx "input.doc" --outdir "output_dir/"

# .ppt → .pptx
libreoffice --headless --convert-to pptx "input.ppt" --outdir "output_dir/"

# .xls → .xlsx
libreoffice --headless --convert-to xlsx "input.xls" --outdir "output_dir/"
```

**处理流程：**
1. 检测文件扩展名
2. 如果是旧格式，立即执行转换
3. 验证转换输出文件存在
4. 对转换后的文件执行处理

### Rule 4: 批处理检查点与中断恢复
批处理时实现检查点和优雅中断处理：

```python
import json
import os
from pathlib import Path

class CheckpointProcessor:
    def __init__(self, checkpoint_file=".checkpoint.json"):
        self.checkpoint_file = checkpoint_file
        self.completed = self._load_checkpoint()

    def _load_checkpoint(self):
        if os.path.exists(self.checkpoint_file):
            with open(self.checkpoint_file, 'r') as f:
                return set(json.load(f))
        return set()

    def is_completed(self, file_path):
        return file_path in self.completed

    def mark_completed(self, file_path):
        self.completed.add(file_path)
        self._save_checkpoint()

    def _save_checkpoint(self):
        with open(self.checkpoint_file, 'w') as f:
            json.dump(list(self.completed), f)

# 使用示例
processor = CheckpointProcessor()
for file in files:
    if processor.is_completed(file):
        print(f"Skipping {file} (already processed)")
        continue

    # 处理文件...
    process_file(file)

    # 标记完成
    processor.mark_completed(file)
```

**内存预警：**
- 处理前检查文件大小
- >10MB文件警告内存风险
- >50MB文件建议分块处理

### Rule 5: 先单文件测试，验证输出
批处理前先测试单个文件，验证输出文件确实存在：

**强制流程：**
```python
import os

def verify_processing(file_path, expected_outputs):
    """
    expected_outputs: 预期生成的文件路径列表
    """
    # 1. 处理单个文件
    result = process_file(file_path)

    # 2. 验证每个预期输出文件存在且非空
    for output in expected_outputs:
        if not os.path.exists(output):
            raise FileNotFoundError(f"Expected output not found: {output}")
        if os.path.getsize(output) == 0:
            raise ValueError(f"Output file is empty: {output}")

    # 3. 验证内容质量（简单检查）
    with open(expected_outputs[0], 'r', encoding='utf-8') as f:
        content = f.read()
        if len(content.strip()) < 10:
            raise ValueError("Output content seems too short, likely extraction failed")

    return True

# 使用示例
test_file = "docs/sample.pdf"
expected = ["output/sample.md", "output/sample_meta.json"]

if verify_processing(test_file, expected):
    print("✓ Single file test passed, proceeding to batch...")
    batch_process(remaining_files)
else:
    print("✗ Single file test failed, investigate before batch processing")
```

## When to Activate

Activate this skill when the user wants to:
1. Build a local document knowledge base
2. Parse and index documents with OCR support
3. Implement semantic search over documents
4. Process documents in batch or monitor folders
5. Create a RAG system for document Q&A

## Activation Commands

The user can invoke this skill via:
- `/local-knowledge-base` - Show available commands
- `/local-knowledge-base import <file>` - Import a document
- `/local-knowledge-base search <query>` - Search the knowledge base
- `/local-knowledge-base stats` - Show database statistics
- `/local-knowledge-base list` - List all documents
- `/local-knowledge-base reset` - Reset the database

## Quick Commands Reference

| Command | Description |
|---------|-------------|
| `import <path>` | Import a single document |
| `import-dir <path>` | Import all documents in a directory |
| `search <query>` | Search the knowledge base |
| `stats` | Show database statistics |
| `list` | List all indexed documents |
| `reset` | Clear all data (confirmation required) |
| `export` | Export content to markdown |
| `watch <path>` | Start watching a folder for new files |

## Default Configuration

```python
{
    "db_path": "./chroma_db",
    "embedding_model": "BAAI/bge-base-zh-v1.5",
    "chunk_size": 512,
    "chunk_overlap": 50
}
```

## Code Templates

### Import and Search
```python
from main import DocumentKnowledgeBase

kb = DocumentKnowledgeBase()
kb.import_document("path/to/file.pdf")
results = kb.search("query")
for r in results:
    print(f"[{r.score:.3f}] {r.chunk.content[:200]}")
```

### Batch Import
```python
from main import DocumentKnowledgeBase
import glob

kb = DocumentKnowledgeBase(db_path="./my_kb")
files = glob.glob("./documents/**/*.*", recursive=True)
result = kb.batch_import(files)
print(f"Imported {result['successful']} files")
```

### Custom Configuration
```python
from main import DocumentKnowledgeBase

kb = DocumentKnowledgeBase(
    db_path="./custom_db",
    embedding_model="BAAI/bge-large-zh-v1.5",
    chunk_size=256,
    chunk_overlap=25
)
```

## Integration with process-docs

This skill now uses `process-docs` as the underlying document extraction engine, providing:

- **Multi-backend PDF extraction**: Docling → pdfplumber → PyMuPDF → OCR (automatic fallback)
- **Checkpoint/resume**: Batch processing can be interrupted and resumed
- **Legal metadata extraction**: Optional extraction of case numbers, courts, parties

### Enhanced Document Parsing

```python
from main import DocumentKnowledgeBase

# Standard parsing
kb = DocumentKnowledgeBase()

# With OCR enabled (for scanned documents)
kb = DocumentKnowledgeBase(enable_ocr=True)

# With legal metadata extraction (for legal documents)
kb = DocumentKnowledgeBase(
    enable_ocr=True,
    extract_legal_metadata=True
)
```

### Batch Import with Checkpoint

```python
from main import DocumentKnowledgeBase

kb = DocumentKnowledgeBase()

# Import with checkpoint support (resumable)
stats = kb.import_directory(
    "./documents",
    pattern="*.pdf",
    checkpoint_file=".kb_checkpoint.json"
)

# Interrupted? Just run again - resumes automatically
stats = kb.import_directory(
    "./documents",
    pattern="*.pdf",
    checkpoint_file=".kb_checkpoint.json"
)
```

### Legal Document Metadata

When `extract_legal_metadata=True`, the following metadata is extracted:

```python
kb = DocumentKnowledgeBase(extract_legal_metadata=True)
doc = kb.import_document("judgment.pdf")

# Access legal metadata
metadata = doc.metadata.get('legal', {})
print(metadata.get('case_number'))      # 案号
print(metadata.get('court_name'))       # 法院名称
print(metadata.get('plaintiff'))        # 原告
print(metadata.get('defendant'))        # 被告
print(metadata.get('L1_category'))      # L1 分类 (领域)
print(metadata.get('L2_category'))      # L2 分类 (案由)
```

## Dependencies Check

Before using, ensure dependencies are installed:
```bash
# Core dependencies
pip install sentence-transformers chromadb watchdog tqdm

# For document parsing (process-docs)
pip install python-docx python-pptx

# PDF support (at least one)
pip install docling  # Recommended: best quality
# OR
pip install pdfplumber  # Lightweight alternative

# OCR support (optional)
pip install pytesseract pdf2image pillow
```

## Common Issues

1. **ImportError with Docling**: Use `from docling.document_converter import DocumentConverter`
2. **Device not supported**: The embedder auto-resolves "auto" to "cpu" or "cuda"
3. **Unicode errors on Windows**: 参见 [Document Processing Rules - Rule 1](#rule-1-中文路径编码验证)
4. **Missing .txt support**: TXT files are handled separately via `_parse_txt()` method
5. **功能宣称但未实现**: 参见 [Document Processing Rules - Rule 2](#rule-2-功能实现验证)
6. **旧格式(.doc/.ppt/.xls)处理失败**: 参见 [Document Processing Rules - Rule 3](#rule-3-旧格式自动转换)
7. **批处理中断无法恢复**: 参见 [Document Processing Rules - Rule 4](#rule-4-批处理检查点与中断恢复)
8. **处理成功但输出为空**: 参见 [Document Processing Rules - Rule 5](#rule-5-先单文件测试验证输出)

## Pre-flight Checklist

在开始任何文档处理任务前，确认以下检查项：

- [ ] **路径检查**: 中文路径已验证编码（Rule 1）
- [ ] **格式检查**: 旧格式(.doc/.ppt/.xls)已识别并规划转换（Rule 3）
- [ ] **功能验证**: 宣称的功能已通过源码验证确实存在（Rule 2）
- [ ] **单文件测试**: 已选择一个代表性文件进行测试（Rule 5）
- [ ] **检查点设置**: 批处理任务已配置检查点机制（Rule 4）
- [ ] **输出验证**: 已定义预期输出文件清单用于验证

## Workflow Patterns

### Pattern 1: One-time Import
1. Import documents via `kb.import_document()` or `kb.import_directory()`
2. Search using `kb.search()`
3. Results ready for LLM context

### Pattern 2: Continuous Monitoring
1. Set up `FileWatcher` on documents folder
2. Auto-import new files as they arrive
3. Maintain always-updated knowledge base

### Pattern 3: RAG Pipeline
1. Import documents
2. For each query: `results = kb.search(query, top_k=5)`
3. Build context: `context = "\n\n".join([r.chunk.content for r in results])`
4. Send context + query to LLM

## File Locations

- Main API: `main.py`
- Core models: `src/core/models.py`
- Parser: `src/parsing/document_parser.py` (uses process-docs)
- Legal metadata: `src/parsing/legal_metadata.py`
- Embedder: `src/indexing/embedder.py`
- Vector store: `src/indexing/vector_store.py`
- Chunker: `src/indexing/chunker.py`
- Batch processor: `src/ingestion/batch_processor.py` (with checkpoint support)

## Additional Tools

| Tool | Description |
|------|-------------|
| `tools/view_db.py` | View vector database contents and statistics |
| `tools/export_content.py` | Export database content to Markdown |
| `tools/organize_to_folder.py` | Simple file categorization by name/extension |
| `tools/organize_with_knowledge.py` | AI-powered organization with knowledge base integration |

### Database Viewer
```bash
python tools/view_db.py
```

### Export Content
```bash
python tools/export_content.py
# Creates: exported_content.md
```

### File Organization
```bash
# Simple categorization
python tools/organize_to_folder.py <file_or_dir>

# With knowledge base integration
python tools/organize_with_knowledge.py import-dir <directory>
python tools/organize_with_knowledge.py organize <directory> --skip-kb
```

## Environment Variables

None required. All configuration is passed via constructor parameters.

## Testing

Quick test with a document:
```python
from main import DocumentKnowledgeBase

kb = DocumentKnowledgeBase()
result = kb.import_document("path/to/test.docx")
assert result['success']
assert result['chunks'] > 0

results = kb.search("test query")
assert len(results) > 0
```
