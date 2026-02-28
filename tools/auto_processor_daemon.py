#!/usr/bin/env python3
"""
全自动文档处理守护进程 - 实时监控文件夹
用法: python auto_processor_daemon.py <监控文件夹路径>

特点:
- 实时监控文件夹变化
- 新文件自动处理
- 无需人工确认
- 后台持续运行
"""
import sys
import os
import time
import shutil
from pathlib import Path
from datetime import datetime

sys.path.insert(0, r'C:\Users\wufen\.claude\skills\local-knowledge-base')

try:
    from main import DocumentKnowledgeBase
    from src.organization import FileOrganizer, MarkdownIndexGenerator
    from src.config import get_archive_dir
    from docling.document_converter import DocumentConverter
except ImportError as e:
    print(f"[ERROR] {e}")
    sys.exit(1)

try:
    from watchdog.observers import Observer
    from watchdog.events import FileSystemEventHandler
    WATCHDOG_AVAILABLE = True
except ImportError:
    WATCHDOG_AVAILABLE = False
    print("[WARN] watchdog not installed, using polling mode")
    print("Install: pip install watchdog")

ARCHIVE_DIR = get_archive_dir()
KB_PATH = os.path.join(ARCHIVE_DIR, "knowledge_base")
LOG_FILE = os.path.join(ARCHIVE_DIR, "auto_process.log")

SUPPORTED_EXTS = {'.pdf', '.docx', '.doc', '.xlsx', '.xls', '.pptx', '.ppt', '.txt', '.md', '.html'}
MEDIA_EXTS = {'.mp4', '.avi', '.mkv', '.mov', '.wmv', '.mp3', '.wav', '.flac', '.m4a'}
IMAGE_EXTS = {'.jpg', '.jpeg', '.png', '.gif', '.bmp', '.tiff', '.webp'}
ALL_EXTS = SUPPORTED_EXTS | MEDIA_EXTS | IMAGE_EXTS


class DocumentHandler(FileSystemEventHandler):
    """文件事件处理器"""

    def __init__(self, processor):
        self.processor = processor
        self.last_processed = {}  # 防止重复处理

    def on_created(self, event):
        """文件创建事件"""
        if event.is_directory:
            return

        file_path = Path(event.src_path)

        # 检查扩展名
        if file_path.suffix.lower() not in ALL_EXTS:
            return

        # 防抖：5秒内不重复处理同一文件
        now = time.time()
        if file_path in self.last_processed:
            if now - self.last_processed[file_path] < 5:
                return

        self.last_processed[file_path] = now

        # 等待文件写入完成
        time.sleep(2)

        self.processor.process_file(file_path)


