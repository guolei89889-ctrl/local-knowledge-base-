#!/usr/bin/env python3
"""
处理"99-其他文档"中的文件
转换为.md格式并导入知识库
"""
import sys
import os
from pathlib import Path
from datetime import datetime

sys.path.insert(0, r'C:\Users\wufen\.claude\skills\local-knowledge-base')

try:
    from main import DocumentKnowledgeBase
    from docling.document_converter import DocumentConverter
except ImportError as e:
    print(f"[ERROR] {e}")
    sys.exit(1)


def log(msg: str):
    timestamp = datetime.now().strftime('%H:%M:%S')
    print(f"[{timestamp}] {msg}")


def process_file(docx_path: Path, kb) -> dict:
    """处理单个docx文件"""
    try:
        log(f"Processing: {docx_path.name}")

        # 解析文档
        converter = DocumentConverter()
        result = converter.convert(str(docx_path))
        content = result.document.export_to_markdown()

        # 生成markdown文件（同一目录）
        md_path = docx_path.with_suffix('.md')

        with open(md_path, 'w', encoding='utf-8') as f:
            f.write(f"---\n")
            f.write(f"title: {docx_path.stem}\n")
            f.write(f"source: {docx_path}\n")
            f.write(f"converted_at: {datetime.now().isoformat()}\n")
            f.write(f"---\n\n")
            f.write(content)

        # 导入知识库
        kb.import_document(str(md_path))

        return {
            "success": True,
            "md_file": str(md_path.name),
            "content_length": len(content)
        }

    except Exception as e:
        log(f"  Error: {e}")
        return {"success": False, "error": str(e)}


def main():
    other_dir = Path(r"F:\claude.整理 (2)\99-其他文档")
    kb_path = Path(r"F:\claude.整理 (2)\knowledge_base")

    log("=" * 60)
    log("Processing 99-其他文档")
    log("=" * 60)

    if not other_dir.exists():
        log(f"[ERROR] Directory not found: {other_dir}")
        return

    # 获取所有docx文件
    docx_files = list(other_dir.glob("*.docx"))
    log(f"Found {len(docx_files)} .docx files")

    if not docx_files:
        log("No files to process")
        return

    # 初始化知识库
    log("\nInitializing KB...")
    kb = DocumentKnowledgeBase(
        db_path=str(kb_path),
        embedding_model="BAAI/bge-base-zh-v1.5"
    )

    # 处理每个文件
    log("\nProcessing files...")
    results = []
    for i, docx_file in enumerate(docx_files, 1):
        log(f"\n[{i}/{len(docx_files)}]")
        result = process_file(docx_file, kb)
        results.append(result)

        if result.get("success"):
            log(f"  [OK] MD: {result['md_file']}")

    # 统计
    success_count = sum(1 for r in results if r.get("success"))

    log("\n" + "=" * 60)
    log("SUMMARY")
    log(f"=" * 60)
    log(f"Total: {len(results)}")
    log(f"Success: {success_count}")
    log(f"Failed: {len(results) - success_count}")

    if success_count > 0:
        log(f"\nMarkdown files created in: {other_dir}")

    log("=" * 60)


if __name__ == "__main__":
    main()
