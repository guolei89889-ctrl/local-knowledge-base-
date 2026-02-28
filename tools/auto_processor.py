#!/usr/bin/env python3
"""
全自动文档处理器 - 文件夹监控 + 自动处理
用法: python auto_processor.py <监控文件夹路径>

功能:
1. 自动监控指定文件夹
2. 检测新文件自动处理
3. 智能分类归档
4. 导入知识库
5. 生成索引
6. 无需人工确认
"""
import sys
import os
import time
import shutil
from pathlib import Path
from datetime import datetime

# 添加 skill 路径
sys.path.insert(0, r'C:\Users\wufen\.claude\skills\local-knowledge-base')

try:
    from main import DocumentKnowledgeBase
    from src.organization import FileOrganizer, MarkdownIndexGenerator
    from src.config import get_archive_dir
    from docling.document_converter import DocumentConverter
except ImportError as e:
    print(f"[ERROR] Import failed: {e}")
    sys.exit(1)

# 配置
ARCHIVE_DIR = get_archive_dir()
KB_PATH = os.path.join(ARCHIVE_DIR, "knowledge_base")
LOG_FILE = os.path.join(ARCHIVE_DIR, "processing_log.txt")

# 支持的文件类型
SUPPORTED_EXTENSIONS = {
    '.pdf', '.docx', '.doc', '.xlsx', '.xls',
    '.pptx', '.ppt', '.txt', '.md', '.html', '.htm'
}

MEDIA_EXTENSIONS = {
    '.mp4', '.avi', '.mkv', '.mov', '.wmv', '.mp3', '.wav'
}

IMAGE_EXTENSIONS = {
    '.jpg', '.jpeg', '.png', '.gif', '.bmp', '.tiff', '.webp'
}

ALL_SUPPORTED = SUPPORTED_EXTENSIONS | MEDIA_EXTENSIONS | IMAGE_EXTENSIONS


