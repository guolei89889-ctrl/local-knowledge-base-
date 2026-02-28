#!/usr/bin/env python3
"""
检查存档文件夹中的文档是否都已导入知识库
用法: python tools/check_kb_coverage.py [存档路径] [知识库路径]
"""
import sys
import os
from pathlib import Path
from collections import defaultdict

sys.path.insert(0, r'C:\Users\wufen\.claude\skills\local-knowledge-base')

def get_archive_files(archive_dir: str):
    """获取存档文件夹中的所有文档"""
    archive_path = Path(archive_dir)
    files = []

    # 支持的扩展名
    exts = {'.pdf', '.docx', '.doc', '.xlsx', '.xls', '.pptx', '.ppt', '.txt', '.md', '.html'}

    for ext in exts:
        files.extend(archive_path.rglob(f"*{ext}"))
        files.extend(archive_path.rglob(f"*{ext.upper()}"))

    # 过滤系统文件和README
    files = [f for f in set(files)
             if not f.name.startswith('~')
             and not f.name.startswith('.')
             and 'README' not in f.name
             and f.parent.name != '00-待转换格式'  # 排除待转换目录
             and f.parent.name != 'converted'  # 排除已转换目录
             and f.suffix.lower() != '.md' or (f.suffix.lower() == '.md' and '_ocr' not in f.name and '说明' not in f.name)]

    return sorted(files)


def get_kb_documents(kb_path: str):
    """获取知识库中的文档"""
    try:
        from src.indexing.vector_store import VectorStore
        store = VectorStore(
            collection_name="documents",
            persist_directory=kb_path
        )
        # 获取所有chunks来统计唯一文档
        all_chunks = store.collection.get()
        if not all_chunks or 'metadatas' not in all_chunks:
            return set()

        # 从metadata中提取源文件
        sources = set()
        for meta in all_chunks['metadatas']:
            if meta and 'source_file' in meta:
                sources.add(meta['source_file'])

        return sources
    except Exception as e:
        print(f"[ERROR] 读取知识库失败: {e}")
        return set()


def main():
    # 默认路径
    archive_dir = r"F:\claude.整理 (2)" if len(sys.argv) < 2 else sys.argv[1]
    kb_path = os.path.join(archive_dir, "knowledge_base") if len(sys.argv) < 3 else sys.argv[2]

    print("=" * 60)
    print("知识库覆盖检查")
    print("=" * 60)
    print(f"存档目录: {archive_dir}")
    print(f"知识库: {kb_path}")
    print()

    # 获取存档文件
    print("[1/3] 扫描存档文件夹...")
    archive_files = get_archive_files(archive_dir)
    print(f"      发现 {len(archive_files)} 个文档")

    # 获取知识库文档
    print("[2/3] 读取知识库...")
    kb_docs = get_kb_documents(kb_path)
    print(f"      知识库有 {len(kb_docs)} 个文档")

    # 对比
    print("[3/3] 对比分析...")
    print()

    # 按目录统计
    category_stats = defaultdict(lambda: {'total': 0, 'in_kb': 0})

    not_in_kb = []

    for file_path in archive_files:
        # 确定分类
        rel_path = file_path.relative_to(Path(archive_dir))
        category = rel_path.parts[0] if rel_path.parts else '根目录'

        category_stats[category]['total'] += 1

        # 检查是否在知识库中
        file_str = str(file_path)
        in_kb = any(file_str in kb_doc or kb_doc in file_str or
                   file_path.name in kb_doc for kb_doc in kb_docs)

        if in_kb:
            category_stats[category]['in_kb'] += 1
        else:
            not_in_kb.append(file_path)

    # 打印统计
    print("-" * 60)
    print("分类统计:")
    print("-" * 60)
    print(f"{'分类':<20} {'总数':>8} {'已导入':>8} {'未导入':>8} {'覆盖率':>8}")
    print("-" * 60)

    total_files = 0
    total_in_kb = 0

    for category in sorted(category_stats.keys()):
        stats = category_stats[category]
        total = stats['total']
        in_kb = stats['in_kb']
        not_imported = total - in_kb
        coverage = (in_kb / total * 100) if total > 0 else 0

        total_files += total
        total_in_kb += in_kb

        print(f"{category:<20} {total:>8} {in_kb:>8} {not_imported:>8} {coverage:>7.1f}%")

    print("-" * 60)
    coverage_total = (total_in_kb / total_files * 100) if total_files > 0 else 0
    print(f"{'总计':<20} {total_files:>8} {total_in_kb:>8} {total_files - total_in_kb:>8} {coverage_total:>7.1f}%")
    print("=" * 60)
    print()

    # 显示未导入的文件
    if not_in_kb:
        print(f"未导入知识库的文件 ({len(not_in_kb)} 个):")
        print("-" * 60)

        # 按分类分组显示
        by_category = defaultdict(list)
        for f in not_in_kb:
            rel_path = f.relative_to(Path(archive_dir))
            category = rel_path.parts[0] if rel_path.parts else '根目录'
            by_category[category].append(f.name)

        for category in sorted(by_category.keys()):
            print(f"\n[{category}] ({len(by_category[category])} 个):")
            for name in sorted(by_category[category])[:10]:  # 只显示前10个
                print(f"  - {name}")
            if len(by_category[category]) > 10:
                print(f"  ... 还有 {len(by_category[category]) - 10} 个文件 ...")

        print()
        print("=" * 60)
        print("建议: 运行以下命令导入未导入的文档:")
        print(f"  python tools/auto_process_folder.py \"{archive_dir}\"")
        print("=" * 60)
    else:
        print("✓ 所有文档都已导入知识库！")


if __name__ == "__main__":
    main()
