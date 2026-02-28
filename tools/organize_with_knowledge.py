#!/usr/bin/env python3
"""
文档分类整理工具 - 与知识库集成

功能：
1. 导入文档到知识库（向量化）
2. 自动分类整理到指定文件夹
3. 生成 Markdown 索引文件

使用示例:
    # 处理单个文件
    python organize_with_knowledge.py import <文件路径>

    # 批量处理目录
    python organize_with_knowledge.py import-dir <目录路径>

    # 仅整理文件（不导入知识库）
    python organize_with_knowledge.py organize <文件或目录>
"""

import sys
import argparse
from pathlib import Path
from typing import List, Dict

# 添加项目根目录到路径
sys.path.insert(0, str(Path(__file__).parent.parent.resolve()))

from main import DocumentKnowledgeBase
from src.organization import FileOrganizer, MarkdownIndexGenerator
from src.config import get_db_path, get_archive_dir


class KnowledgeBaseOrganizer:
    """知识库 + 分类整理集成类"""

    def __init__(self,
                 db_path: str = None,
                 organize_dir: str = None):
        """
        初始化

        Args:
            db_path: 向量数据库路径 (None则使用默认配置)
            organize_dir: 整理后的文档存放目录 (None则使用默认配置)
        """
        # 使用统一配置
        self.db_path = get_db_path(db_path)
        self.organize_dir = Path(get_archive_dir(organize_dir))

        self.kb = DocumentKnowledgeBase(db_path=self.db_path)
        self.organizer = FileOrganizer(self.organize_dir)
        self.index_generator = MarkdownIndexGenerator(self.organize_dir)

    def process_document(self,
                        file_path: str,
                        copy: bool = False,
                        skip_kb: bool = False) -> Dict:
        """
        处理单个文档：导入知识库 + 分类整理

        Args:
            file_path: 文件路径
            copy: 是否复制而非移动
            skip_kb: 是否跳过知识库导入

        Returns:
            处理结果
        """
        file_path = Path(file_path)
        result = {
            "file": file_path.name,
            "kb_imported": False,
            "organized": False,
            "category": None,
            "error": None
        }

        # 1. 导入知识库（可选）
        if not skip_kb:
            try:
                print(f"[KB] 导入知识库...")
                success = self.kb.import_document(str(file_path))
                result["kb_imported"] = success
            except Exception as e:
                print(f"   [WARN] 知识库导入失败: {e}")
                result["error"] = str(e)

        # 2. 获取内容预览用于分类
        content_preview = ""
        try:
            # 尝试从解析器获取内容
            document = self.kb.parser.parse(file_path)
            content_preview = document.content[:2000] if document.content else ""
        except Exception as e:
            print(f"   [WARN] 无法读取内容: {e}")

        # 3. 分类整理
        try:
            print(f"[ORGANIZE] 分类整理...")
            org_result = self.organizer.organize_file(
                str(file_path),
                content_preview=content_preview,
                copy=copy
            )

            if org_result["success"]:
                result["organized"] = True
                result["category"] = org_result["category"]
                result["target_path"] = org_result["target"]
                print(f"   [OK] 已整理到: {org_result['category']}")
            else:
                result["error"] = org_result.get("error")
                print(f"   [ERROR] 整理失败: {org_result.get('error')}")

        except Exception as e:
            result["error"] = str(e)
            print(f"   [ERROR] 整理异常: {e}")

        return result

    def process_directory(self,
                         directory: str,
                         pattern: str = "*",
                         recursive: bool = True,
                         copy: bool = False,
                         skip_kb: bool = False) -> List[Dict]:
        """
        批量处理目录

        Args:
            directory: 源目录
            pattern: 文件匹配模式
            recursive: 是否递归
            copy: 是否复制而非移动
            skip_kb: 是否跳过知识库导入

        Returns:
            处理结果列表
        """
        dir_path = Path(directory)
        if not dir_path.exists():
            print(f"[ERROR] 目录不存在: {directory}")
            return []

        # 获取文件列表
        if recursive:
            files = list(dir_path.rglob(pattern))
        else:
            files = list(dir_path.glob(pattern))

        # 只处理文件
        files = [f for f in files if f.is_file()]

        print(f"\n[INFO] 发现 {len(files)} 个文件")
        print(f"[INFO] 目标目录: {self.organize_dir}")
        print(f"[INFO] 复制模式: {'是' if copy else '否 (移动)'}")
        print(f"[INFO] 导入知识库: {'否' if skip_kb else '是'}")
        print("-" * 50)

        results = []
        for i, file_path in enumerate(files, 1):
            print(f"\n[{i}/{len(files)}] 处理: {file_path.name}")
            result = self.process_document(str(file_path), copy, skip_kb)
            results.append(result)

        # 生成索引
        print("\n" + "=" * 50)
        print("[INDEX] 生成索引文件...")
        index_path = self.index_generator.generate_index()
        print(f"   [OK] 主索引: {index_path}")

        # 为每个分类生成 README
        categories = self.index_generator.scan_categories()
        for cat in categories:
            readme_path = self.index_generator.generate_category_readme(cat["name"])
            if readme_path:
                print(f"   [OK] {cat['name']}/README.md")

        # 保存历史记录
        history_path = self.organizer.save_history()
        print(f"   [OK] 历史记录: {history_path}")

        # 打印统计
        print("\n" + "=" * 50)
        print("[STATS] 处理统计:")
        success_count = sum(1 for r in results if r["organized"])
        kb_count = sum(1 for r in results if r["kb_imported"])
        print(f"   总文件数: {len(results)}")
        print(f"   整理成功: {success_count}")
        print(f"   知识库导入: {kb_count}")

        # 分类统计
        cat_stats = self.organizer.get_category_stats()
        if cat_stats:
            print("\n[分类统计]")
            for cat, count in sorted(cat_stats.items(), key=lambda x: -x[1]):
                print(f"   {cat}: {count}")

        return results

    def update_index(self):
        """更新索引文件（不处理新文件）"""
        print("[INDEX] 更新索引文件...")
        index_path = self.index_generator.generate_index()
        print(f"   [OK] 主索引: {index_path}")

        categories = self.index_generator.scan_categories()
        for cat in categories:
            readme_path = self.index_generator.generate_category_readme(cat["name"])
            if readme_path:
                print(f"   [OK] {cat['name']}/README.md")