class AutoDocumentProcessor:
    """自动文档处理器"""

    def __init__(self, watch_dir: str):
        self.watch_dir = Path(watch_dir)
        self.archive_dir = Path(ARCHIVE_DIR)
        self.kb = None
        self.processed_files = set()

        # 确保目录存在
        self.watch_dir.mkdir(parents=True, exist_ok=True)
        self.archive_dir.mkdir(parents=True, exist_ok=True)

        # 初始化知识库
        print("[INIT] Initializing knowledge base...")
        self.kb = DocumentKnowledgeBase(
            db_path=KB_PATH,
            embedding_model="BAAI/bge-base-zh-v1.5"
        )
        print("[INIT] Ready\n")

    def log(self, message: str):
        """记录日志"""
        timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        log_entry = f"[{timestamp}] {message}"
        print(log_entry)

        with open(LOG_FILE, 'a', encoding='utf-8') as f:
            f.write(log_entry + '\n')

    def process_document(self, file_path: Path) -> dict:
        """处理文档"""
        ext = file_path.suffix.lower()

        # 检查是否支持
        if ext not in ALL_SUPPORTED:
            return {"success": False, "error": f"Unsupported format: {ext}"}

        # 媒体文件仅归档
        if ext in MEDIA_EXTENSIONS:
            return self.process_media(file_path)

        # 图片OCR处理
        if ext in IMAGE_EXTENSIONS:
            return self.process_image(file_path)

        # 文档处理
        return self.process_office_document(file_path)

    def process_office_document(self, file_path: Path) -> dict:
        """处理办公文档"""
        try:
            self.log(f"Processing document: {file_path.name}")

            ext = file_path.suffix.lower()

            # 处理旧格式文件 (.doc, .xls)
            if ext in {'.doc', '.xls'}:
                return self._copy_to_pending_conversion(file_path, ext)

            # 解析文档
            converter = DocumentConverter()
            result = converter.convert(str(file_path))
            content = result.document.export_to_markdown()

            # 导入知识库
            self.kb.import_document(str(file_path))

            # 智能分类
            organizer = FileOrganizer(self.archive_dir)
            org_result = organizer.organize_file(
                str(file_path),
                content_preview=content[:1000]
            )

            category = org_result.get("category", "Unknown") if org_result.get("success") else "Unknown"

            self.log(f"  ✓ Document processed: {category}")

            return {
                "success": True,
                "type": "document",
                "category": category,
                "content_length": len(content)
            }

        except Exception as e:
            self.log(f"  ✗ Error: {e}")
            return {"success": False, "error": str(e)}

    def process_image(self, file_path: Path) -> dict:
        """处理图片（OCR）"""
        try:
            self.log(f"Processing image: {file_path.name}")

            # OCR识别
            converter = DocumentConverter()
            result = converter.convert(str(file_path))
            content = result.document.export_to_markdown()

            # 保存OCR文本
            txt_path = self.archive_dir / f"{file_path.stem}_ocr.txt"
            with open(txt_path, 'w', encoding='utf-8') as f:
                f.write(f"Source: {file_path}\n")
                f.write(f"OCR Time: {datetime.now().isoformat()}\n\n")
                f.write(content)

            # 导入知识库（通过文本文件）
            self.kb.import_document(str(txt_path))

            # 复制原图到图片目录
            img_dir = self.archive_dir / "07-图片资料"
            img_dir.mkdir(exist_ok=True)
            shutil.copy2(file_path, img_dir / file_path.name)

            self.log(f"  ✓ Image OCR completed")

            return {
                "success": True,
                "type": "image",
                "ocr_text_length": len(content)
            }

        except Exception as e:
            self.log(f"  ✗ Error: {e}")
            return {"success": False, "error": str(e)}

    def process_media(self, file_path: Path) -> dict:
        """处理媒体文件（仅归档）"""
        try:
            self.log(f"Processing media: {file_path.name}")

            # 视频音频目录
            media_dir = self.archive_dir / "98-视频音频"
            media_dir.mkdir(exist_ok=True)

            # 复制文件
            target = media_dir / file_path.name
            if target.exists():
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                target = media_dir / f"{file_path.stem}_{timestamp}{file_path.suffix}"

            shutil.copy2(file_path, target)

            file_type = "Video" if file_path.suffix.lower() in {'.mp4', '.avi', '.mkv'} else "Audio"
            size_mb = file_path.stat().st_size / (1024 * 1024)

            self.log(f"  ✓ Media archived: {file_type}, {size_mb:.1f}MB")

            return {
                "success": True,
                "type": "media",
                "media_type": file_type,
                "size_mb": round(size_mb, 2)
            }

        except Exception as e:
            self.log(f"  ✗ Error: {e}")
            return {"success": False, "error": str(e)}

    def _copy_to_pending_conversion(self, file_path: Path, ext: str) -> dict:
        """将旧格式文件复制到待转换目录"""
        try:
            pending_dir = self.archive_dir / "00-待转换格式"
            pending_dir.mkdir(exist_ok=True)

            # 复制文件
            target = pending_dir / file_path.name
            if target.exists():
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                target = pending_dir / f"{file_path.stem}_{timestamp}{file_path.suffix}"

            shutil.copy2(file_path, target)

            # 创建说明文件
            info_path = pending_dir / f"{file_path.stem}_说明.txt"
            format_name = "Word 97-2003" if ext == ".doc" else "Excel 97-2003" if ext == ".xls" else "旧版格式"
            with open(info_path, 'w', encoding='utf-8') as f:
                f.write(f"文件名: {file_path.name}\n")
                f.write(f"格式: {format_name} ({ext})\n")
                f.write(f"来源: {file_path}\n\n")
                f.write("说明: 此文件需要转换为新版格式后才能处理\n")
                f.write("转换方法: 用相应软件打开后另存为新格式，或使用转换工具\n")

            self.log(f"  → Copied to 00-待转换格式: {format_name}")

            return {
                "success": True,
                "type": "pending_conversion",
                "category": "待转换格式"
            }

        except Exception as e:
            self.log(f"  ✗ Error copying to pending: {e}")
            return {"success": False, "error": str(e)}

    def scan_and_process(self):
        """扫描并处理所有文件"""
        self.log("=" * 60)
        self.log(f"Scanning: {self.watch_dir}")
        self.log("=" * 60)

        # 获取所有文件
        all_files = []
        for ext in ALL_SUPPORTED:
            all_files.extend(self.watch_dir.glob(f"*{ext}"))
            all_files.extend(self.watch_dir.glob(f"*{ext.upper()}"))

        # 去重
        all_files = list(set(all_files))

        if not all_files:
            self.log("No files found")
            return

        self.log(f"Found {len(all_files)} files")

        # 处理每个文件
        results = []
        for file_path in all_files:
            if file_path in self.processed_files:
                continue

            result = self.process_document(file_path)
            result["file"] = file_path.name
            results.append(result)

            if result.get("success"):
                self.processed_files.add(file_path)

        # 生成索引
        if any(r.get("success") for r in results):
            self.log("\n[INDEX] Generating index...")
            try:
                index_gen = MarkdownIndexGenerator(self.archive_dir)
                index_path = index_gen.generate_index()
                self.log(f"  ✓ Index: {Path(index_path).name}")
            except Exception as e:
                self.log(f"  ✗ Index error: {e}")

        # 统计
        success_count = sum(1 for r in results if r.get("success"))
        self.log(f"\n[SUMMARY] Processed: {len(results)}, Success: {success_count}")

        return results

    def run(self):
        """运行处理器"""
        print("\n" + "=" * 60)
        print("AUTO DOCUMENT PROCESSOR")
        print("=" * 60)
        print(f"Watch: {self.watch_dir}")
        print(f"Archive: {self.archive_dir}")
        print(f"Log: {LOG_FILE}")
        print("=" * 60)
        print("\nMode: MANUAL SCAN")
        print("Press Ctrl+C to exit\n")

        try:
            while True:
                self.scan_and_process()

                print(f"\n[{datetime.now().strftime('%H:%M:%S')}] Waiting...")
                print("Press Enter to rescan, or Ctrl+C to exit")

                # 等待用户输入或10秒自动刷新
                import select
                import sys

                # Windows 不支持 select on stdin，使用简单等待
                time.sleep(10)

        except KeyboardInterrupt:
            print("\n\n[EXIT] Stopping processor...")
            sys.exit(0)


def main():
    # 默认监控目录
    default_watch = r"G:\待处理文档"

    # 从命令行获取路径
    watch_dir = sys.argv[1] if len(sys.argv) > 1 else default_watch

    # 创建并运行处理器
    processor = AutoDocumentProcessor(watch_dir)
    processor.run()


if __name__ == "__main__":
    main()
