#!/usr/bin/env python3
"""
将已归档的文档批量导入知识库
用法: python tools/import_archive_to_kb.py [存档路径]

功能:
- 扫描所有分类目录中的文档
- 自动去重（跳过已导入的文档）
- 显示进度和统计
"""
import sys
import os
from pathlib import Path
from datetime import datetime
from collections import defaultdict

sys.path.insert(0, r'C:\Users\wufen\.claude\skills\local-knowledge-base')

# 配置
ARCHIVE_DIR = r"F:\claude.整理 (2)" if len(sys.argv) < 2 else sys.argv[1]
KB_PATH = os.path.join(ARCHIVE_DIR, "knowledge_base")

# 跳过的目录
SKIP_DIRS = {'00-待转换格式', 'converted', 'knowledge_base', '_已处理'}

# 支持的扩展名
SUPPORTED_EXTS = {'.pdf', '.docx', '.txt', '.md', '.pptx', '.xlsx', '.html'}
SKIP_EXTS = {'.doc', '.xls', '.ppt'}  # 旧格式跳过


def log(msg: str):
    timestamp = datetime.now().strftime('%H:%M:%S')
    print(f"[{timestamp}] {msg}")


def get_kb_documents(kb):
    """获取知识库中已存在的文档"""
    try:
        from src.indexing.vector_store import VectorStore
        store = VectorStore(
            collection_name="documents",
            persist_directory=kb.db_path
        )
        all_chunks = store.collection.get()
        if not all_chunks or 'metadatas' not in all_chunks:
            return set()

        sources = set()
        for meta in all_chunks['metadatas']:
            if meta and 'source_file' in meta:
                # 存储文件名用于去重
                sources.add(Path(meta['source_file']).name)
        return sources
    except Exception as e:
        log(f"[WARN] 读取知识库失败: {e}")
        return set()


def collect_files(archive_dir: str):
    """收集所有待导入的文件"""
    archive_path = Path(archive_dir)
    files = []

    for ext in SUPPORTED_EXTS:
        for file_path in archive_path.rglob(f"*{ext}"):
            # 检查是否在跳过目录中
            if any(skip in str(file_path) for skip in SKIP_DIRS):
                continue
            # 跳过系统文件
            if file_path.name.startswith('~') or file_path.name.startswith('.'):
                continue
            # 跳过README
            if 'README' in file_path.name:
                continue
            files.append(file_path)

    return sorted(files)


def main():
    log("=" * 60)
    log("归档文档导入知识库")
    log("=" * 60)
    log(f"存档目录: {ARCHIVE_DIR}")
    log(f"知识库: {KB_PATH}")
    log("")

    # 初始化知识库
    log("[1/4] 初始化知识库...")
    try:
        from main import DocumentKnowledgeBase
        kb = DocumentKnowledgeBase(
            db_path=KB_PATH,
            embedding_model="BAAI/bge-base-zh-v1.5"
        )
        log("      知识库已就绪")
    except Exception as e:
        log(f"[ERROR] 初始化失败: {e}")
        sys.exit(1)

    # 获取知识库中已有的文档
    log("[2/4] 读取已导入文档...")
    existing_docs = get_kb_documents(kb)
    log(f"      已有 {len(existing_docs)} 个文档")

    # 收集待导入的文件
    log("[3/4] 扫描存档文件...")
    all_files = collect_files(ARCHIVE_DIR)
    log(f"      发现 {len(all_files)} 个文档")

    # 过滤已导入的
    files_to_import = [f for f in all_files if f.name not in existing_docs]
    skipped = len(all_files) - len(files_to_import)

    log(f"      跳过已导入: {skipped} 个")
    log(f"      待导入: {len(files_to_import)} 个")
    log("")

    if not files_to_import:
        log("✓ 所有文档都已导入，无需处理")
        return

    # 确认
    log("[5/5] 开始导入...")
    log("-" * 60)

    # 统计
    results = {
        'success': 0,
        'failed': 0,
        'chunks_total': 0
    }

    # 按分类统计
    by_category = defaultdict(lambda: {'success': 0, 'failed': 0})

    for i, file_path in enumerate(files_to_import, 1):
        # 确定分类
        rel_path = file_path.relative_to(Path(ARCHIVE_DIR))
        category = rel_path.parts[0] if rel_path.parts else '未分类'

        log(f"\n[{i}/{len(files_to_import)}] {file_path.name}")
        log(f"    分类: {category}")

        try:
            success = kb.import_document(str(file_path))

            if success:
                results['success'] += 1
                by_category[category]['success'] += 1
                log(f"    [OK] 导入成功")
            else:
                results['failed'] += 1
                by_category[category]['failed'] += 1
                log(f"    [FAIL] 导入失败")

        except Exception as e:
            results['failed'] += 1
            by_category[category]['failed'] += 1
            log(f"    [ERR] {e}")

    # 汇总
    log("")
    log("=" * 60)
    log("导入完成")
    log("=" * 60)
    log(f"总计: {len(files_to_import)}")
    log(f"成功: {results['success']}")
    log(f"失败: {results['failed']}")
    log(f"总 chunks: {results['chunks_total']}")
    log("")

    # 分类统计
    if by_category:
        log("分类统计:")
        log("-" * 40)
        for cat in sorted(by_category.keys()):
            stats = by_category[cat]
            log(f"  {cat}: {stats['success']} 成功, {stats['failed']} 失败")

    log("")
    log(f"知识库路径: {KB_PATH}")
    log("=" * 60)


if __name__ == "__main__":
    main()
