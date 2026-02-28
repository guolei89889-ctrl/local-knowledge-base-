"""
文件监控模块 - 监控文件夹变化，自动导入新文档
"""
import time
from pathlib import Path
from typing import Callable, List, Set, Optional
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler, FileCreatedEvent, FileModifiedEvent


class DocumentEventHandler(FileSystemEventHandler):
    """文档事件处理器"""

    SUPPORTED_EXTENSIONS = {'.pdf', '.docx', '.doc', '.pptx', '.ppt',
                           '.xlsx', '.xls', '.txt', '.md', '.html'}

    def __init__(self, callback: Callable[[Path], None]):
        self.callback = callback
        self._processed: Set[str] = set()

    def on_created(self, event):
        if not event.is_directory:
            self._handle_file(event.src_path)

    def on_modified(self, event):
        if not event.is_directory:
            self._handle_file(event.src_path)

    def _handle_file(self, file_path: str):
        path = Path(file_path)
        if path.suffix.lower() in self.SUPPORTED_EXTENSIONS:
            # 避免重复处理
            file_id = f"{path}_{path.stat().st_mtime}"
            if file_id not in self._processed:
                self._processed.add(file_id)
                time.sleep(0.5)  # 等待文件写入完成
                self.callback(path)


class FileWatcher:
    """文件监控器"""

    def __init__(self, watch_dir: str, on_file: Callable[[Path], None]):
        self.watch_dir = Path(watch_dir)
        self.handler = DocumentEventHandler(on_file)
        self.observer: Optional[Observer] = None

    def start(self):
        """开始监控"""
        self.watch_dir.mkdir(parents=True, exist_ok=True)
        self.observer = Observer()
        self.observer.schedule(self.handler, str(self.watch_dir), recursive=True)
        self.observer.start()
        print(f"👁️  开始监控: {self.watch_dir}")

    def stop(self):
        """停止监控"""
        if self.observer:
            self.observer.stop()
            self.observer.join()
            print("🛑 停止监控")

    def scan_existing(self) -> List[Path]:
        """扫描已有文件"""
        files = []
        for ext in self.handler.SUPPORTED_EXTENSIONS:
            files.extend(self.watch_dir.rglob(f"*{ext}"))
        return sorted(files)
