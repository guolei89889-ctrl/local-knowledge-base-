#!/usr/bin/env python3
"""
本地文档知识库系统 - 主程序 (Skill 版本)

功能:
1. 文档解析 + 向量化存储 (RAG)
2. 文件分类整理 + Markdown 索引

使用:
    # 导入文档到知识库
    python main.py import path/to/document.pdf

    # 搜索知识库
    python main.py search "关键词"

    # 分类整理文件
    python main.py organize path/to/file --output ./organized

    # 导入并整理
    python main.py import-and-organize path/to/documents --output ./organized
"""

import sys
import argparse
from pathlib import Path
from typing import List, Dict

# 确保 src 在路径中 - 使用绝对路径
SKILL_DIR = Path(__file__).parent.resolve()
sys.path.insert(0, str(SKILL_DIR))

from src.ingestion import BatchProcessor, FileWatcher
from src.parsing import DoclingParser, DocumentParser
from src.indexing import TextChunker, LocalEmbedder, VectorStore
from src.core.models import Document
from src.organization import FileOrganizer, MarkdownIndexGenerator
from src.config import get_db_path, get_archive_dir, DEFAULT_EMBEDDING_MODEL

# Try to use process-docs for enhanced features
try:
    SKILL_DIR = Path(__file__).parent.resolve()
    sys.path.insert(0, str(SKILL_DIR.parent / "process-docs"))
    from process_docs import DocumentProcessor
    PROCESS_DOCS_AVAILABLE = True
except ImportError:
    PROCESS_DOCS_AVAILABLE = False


