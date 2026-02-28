#!/usr/bin/env python3
"""
转换所有分类目录中的docx为md格式并导入知识库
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


def convert_file(docx_path: Path, kb) -> dict:
    """转换单个docx为md"""
    try:
        # 解析文档
        converter = DocumentConverter()
        result = converter.convert(str(docx_path))
        content = result.document.export_to_markdown()

        # 生成markdown文件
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
            "md_file": md_path.name,
            "content_length": len(content)
        }

    except Exception as e:
        log(f"  Error: {e}")
        return {"success": False, "error": str(e)}


def main():
    base_dir = Path(r"F:\claude.整理 (2)")
    kb_path = base_dir / "knowledge_base"

    # 需要处理的目录
    categories = ['01-企业工商', '02-合同协议', '03-法律诉讼']

    log("=" * 60)
    log("Convert all DOCX to MD and import to KB")
    log("=" * 60)

    # 初始化知识库
    log("\nInitializing KB...")
    kb = DocumentKnowledgeBase(
        db_path=str(kb_path),
        embedding_model="BAAI/bge-base-zh-v1.5"
    )

    total_files = 0
    total_success = 0

    for category in categories:
        cat_path = base_dir / category
        if not cat_path.exists():
            log(f"\n[SKIP] {category} not found")
            continue

        # 获取所有docx文件
        docx_files = list(cat_path.glob("*.docx"))
        md_files = list(cat_path.glob("*.md"))

        # 过滤已存在的
        to_process = []
        for f in docx_files:
            md_file = f.with_suffix('.md')
            if md_file not in md_files:
                to_process.append(f)

        if not to_process:
            log(f"\n{category}: All files already have .md")
            continue

        log(f"\n{category}: Processing {len(to_process)} files")

        for i, docx_file in enumerate(to_process, 1):
            log(f"  [{i}/{len(to_process)}] {docx_file.name[:40]}...")
            result = convert_file(docx_file, kb)

            total_files += 1
            if result.get("success"):
                total_success += 1
                log(f"    [OK] MD generated")

    # 统计
    log("\n" + "=" * 60)
    log("SUMMARY")
    log(f"=" * 60)
    log(f"Total processed: {total_files}")
    log(f"Success: {total_success}")
    log(f"Failed: {total_files - total_success}")
    log("=" * 60)


if __name__ == "__main__":
    main()