class AutoProcessor:
    """自动处理器"""

    def __init__(self, watch_dir: str):
        self.watch_dir = Path(watch_dir)
        self.archive_dir = Path(ARCHIVE_DIR)

        # 确保目录存在
        self.watch_dir.mkdir(parents=True, exist_ok=True)
        self.archive_dir.mkdir(parents=True, exist_ok=True)

        # 初始化知识库
        self.log("=" * 60)
        self.log("Starting Auto Processor Daemon")
        self.log("=" * 60)
        self.log(f"Watch: {self.watch_dir}")
        self.log(f"Archive: {self.archive_dir}")

        self.log("Initializing KB...")
        self.kb = DocumentKnowledgeBase(
            db_path=KB_PATH,
            embedding_model="BAAI/bge-base-zh-v1.5"
        )
        self.log("KB ready\n")

    def log(self, msg: str):
        """记录日志"""
        timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        line = f"[{timestamp}] {msg}"
        print(line)
        with open(LOG_FILE, 'a', encoding='utf-8') as f:
            f.write(line + '\n')

    def process_file(self, file_path: Path) -> dict:
        """处理单个文件"""
        self.log(f"Processing: {file_path.name}")
        ext = file_path.suffix.lower()

        try:
            if ext in MEDIA_EXTS:
                return self._process_media(file_path)
            elif ext in IMAGE_EXTS:
                return self._process_image(file_path)
            else:
                return self._process_document(file_path)
        except Exception as e:
            self.log(f"  ✗ Error: {e}")
            return {"success": False, "error": str(e)}

    def _process_document(self, file_path: Path) -> dict:
        """处理文档"""
        ext = file_path.suffix.lower()

        # 处理旧格式文件 (.doc, .xls)
        if ext in {'.doc', '.xls'}:
            return self._copy_to_pending_conversion(file_path, ext)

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
        self.log(f"  ✓ Document: {category}")

        # 移动原文件到已处理目录
        self._move_to_processed(file_path)

        return {"success": True, "category": category}

    def _process_image(self, file_path: Path) -> dict:
        """处理图片"""
        converter = DocumentConverter()
        result = converter.convert(str(file_path))
        content = result.document.export_to_markdown()

        # 保存OCR文本
        txt_path = self.archive_dir / f"{file_path.stem}_ocr.txt"
        with open(txt_path, 'w', encoding='utf-8') as f:
            f.write(f"Source: {file_path}\nOCR: {datetime.now().isoformat()}\n\n{content}")

        self.kb.import_document(str(txt_path))

        # 复制图片到图片目录
        img_dir = self.archive_dir / "07-图片资料"
        img_dir.mkdir(exist_ok=True)
        shutil.copy2(file_path, img_dir / file_path.name)

        self.log(f"  ✓ Image OCR completed")
        self._move_to_processed(file_path)

        return {"success": True}

    def _process_media(self, file_path: Path) -> dict:
        """处理媒体文件"""
        media_dir = self.archive_dir / "98-视频音频"
        media_dir.mkdir(exist_ok=True)

        target = media_dir / file_path.name
        if target.exists():
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            target = media_dir / f"{file_path.stem}_{timestamp}{file_path.suffix}"

        shutil.copy2(file_path, target)
        size_mb = file_path.stat().st_size / (1024 * 1024)

        self.log(f"  ✓ Media: {size_mb:.1f}MB")
        self._move_to_processed(file_path)

        return {"success": True, "size_mb": round(size_mb, 2)}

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
                f.write("转换方法: 用相应软件打开后另存为新格式\n")

            self.log(f"  → Copied to 00-待转换格式: {format_name}")

            return {"success": True, "category": "待转换格式"}

        except Exception as e:
            self.log(f"  ✗ Error copying to pending: {e}")
            return {"success": False, "error": str(e)}

    def _move_to_processed(self, file_path: Path):
        """移动文件到已处理目录"""
        processed_dir = self.watch_dir / "_已处理"
        processed_dir.mkdir(exist_ok=True)

        target = processed_dir / file_path.name
        if target.exists():
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            target = processed_dir / f"{file_path.stem}_{timestamp}{file_path.suffix}"

        shutil.move(str(file_path), str(target))
        self.log(f"  → Moved to: {target.name}")

    def update_index(self):
        """更新索引"""
        try:
            index_gen = MarkdownIndexGenerator(self.archive_dir)
            index_path = index_gen.generate_index()
            self.log(f"  Index updated")
        except Exception as e:
            self.log(f"  Index error: {e}")

    def run_watchdog(self):
        """使用watchdog实时监控"""
        if not WATCHDOG_AVAILABLE:
            self.log("Watchdog not available, use polling mode")
            return self.run_polling()

        event_handler = DocumentHandler(self)
        observer = Observer()
        observer.schedule(event_handler, str(self.watch_dir), recursive=False)
        observer.start()

        self.log("Watchdog started (real-time monitoring)")
        self.log("Drop files into the folder to auto-process")
        self.log("Press Ctrl+C to stop\n")

        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            observer.stop()
            self.log("\nStopping...")

        observer.join()

    def run_polling(self):
        """轮询模式（无watchdog时使用）"""
        self.log("Polling mode (checking every 10 seconds)")
        self.log("Press Ctrl+C to stop\n")

        processed = set()

        try:
            while True:
                # 扫描新文件
                files = []
                for ext in ALL_EXTS:
                    files.extend(self.watch_dir.glob(f"*{ext}"))
                    files.extend(self.watch_dir.glob(f"*{ext.upper()}"))

                files = [f for f in files if f not in processed and not f.name.startswith('_')]

                if files:
                    self.log(f"Found {len(files)} new files")
                    for f in files:
                        self.process_file(f)
                        processed.add(f)
                    self.update_index()

                time.sleep(10)

        except KeyboardInterrupt:
            self.log("\nStopping...")


def main():
    watch_dir = sys.argv[1] if len(sys.argv) > 1 else r"G:\待处理文档"

    processor = AutoProcessor(watch_dir)

    if WATCHDOG_AVAILABLE:
        processor.run_watchdog()
    else:
        processor.run_polling()


if __name__ == "__main__":
    main()