class DocumentKnowledgeBase:
    """完整版文档知识库主类 - Now with process-docs integration"""

    def __init__(self,
                 db_path: str = None,
                 embedding_model: str = DEFAULT_EMBEDDING_MODEL,
                 enable_ocr: bool = True,
                 extract_legal_metadata: bool = False):
        """
        初始化知识库

        Args:
            db_path: 数据库路径
            embedding_model: 嵌入模型名称
            enable_ocr: 启用OCR（用于扫描文档）
            extract_legal_metadata: 提取法律文档元数据
        """
        # 使用统一配置获取数据库路径
        self.db_path = get_db_path(db_path)
        print(f"[INIT] Initializing knowledge base...")
        print(f"[CONFIG] DB Path: {self.db_path}")
        print(f"[CONFIG] OCR: {enable_ocr}")
        if extract_legal_metadata:
            print(f"[CONFIG] Legal metadata extraction: enabled")

        # Use new DocumentParser with process-docs backend
        self.parser = DocumentParser(
            enable_ocr=enable_ocr,
            extract_legal_metadata=extract_legal_metadata
        )
        self.chunker = TextChunker(chunk_size=512, chunk_overlap=50)
        self.embedder = LocalEmbedder(model_name=embedding_model)
        self.vector_store = VectorStore(
            persist_directory=self.db_path,
            embedding_dimension=self.embedder.vector_dimension
        )

        print("[OK] Knowledge base initialized\n")

    def import_document(self, file_path: str) -> bool:
        """导入单个文档"""
        file_path = Path(file_path)
        if not file_path.exists():
            print(f"[ERROR] File not found: {file_path}")
            return False

        ext = file_path.suffix.lower()

        # 处理旧格式文件 (.doc, .xls)
        if ext in {'.doc', '.xls'}:
            return self._handle_legacy_format(file_path, ext)

        try:
            print(f"[PROCESS] {file_path.name}")

            document = self.parser.parse(file_path)
            print(f"   Parsed, content length: {len(document.content)} chars")

            chunks = self.chunker.split(document)
            print(f"   Chunked: {len(chunks)} chunks")

            chunks = self.embedder.embed_chunks(chunks)
            print(f"   Embeddings generated")

            self.vector_store.add_document(document, chunks)
            print(f"[OK] Imported: {document.id}\n")

            return True

        except Exception as e:
            print(f"[ERROR] Import failed: {e}\n")
            return False

    def _handle_legacy_format(self, file_path: Path, ext: str) -> bool:
        """处理旧格式文件 (.doc, .xls)，复制到待转换目录"""
        try:
            from src.config import get_archive_dir
            from datetime import datetime

            archive_dir = Path(get_archive_dir())
            pending_dir = archive_dir / "00-待转换格式"
            pending_dir.mkdir(exist_ok=True)

            # 复制文件
            target = pending_dir / file_path.name
            if target.exists():
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                target = pending_dir / f"{file_path.stem}_{timestamp}{file_path.suffix}"

            import shutil
            shutil.copy2(file_path, target)

            # 创建说明文件
            info_path = pending_dir / f"{file_path.stem}_说明.txt"
            format_name = "Word 97-2003" if ext == ".doc" else "Excel 97-2003"
            with open(info_path, 'w', encoding='utf-8') as f:
                f.write(f"文件名: {file_path.name}\n")
                f.write(f"格式: {format_name} ({ext})\n")
                f.write(f"来源: {file_path}\n\n")
                f.write("说明: 此文件需要转换为新版格式后才能处理\n")
                f.write("转换方法:\n")
                if ext == ".doc":
                    f.write("  1. 用 Microsoft Word 打开此文件\n")
                    f.write("  2. 另存为 -> Word 文档 (*.docx)\n")
                elif ext == ".xls":
                    f.write("  1. 用 Microsoft Excel 打开此文件\n")
                    f.write("  2. 另存为 -> Excel 工作簿 (*.xlsx)\n")
                f.write(f"\n转换后移动到原目录重新处理\n")

            print(f"[INFO] {file_path.name}")
            print(f"   格式: {format_name} (旧版)")
            print(f"   已复制到: {pending_dir}")
            print(f"   请转换为 {'.docx' if ext == '.doc' else '.xlsx'} 格式后再导入\n")
            return True

        except Exception as e:
            print(f"[ERROR] 处理旧格式文件失败: {e}\n")
            return False

    def import_directory(self, directory: str, pattern: str = None, checkpoint_file: str = None) -> dict:
        """
        批量导入目录

        Args:
            directory: 要导入的目录
            pattern: 文件匹配模式
            checkpoint_file: 检查点文件路径（启用断点续传）
        """
        if checkpoint_file and PROCESS_DOCS_AVAILABLE:
            # Use process-docs for checkpoint support
            return self._import_with_checkpoint(directory, pattern, checkpoint_file)
        else:
            # Use basic batch processor
            processor = BatchProcessor(self.import_document)
            stats = processor.process_directory(directory, pattern)
            return stats

    def _import_with_checkpoint(self, directory: str, pattern: str = None, checkpoint_file: str = None) -> dict:
        """Import using process-docs with checkpoint support."""
        from process_docs import BatchProcessor as PDBatchProcessor

        def process_callback(file_path: Path) -> bool:
            return self.import_document(str(file_path))

        processor = PDBatchProcessor(
            process_callback=process_callback,
            checkpoint_file=checkpoint_file,
            show_progress=True,
        )

        result = processor.process_directory(directory, pattern=pattern, skip_completed=True)
        return {
            "total": result.total,
            "success": result.success,
            "failed": result.failed,
            "skipped": result.skipped,
        }

    def search(self, query: str, top_k: int = 5) -> List[dict]:
        """搜索文档"""
        query_embedding = self.embedder.embed_query(query)
        results = self.vector_store.search(query_embedding, top_k=top_k)

        formatted_results = []
        for i, result in enumerate(results, 1):
            formatted_results.append({
                "rank": i,
                "score": f"{result.score:.4f}",
                "content": result.chunk.content[:200] + "..." if len(result.chunk.content) > 200 else result.chunk.content,
                "source": result.chunk.metadata.get("source_file", "未知"),
            })

        return formatted_results

    def stats(self) -> dict:
        """获取知识库统计信息"""
        return self.vector_store.get_collection_stats()


