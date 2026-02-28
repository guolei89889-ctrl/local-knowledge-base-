"""
批量处理器 - 批量导入文件夹中的文档

Now with optional process-docs integration for checkpoint support.
"""

import sys
from pathlib import Path
from typing import Callable, List, Optional
from tqdm import tqdm

# Try to import process-docs for enhanced features
try:
    PROCESS_DOCS_PATH = Path(__file__).parent.parent.parent.parent.parent / "process-docs"
    if str(PROCESS_DOCS_PATH) not in sys.path:
        sys.path.insert(0, str(PROCESS_DOCS_PATH))
    from process_docs import BatchProcessor as ProcessDocsBatchProcessor
    PROCESS_DOCS_AVAILABLE = True
except ImportError:
    PROCESS_DOCS_AVAILABLE = False


class BatchProcessor:
    """
    批量文档处理器

    Enhanced version that can optionally use process-docs for:
    - Checkpoint/resume capability
    - Better error handling
    - Progress tracking
    """

    SUPPORTED_EXTENSIONS = {'.pdf', '.docx', '.doc', '.pptx', '.ppt',
                           '.xlsx', '.xls', '.txt', '.md', '.html'}

    def __init__(
        self,
        process_callback: Callable[[Path], bool],
        checkpoint_file: Optional[str] = None,
        use_enhanced: bool = False,
    ):
        """
        Args:
            process_callback: 处理单个文件的回调函数，返回是否成功
            checkpoint_file: 检查点文件路径（启用断点续传，需要 process-docs）
            use_enhanced: 是否使用 process-docs 增强功能
        """
        self.process_callback = process_callback
        self.stats = {"success": 0, "failed": 0, "skipped": 0}
        self.checkpoint_file = checkpoint_file

        # Use process-docs BatchProcessor if available and requested
        self._enhanced_processor = None
        if use_enhanced and PROCESS_DOCS_AVAILABLE and checkpoint_file:
            self._enhanced_processor = ProcessDocsBatchProcessor(
                process_callback=process_callback,
                checkpoint_file=checkpoint_file,
                show_progress=True,
            )

    def process_directory(
        self,
        directory: str,
        pattern: Optional[str] = None,
        resume: bool = True,
    ) -> dict:
        """
        批量处理目录

        Args:
            directory: 要扫描的目录
            pattern: 可选的文件名匹配模式，如 "*.pdf"
            resume: 是否从检查点恢复（仅在使用增强模式时有效）

        Returns:
            处理统计信息
        """
        # Use enhanced processor if available
        if self._enhanced_processor and resume:
            return self._process_with_enhanced(directory, pattern)

        # Fall back to basic implementation
        return self._process_basic(directory, pattern)

    def _process_with_enhanced(
        self,
        directory: str,
        pattern: Optional[str] = None,
    ) -> dict:
        """Process using process-docs BatchProcessor."""
        from process_docs.utils.validators import InputValidator

        dir_path = Path(directory)
        if not dir_path.exists():
            raise FileNotFoundError(f"目录不存在: {directory}")

        # Find files
        if pattern:
            files = list(dir_path.rglob(pattern))
        else:
            files = []
            for ext in self.SUPPORTED_EXTENSIONS:
                files.extend(dir_path.rglob(f"*{ext}"))

        files = sorted(set(files))

        # Process with checkpoint support
        result = self._enhanced_processor.process_files(files, skip_completed=True)

        # Convert to legacy format
        return {
            "total": result.total,
            "success": result.success,
            "failed": result.failed,
            "skipped": result.skipped,
        }

    def _process_basic(
        self,
        directory: str,
        pattern: Optional[str] = None,
    ) -> dict:
        """Basic processing without checkpoint support."""
        dir_path = Path(directory)
        if not dir_path.exists():
            raise FileNotFoundError(f"目录不存在: {directory}")

        # 收集文件
        files = []
        if pattern:
            files = list(dir_path.rglob(pattern))
        else:
            for ext in self.SUPPORTED_EXTENSIONS:
                files.extend(dir_path.rglob(f"*{ext}"))

        files = sorted(set(files))
        print(f"📁 找到 {len(files)} 个文件待处理")

        # 批量处理
        self.stats = {"success": 0, "failed": 0, "skipped": 0, "total": len(files)}

        for file_path in tqdm(files, desc="处理文档"):
            try:
                success = self.process_callback(file_path)
                if success:
                    self.stats["success"] += 1
                else:
                    self.stats["skipped"] += 1
            except Exception as e:
                print(f"❌ 处理失败 {file_path.name}: {e}")
                self.stats["failed"] += 1

        return self.stats

    def process_files(self, files: List[Path]) -> dict:
        """处理指定文件列表"""
        # Use enhanced if available
        if self._enhanced_processor:
            result = self._enhanced_processor.process_files(files, skip_completed=True)
            return {
                "total": result.total,
                "success": result.success,
                "failed": result.failed,
                "skipped": result.skipped,
            }

        # Basic implementation
        self.stats = {"success": 0, "failed": 0, "skipped": 0, "total": len(files)}

        for file_path in tqdm(files, desc="处理文档"):
            if file_path.suffix.lower() not in self.SUPPORTED_EXTENSIONS:
                self.stats["skipped"] += 1
                continue

            try:
                success = self.process_callback(file_path)
                if success:
                    self.stats["success"] += 1
                else:
                    self.stats["skipped"] += 1
            except Exception as e:
                print(f"❌ 处理失败 {file_path.name}: {e}")
                self.stats["failed"] += 1

        return self.stats

    def reset_checkpoint(self):
        """重置检查点（如果有）"""
        if self._enhanced_processor:
            self._enhanced_processor.reset_checkpoint()
        elif self.checkpoint_file:
            import json
            checkpoint_path = Path(self.checkpoint_file)
            if checkpoint_path.exists():
                checkpoint_path.unlink()


class CheckpointProcessor:
    """
    Checkpoint-enabled processor for resumable batch operations.

    Wrapper around process-docs BatchProcessor for legacy compatibility.
    """

    def __init__(self, checkpoint_file: str):
        self.checkpoint_file = checkpoint_file
        self.completed = set()
        self.failed = set()
        self._load()

    def _load(self):
        """Load checkpoint from file."""
        import json
        checkpoint_path = Path(self.checkpoint_file)
        if checkpoint_path.exists():
            try:
                with open(checkpoint_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    self.completed = set(data.get('completed', []))
                    self.failed = set(data.get('failed', []))
            except Exception:
                pass

    def save(self):
        """Save checkpoint to file."""
        import json
        checkpoint_path = Path(self.checkpoint_file)
        checkpoint_path.parent.mkdir(parents=True, exist_ok=True)
        with open(checkpoint_path, 'w', encoding='utf-8') as f:
            json.dump({
                'completed': list(self.completed),
                'failed': list(self.failed),
            }, f, ensure_ascii=False, indent=2)

    def is_completed(self, file_path: str) -> bool:
        return file_path in self.completed

    def is_failed(self, file_path: str) -> bool:
        return file_path in self.failed

    def mark_completed(self, file_path: str):
        self.completed.add(file_path)
        if file_path in self.failed:
            self.failed.remove(file_path)
        self.save()

    def mark_failed(self, file_path: str):
        self.failed.add(file_path)
        self.save()
