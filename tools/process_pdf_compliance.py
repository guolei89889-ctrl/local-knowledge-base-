#!/usr/bin/env python3
"""
PDF处理脚本 - Executive_Compliance_New_Law.pdf
支持OCR识别扫描件
"""
import sys
import os
from pathlib import Path
from datetime import datetime

sys.path.insert(0, r'C:\Users\wufen\.claude\skills\local-knowledge-base')

try:
    from main import DocumentKnowledgeBase
    from src.organization import FileOrganizer, MarkdownIndexGenerator
    from docling.document_converter import DocumentConverter
except ImportError as e:
    print(f"Import Error: {e}")
    sys.exit(1)


def process_pdf(file_path: str, archive_dir: str, kb) -> dict:
    """处理PDF文件"""
    print(f"\n  Processing: {Path(file_path).name}")

    if not os.path.exists(file_path):
        print(f"  [SKIP] File not found")
        return None

    file_size = os.path.getsize(file_path) / (1024*1024)
    print(f"  Size: {file_size:.2f} MB")

    try:
        # 使用Docling解析（支持OCR）
        converter = DocumentConverter()
        result = converter.convert(file_path)

        # 提取内容
        content = result.document.export_to_markdown()
        page_count = len(result.pages) if result.pages else 1

        print(f"  [OK] Parsed with OCR")
        print(f"  [OK] Pages: {page_count}")
        print(f"  [OK] Content: {len(content)} chars")

        # 导入知识库
        print(f"  Importing to KB...")
        kb.import_document(file_path)

        # 智能分类
        organizer = FileOrganizer(archive_dir)
        org_result = organizer.organize_file(file_path, content_preview=content[:1500])

        category = "Unknown"
        if org_result.get("success"):
            category = org_result.get("category", "Unknown")
            print(f"  [OK] Category: {category}")

        # 保存提取的文本
        md_filename = Path(file_path).stem + "_extracted.md"
        md_path = Path(archive_dir) / md_filename

        with open(md_path, 'w', encoding='utf-8') as f:
            f.write(f"---\n")
            f.write(f"title: {Path(file_path).stem}\n")
            f.write(f"source: {file_path}\n")
            f.write(f"pages: {page_count}\n")
            f.write(f"extracted_at: {datetime.now().isoformat()}\n")
            f.write(f"category: {category}\n")
            f.write(f"---\n\n")
            f.write(content)

        print(f"  [OK] Text saved: {md_path.name}")

        return {
            "file": Path(file_path).name,
            "category": category,
            "pages": page_count,
            "content_length": len(content),
            "success": True
        }

    except Exception as e:
        print(f"  [ERROR] {e}")
        import traceback
        traceback.print_exc()
        return {"file": Path(file_path).name, "success": False, "error": str(e)}


def main():
    # 配置
    file_path = r"d:\公众号\图文\260215\Executive_Compliance_New_Law.pdf"
    archive_dir = r"F:\claude.整理 (2)"
    kb_path = os.path.join(archive_dir, "knowledge_base")

    print("=" * 70)
    print("PDF Processing - Executive Compliance New Law")
    print("=" * 70)

    # 初始化知识库
    print("\n[1] Initializing Knowledge Base...")
    kb = DocumentKnowledgeBase(
        db_path=kb_path,
        embedding_model="BAAI/bge-base-zh-v1.5"
    )
    print("  [OK] Ready")

    # 处理PDF
    print("\n[2] Processing PDF...")
    result = process_pdf(file_path, archive_dir, kb)

    if not result or not result.get("success"):
        print("\n[ERROR] Processing failed")
        return

    # 生成索引
    print("\n[3] Updating Index...")
    try:
        index_gen = MarkdownIndexGenerator(archive_dir)
        index_path = index_gen.generate_index()
        print(f"  [OK] Index: {Path(index_path).name}")
    except Exception as e:
        print(f"  [WARN] {e}")

    # 搜索测试
    print("\n[4] Search Test...")
    queries = [
        "Executive Compliance",
        "New Law",
        "compliance",
        "executive",
        "law",
    ]

    for query in queries:
        print(f'\n  Query: "{query}"')
        try:
            results = kb.search(query, top_k=1)
            if results:
                content = results[0].get('content', '')[:60].replace('\n', ' ')
                score = results[0].get('score', 'N/A')
                print(f"    [{score}] {content}...")
            else:
                print("    (No results)")
        except Exception as e:
            print(f"    Error: {e}")

    # 统计
    print("\n[5] Statistics...")
    stats = kb.stats()
    print(f"  Documents: {stats.get('total_documents', 0)}")
    print(f"  Chunks: {stats.get('total_chunks', 0)}")

    # 汇总
    print("\n" + "=" * 70)
    print("SUMMARY")
    print("=" * 70)
    print(f"  File: {result['file']}")
    print(f"  Pages: {result['pages']}")
    print(f"  Category: {result['category']}")
    print(f"  Content: {result['content_length']} chars")
    print(f"  Archive: {archive_dir}")
    print("=" * 70)


if __name__ == "__main__":
    main()