class KnowledgeBaseOrganizer:
    """知识库 + 分类整理集成类"""

    def __init__(self,
                 db_path: str = None,
                 organize_dir: str = None):
        """初始化"""
        # 使用统一配置
        self.db_path = get_db_path(db_path)
        self.organize_dir = Path(get_archive_dir(organize_dir))

        self.kb = DocumentKnowledgeBase(db_path=self.db_path)
        self.organizer = FileOrganizer(self.organize_dir)
        self.index_generator = MarkdownIndexGenerator(self.organize_dir)

    def process_document(self,
                        file_path: str,
                        copy: bool = True,
                        skip_kb: bool = False) -> Dict:
        """处理单个文档：导入知识库 + 分类整理"""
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
                print(f"   [ERROR] 整理失败: {org_result.get('error', '')}")

        except Exception as e:
            result["error"] = str(e)
            print(f"   [ERROR] 整理异常: {e}")

        return result

    def process_directory(self,
                         directory: str,
                         pattern: str = "*",
                         recursive: bool = True,
                         copy: bool = True,
                         skip_kb: bool = False) -> List[Dict]:
        """批量处理目录"""
        dir_path = Path(directory)
        if not dir_path.exists():
            print(f"[ERROR] 目录不存在: {directory}")
            return []

        if recursive:
            files = list(dir_path.rglob(pattern))
        else:
            files = list(dir_path.glob(pattern))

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

        # 统计
        print("\n" + "=" * 50)
        print("[STATS] 处理统计:")
        success_count = sum(1 for r in results if r["organized"])
        kb_count = sum(1 for r in results if r["kb_imported"])
        print(f"   总文件数: {len(results)}")
        print(f"   整理成功: {success_count}")
        print(f"   知识库导入: {kb_count}")

        cat_stats = self.organizer.get_category_stats()
        if cat_stats:
            print("\n[分类统计]")
            for cat, count in sorted(cat_stats.items(), key=lambda x: -x[1]):
                print(f"   {cat}: {count}")

        return results

    def update_index(self):
        """更新索引文件"""
        print("[INDEX] 更新索引文件...")
        index_path = self.index_generator.generate_index()
        print(f"   [OK] 主索引: {index_path}")

        # 为每个分类生成 README
        categories = self.index_generator.scan_categories()
        for cat in categories:
            readme_path = self.index_generator.generate_category_readme(cat["name"])
            if readme_path:
                print(f"   [OK] {cat['name']}/README.md")