def main():
    parser = argparse.ArgumentParser(
        description="文档分类整理工具",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  # 处理单个文件（导入知识库 + 分类整理）
  python organize_with_knowledge.py import ./document.pdf

  # 批量处理目录（移动文件）
  python organize_with_knowledge.py import-dir ./documents

  # 批量处理（复制文件，保留原文件）
  python organize_with_knowledge.py import-dir ./documents --copy

  # 仅分类整理（不导入知识库）
  python organize_with_knowledge.py organize ./documents --skip-kb

  # 更新索引
  python organize_with_knowledge.py update-index
        """
    )

    subparsers = parser.add_subparsers(dest="command", help="可用命令")

    # 处理单个文件
    import_parser = subparsers.add_parser("import", help="处理单个文件")
    import_parser.add_argument("file", help="文件路径")
    import_parser.add_argument("--copy", action="store_true", help="复制而非移动")
    import_parser.add_argument("--skip-kb", action="store_true", help="跳过知识库导入")
    import_parser.add_argument("--output", "-o", default="./organized_documents",
                              help="整理后的文件存放目录")

    # 批量处理目录
    import_dir_parser = subparsers.add_parser("import-dir", help="批量处理目录")
    import_dir_parser.add_argument("directory", help="源目录路径")
    import_dir_parser.add_argument("--pattern", default="*", help="文件匹配模式")
    import_dir_parser.add_argument("--no-recursive", action="store_true",
                                   help="不递归子目录")
    import_dir_parser.add_argument("--copy", action="store_true", help="复制而非移动")
    import_dir_parser.add_argument("--skip-kb", action="store_true",
                                   help="跳过知识库导入")
    import_dir_parser.add_argument("--output", "-o", default="./organized_documents",
                                  help="整理后的文件存放目录")

    # 获取默认配置
    default_db = get_db_path()
    default_archive = get_archive_dir()

    # 仅整理（不导入知识库）
    org_parser = subparsers.add_parser("organize", help="仅分类整理（不导入知识库）")
    org_parser.add_argument("path", help="文件或目录路径")
    org_parser.add_argument("--copy", action="store_true", help="复制而非移动")
    org_parser.add_argument("--output", "-o", default=default_archive,
                           help=f"整理后的文件存放目录 (默认: {default_archive})")

    # 更新索引
    subparsers.add_parser("update-index", help="更新索引文件")

    # 添加子命令默认参数
    parser.add_argument("--db-path", default=default_db, help=f"向量数据库路径 (默认: {default_db})")

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        return

    if args.command == "import":
        organizer = KnowledgeBaseOrganizer(
            db_path=args.db_path,
            organize_dir=args.output
        )
        result = organizer.process_document(args.file, args.copy, args.skip_kb)

        if result["organized"]:
            print(f"\n[OK] 处理完成: {args.file}")
            print(f"   分类: {result['category']}")
            print(f"   知识库: {'已导入' if result['kb_imported'] else '未导入'}")
        else:
            print(f"\n[ERROR] 处理失败: {result.get('error', '未知错误')}")

    elif args.command == "import-dir":
        organizer = KnowledgeBaseOrganizer(
            db_path=args.db_path,
            organize_dir=args.output
        )
        organizer.process_directory(
            args.directory,
            pattern=args.pattern,
            recursive=not args.no_recursive,
            copy=args.copy,
            skip_kb=args.skip_kb
        )

    elif args.command == "organize":
        organizer = KnowledgeBaseOrganizer(
            db_path=args.db_path,
            organize_dir=args.output
        )
        path = Path(args.path)
        if path.is_file():
            result = organizer.process_document(str(path), args.copy, skip_kb=True)
            print(f"\n[OK] 整理完成: {result.get('category', '失败')}")
        else:
            organizer.process_directory(str(path), copy=args.copy, skip_kb=True)

    elif args.command == "update-index":
        organizer = KnowledgeBaseOrganizer(
            db_path=args.db_path,
            organize_dir="./organized_documents"
        )
        organizer.update_index()


if __name__ == "__main__":
    main()
