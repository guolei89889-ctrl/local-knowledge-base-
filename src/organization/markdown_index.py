"""
Markdown 索引生成器
生成分类文档的 Markdown 索引文件
"""

from pathlib import Path
from typing import List, Dict, Optional
from datetime import datetime
import json
import re


class MarkdownIndexGenerator:
    """Markdown 索引生成器"""

    def __init__(self, base_dir: str):
        """
        初始化

        Args:
            base_dir: 整理后的文件根目录
        """
        self.base_dir = Path(base_dir)

    def scan_categories(self) -> List[Dict]:
        """
        扫描所有分类目录

        Returns:
            分类信息列表
        """
        categories = []

        for folder in sorted(self.base_dir.iterdir()):
            if not folder.is_dir() or folder.name.startswith('_') or folder.name.startswith('.'):
                continue

            files = []
            for file_path in sorted(folder.iterdir()):
                if not file_path.is_file():
                    continue

                # 跳过系统文件
                if file_path.name.startswith('.') or file_path.name.startswith('_'):
                    continue

                stat = file_path.stat()
                files.append({
                    "name": file_path.name,
                    "stem": file_path.stem,
                    "suffix": file_path.suffix.lower(),
                    "size": self._format_size(stat.st_size),
                    "modified": datetime.fromtimestamp(stat.st_mtime).strftime("%Y-%m-%d %H:%M"),
                    "path": str(file_path.relative_to(self.base_dir))
                })

            if files:
                categories.append({
                    "name": folder.name,
                    "display_name": self._extract_display_name(folder.name),
                    "folder": folder.name,
                    "file_count": len(files),
                    "files": files
                })

        return categories

    def generate_index(self,
                       output_name: str = "文档索引.md",
                       title: str = "文档资料索引",
                       include_toc: bool = True,
                       include_stats: bool = True) -> str:
        """
        生成索引文档

        Args:
            output_name: 输出文件名
            title: 文档标题
            include_toc: 是否包含目录
            include_stats: 是否包含统计信息

        Returns:
            生成的文件路径
        """
        categories = self.scan_categories()
        output_path = self.base_dir / output_name

        lines = []

        # 标题
        lines.append(f"# {title}")
        lines.append("")
        lines.append(f"> 生成时间: {datetime.now().strftime('%Y年%m月%d日 %H:%M')}")
        lines.append("")

        # 统计信息
        if include_stats:
            total_files = sum(c["file_count"] for c in categories)
            lines.append("## 概览")
            lines.append("")
            lines.append(f"| 项目 | 数量 |")
            lines.append(f"|------|------|")
            lines.append(f"| 分类数 | {len(categories)} |")
            lines.append(f"| 总文件数 | {total_files} |")
            lines.append("")

        # 目录
        if include_toc and categories:
            lines.append("## 目录")
            lines.append("")
            for cat in categories:
                anchor = self._make_anchor(cat["display_name"])
                lines.append(f"- [{cat['display_name']}](#{anchor}) ({cat['file_count']} 个文件)")
            lines.append("")
            lines.append("---")
            lines.append("")

        # 详细内容
        for cat in categories:
            anchor = self._make_anchor(cat["display_name"])
            lines.append(f"## {cat['display_name']}")
            lines.append("")

            # 按文件类型分组
            files_by_type = self._group_by_type(cat["files"])

            for file_type, files in files_by_type.items():
                if len(files_by_type) > 1:
                    lines.append(f"### {file_type}")
                    lines.append("")

                for f in files:
                    # 文件链接（相对路径）
                    lines.append(f"- [{f['name']}]({f['path']})")
                    lines.append(f"  - 大小: {f['size']} | 修改时间: {f['modified']}")

            lines.append("")

        # 写入文件
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write('\n'.join(lines))

        return str(output_path)

    def generate_category_readme(self, category_name: str) -> str:
        """
        为单个分类生成 README

        Args:
            category_name: 分类名称

        Returns:
            生成的文件路径
        """
        category_dir = self.base_dir / category_name
        if not category_dir.exists():
            return ""

        files = []
        for file_path in sorted(category_dir.iterdir()):
            if not file_path.is_file() or file_path.name.startswith('.'):
                continue

            stat = file_path.stat()
            files.append({
                "name": file_path.name,
                "size": self._format_size(stat.st_size),
                "modified": datetime.fromtimestamp(stat.st_mtime).strftime("%Y-%m-%d %H:%M")
            })

        output_path = category_dir / "README.md"
        display_name = self._extract_display_name(category_name)

        lines = [
            f"# {display_name}",
            "",
            f"> 文件数: {len(files)}  |  [返回主索引](../文档索引.md)",
            "",
            "## 文件列表",
            ""
        ]

        for f in files:
            lines.append(f"- **{f['name']}**")
            lines.append(f"  - 大小: {f['size']} | 修改时间: {f['modified']}")
            lines.append("")

        with open(output_path, 'w', encoding='utf-8') as f:
            f.write('\n'.join(lines))

        return str(output_path)

    def generate_detail_index(self,
                              output_name: str = "详细文档索引.md",
                              extracted_data: Dict[str, Dict] = None) -> str:
        """
        生成带详细信息的索引（如提取的企业信息等）

        Args:
            output_name: 输出文件名
            extracted_data: 提取的数据 {文件名: 提取的信息}

        Returns:
            生成的文件路径
        """
        categories = self.scan_categories()
        output_path = self.base_dir / output_name
        extracted_data = extracted_data or {}

        lines = [
            "# 详细文档索引",
            "",
            f"> 生成时间: {datetime.now().strftime('%Y年%m月%d日 %H:%M')}",
            "",
            "---",
            ""
        ]

        for cat in categories:
            lines.append(f"## {cat['display_name']}")
            lines.append("")

            for f in cat["files"]:
                file_key = f["name"]
                extracted = extracted_data.get(file_key, {})

                lines.append(f"### {f['name']}")
                lines.append("")
                lines.append(f"- **路径**: `{f['path']}`")
                lines.append(f"- **大小**: {f['size']}")
                lines.append(f"- **修改时间**: {f['modified']}")

                # 添加提取的信息
                if extracted:
                    lines.append("")
                    lines.append("**提取信息**:")
                    for key, value in extracted.items():
                        if isinstance(value, list):
                            lines.append(f"- {key}:")
                            for item in value:
                                lines.append(f"  - {item}")
                        else:
                            lines.append(f"- {key}: {value}")

                lines.append("")
                lines.append("---")
                lines.append("")

        with open(output_path, 'w', encoding='utf-8') as f:
            f.write('\n'.join(lines))

        return str(output_path)

    def _extract_display_name(self, folder_name: str) -> str:
        """从文件夹名提取显示名称"""
        # 去除数字前缀
        match = re.match(r'^(\d+)-(.+)$', folder_name)
        if match:
            return match.group(2)
        return folder_name

    def _make_anchor(self, text: str) -> str:
        """生成 Markdown 锚点"""
        # 简单处理：移除特殊字符，转为小写，空格替换为连字符
        anchor = re.sub(r'[^\w\s-]', '', text)
        anchor = anchor.strip().lower()
        anchor = re.sub(r'[-\s]+', '-', anchor)
        return anchor

    def _format_size(self, size_bytes: int) -> str:
        """格式化文件大小"""
        for unit in ['B', 'KB', 'MB', 'GB']:
            if size_bytes < 1024:
                return f"{size_bytes:.1f} {unit}"
            size_bytes /= 1024
        return f"{size_bytes:.1f} TB"

    def _group_by_type(self, files: List[Dict]) -> Dict[str, List[Dict]]:
        """按文件类型分组"""
        groups = {}

        type_mapping = {
            '.pdf': 'PDF 文档',
            '.doc': 'Word 文档',
            '.docx': 'Word 文档',
            '.xls': 'Excel 表格',
            '.xlsx': 'Excel 表格',
            '.ppt': 'PPT 演示',
            '.pptx': 'PPT 演示',
            '.txt': '文本文件',
            '.md': 'Markdown',
            '.jpg': '图片',
            '.jpeg': '图片',
            '.png': '图片',
            '.gif': '图片',
            '.csv': 'CSV 数据',
        }

        for f in files:
            file_type = type_mapping.get(f['suffix'], '其他文件')
            if file_type not in groups:
                groups[file_type] = []
            groups[file_type].append(f)

        # 按常见类型排序
        order = ['图片', 'PDF 文档', 'Word 文档', 'Excel 表格', 'PPT 演示', '文本文件', 'Markdown', 'CSV 数据']
        sorted_groups = {}
        for t in order:
            if t in groups:
                sorted_groups[t] = groups[t]
        # 添加其他类型
        for t, files in groups.items():
            if t not in sorted_groups:
                sorted_groups[t] = files

        return sorted_groups