def main():
    parser = argparse.ArgumentParser(
        description="本地文档知识库与分类整理系统",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  # 仅导入知识库（使用默认数据库路径）
  python main.py import ./document.pdf

  # 导入到指定数据库路径
  python main.py import ./document.pdf --db-path "F:/claude.整理 (2)/knowledge_base"

  # 仅分类整理文件
  python main.py organize ./document.pdf --output ./organized

  # 批量整理目录（复制文件）
  python main.py organize-dir ./documents --output ./organized

  # 导入知识库并整理
  python main.py import-and-organize ./documents --output ./organized

  # 搜索知识库
  python main.py search "保险条款"

  # 查看指定数据库的统计信息
  python main.py stats --db-path "F:/claude.整理 (2)/knowledge_base"
        """
    )

    # 全局参数 - 使用统一配置的默认路径
    default_db = get_db_path()
    parser.add_argument("--db-path", default=default_db,
                       help=f"向量数据库路径 (默认: {default_db})")

    subparsers = parser.add_subparsers(dest="command", help="可用命令")

    # 导入知识库
    import_parser = subparsers.add_parser("import", help="导入文档到知识库")
    import_parser.add_argument("path", help="文件或目录路径")
    import_parser.add_argument("--pattern", help="文件匹配模式")

    # 搜索
    search_parser = subparsers.add_parser("search", help="搜索知识库")
    search_parser.add_argument("query", help="搜索关键词")
    search_parser.add_argument("-k", "--top-k", type=int, default=5, help="返回结果数")

    # 统计
    subparsers.add_parser("stats", help="查看知识库统计信息")

    # 整理文件
    org_parser = subparsers.add_parser("organize", help="分类整理单个文件")
    org_parser.add_argument("file", help="文件路径")
    default_archive = get_archive_dir()
    org_parser.add_argument("--output", "-o", default=default_archive,
                           help=f"整理后的文件存放目录 (默认: {default_archive})")
    org_parser.add_argument("--move", action="store_true", help="移动而非复制")

    # 批量整理
    org_dir_parser = subparsers.add_parser("organize-dir", help="批量整理目录")
    org_dir_parser.add_argument("directory", help="源目录路径")
    org_dir_parser.add_argument("--output", "-o", default=default_archive,
                               help=f"整理后的文件存放目录 (默认: {default_archive})")
    org_dir_parser.add_argument("--pattern", default="*", help="文件匹配模式")
    org_dir_parser.add_argument("--no-recursive", action="store_true", help="不递归子目录")
    org_dir_parser.add_argument("--move", action="store_true", help="移动而非复制")

    # 导入并整理
    io_parser = subparsers.add_parser("import-and-organize", help="导入知识库并整理")
    io_parser.add_argument("path", help="文件或目录路径")
    io_parser.add_argument("--output", "-o", default=default_archive,
                          help=f"整理后的文件存放目录 (默认: {default_archive})")
    io_parser.add_argument("--move", action="store_true", help="移动而非复制")

    # 更新索引
    index_parser = subparsers.add_parser("update-index", help="更新索引文件")
    index_parser.add_argument("--output", "-o", default=default_archive,
                             help=f"整理后的文件存放目录 (默认: {default_archive})")

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        return

    copy_mode = not (hasattr(args, 'move') and args.move)

    if args.command == "import":
        kb = DocumentKnowledgeBase(db_path=args.db_path)
        path = Path(args.path)
        if path.is_file():
            kb.import_document(str(path))
        else:
            stats = kb.import_directory(str(path), args.pattern)
            print(f"\n[STATS] 总计: {stats['total']}, 成功: {stats['success']}")

    elif args.command == "search":
        kb = DocumentKnowledgeBase(db_path=args.db_path)
        results = kb.search(args.query, args.top_k)
        print(f"\n[SEARCH] 查询: '{args.query}'\n")
        for r in results:
            print(f"[{r['rank']}] 相似度: {r['score']} | 来源: {r['source']}")
            print(f"    {r['content']}\n")

    elif args.command == "stats":
        kb = DocumentKnowledgeBase(db_path=args.db_path)
        stats = kb.stats()
        print("\n[知识库统计]")
        for key, value in stats.items():
            print(f"   {key}: {value}")

    elif args.command == "organize":
        org = KnowledgeBaseOrganizer(db_path=args.db_path, organize_dir=args.output)
        result = org.process_document(args.file, copy=copy_mode, skip_kb=True)
        if result["organized"]:
            print(f"\n[OK] 已整理到: {result['category']}")
            org.update_index()

    elif args.command == "organize-dir":
        org = KnowledgeBaseOrganizer(db_path=args.db_path, organize_dir=args.output)
        org.process_directory(
            args.directory,
            pattern=args.pattern,
            recursive=not args.no_recursive,
            copy=copy_mode,
            skip_kb=True
        )

    elif args.command == "import-and-organize":
        org = KnowledgeBaseOrganizer(db_path=args.db_path, organize_dir=args.output)
        path = Path(args.path)
        if path.is_file():
            org.process_document(str(path), copy=copy_mode)
        else:
            org.process_directory(str(path), copy=copy_mode, skip_kb=False)

    elif args.command == "update-index":
        org = KnowledgeBaseOrganizer(db_path=args.db_path, organize_dir=args.output)
        org.update_index()


if __name__ == "__main__":
    main()
