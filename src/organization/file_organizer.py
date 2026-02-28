"""
文件分类整理器
支持基于规则和内容的自动分类
"""

import shutil
import hashlib
from pathlib import Path
from dataclasses import dataclass
from typing import List, Dict, Optional, Callable
from datetime import datetime
import re
import json


@dataclass
class CategoryRule:
    """分类规则"""
    name: str                          # 分类名称
    folder_name: str                   # 文件夹名称
    extensions: List[str] = None       # 文件扩展名匹配
    keywords: List[str] = None         # 关键词匹配（内容或文件名）
    patterns: List[str] = None         # 正则表达式模式
    priority: int = 0                  # 优先级（数字越大越优先）
    description: str = ""              # 分类描述

    def __post_init__(self):
        if self.extensions is None:
            self.extensions = []
        if self.keywords is None:
            self.keywords = []
        if self.patterns is None:
            self.patterns = []


class FileOrganizer:
    """文件分类整理器"""

    # 预定义分类规则
    DEFAULT_RULES = [
        # 待转换的旧格式文件（最高优先级）
        CategoryRule(
            name="待转换格式",
            folder_name="00-待转换格式",
            extensions=[".ppt", ".doc", ".xls"],
            priority=999,
            description="旧格式文件，需转换为 .pptx/.docx/.xlsx 后重新导入"
        ),
        # 企业文档
        CategoryRule(
            name="企业工商信息",
            folder_name="01-企业工商",
            extensions=[".pdf", ".docx", ".jpg", ".jpeg", ".png"],
            keywords=["企查查", "天眼查", "营业执照", "工商", "统一社会信用代码",
                     "法定代表人", "注册资本", "股东", "企业年报"],
            priority=100,
            description="企业工商登记信息、营业执照、股东信息等"
        ),
        CategoryRule(
            name="合同协议",
            folder_name="02-合同协议",
            extensions=[".pdf", ".docx"],
            keywords=["合同", "协议", "约定", "条款", "甲方", "乙方", "签订"],
            priority=90,
            description="各类合同和协议文档"
        ),
        CategoryRule(
            name="法律诉讼",
            folder_name="03-法律诉讼",
            extensions=[".pdf", ".docx"],
            keywords=["起诉", "判决", "裁定", "法院", "原告", "被告", "案号",
                     "诉讼", "仲裁", "律师函"],
            priority=90,
            description="诉讼文书、判决书、裁定书等"
        ),
        CategoryRule(
            name="财务税务",
            folder_name="04-财务税务",
            extensions=[".pdf", ".xlsx"],
            keywords=["发票", "税务", "财务", "审计", "报表", "凭证", "纳税"],
            priority=80,
            description="财务报表、发票、税务相关文档"
        ),
        CategoryRule(
            name="知识产权",
            folder_name="05-知识产权",
            extensions=[".pdf", ".docx"],
            keywords=["专利", "商标", "著作权", "知识产权", "申请号", "授权"],
            priority=80,
            description="专利、商标、著作权等知识产权文档"
        ),
        CategoryRule(
            name="人力资源",
            folder_name="06-人力资源",
            extensions=[".pdf", ".docx", ".xlsx"],
            keywords=["劳动合同", "社保", "公积金", "员工", "薪酬", "招聘"],
            priority=70,
            description="人事合同、社保记录、薪酬文档"
        ),
        # 通用文档类型
        CategoryRule(
            name="图片资料",
            folder_name="07-图片资料",
            extensions=[".jpg", ".jpeg", ".png", ".gif", ".bmp", ".tiff", ".webp"],
            priority=50,
            description="图片和截图"
        ),
        CategoryRule(
            name="电子表格",
            folder_name="08-电子表格",
            extensions=[".xlsx", ".xls", ".csv"],
            priority=50,
            description="Excel 表格和 CSV 数据"
        ),
        CategoryRule(
            name="演示文稿",
            folder_name="09-演示文稿",
            extensions=[".pptx", ".ppt", ".key"],
            priority=50,
            description="PPT 演示文稿"
        ),
        CategoryRule(
            name="文本文档",
            folder_name="10-文本文档",
            extensions=[".txt", ".md", ".rtf"],
            priority=40,
            description="纯文本和 Markdown 文档"
        ),
        CategoryRule(
            name="其他文档",
            folder_name="99-其他文档",
            extensions=[],
            priority=0,
            description="未分类文档"
        ),
    ]

    def __init__(self, base_dir: str, rules: List[CategoryRule] = None):
        """
        初始化文件整理器

        Args:
            base_dir: 整理后的文件存放根目录
            rules: 自定义分类规则，默认使用预设规则
        """
        self.base_dir = Path(base_dir)
        self.rules = rules or self.DEFAULT_RULES.copy()
        self.history: List[Dict] = []
        self.stats = {"processed": 0, "categorized": 0, "errors": 0}

        # 创建基础目录
        self.base_dir.mkdir(parents=True, exist_ok=True)

    def add_rule(self, rule: CategoryRule):
        """添加自定义分类规则"""
        self.rules.append(rule)
        # 按优先级排序
        self.rules.sort(key=lambda r: r.priority, reverse=True)

    def categorize_file(self, file_path: Path, content_preview: str = "") -> Optional[CategoryRule]:
        """
        根据规则分类文件

        Args:
            file_path: 文件路径
            content_preview: 内容预览（用于内容匹配）

        Returns:
            匹配的分类规则，未匹配则返回默认规则
        """
        file_path = Path(file_path)
        file_name = file_path.name.lower()
        file_ext = file_path.suffix.lower()

        for rule in self.rules:
            # 检查扩展名
            if rule.extensions and file_ext not in [e.lower() for e in rule.extensions]:
                continue

            # 检查文件名关键词
            if rule.keywords:
                for keyword in rule.keywords:
                    if keyword.lower() in file_name:
                        return rule

            # 检查内容关键词
            if content_preview and rule.keywords:
                content_lower = content_preview.lower()
                for keyword in rule.keywords:
                    if keyword.lower() in content_lower:
                        return rule

            # 检查正则表达式
            if rule.patterns:
                for pattern in rule.patterns:
                    if re.search(pattern, file_name) or (content_preview and re.search(pattern, content_preview)):
                        return rule

            # 如果只设置了扩展名且匹配，也返回
            if rule.extensions and not rule.keywords and not rule.patterns:
                if file_ext in [e.lower() for e in rule.extensions]:
                    return rule

        # 返回默认规则（其他文档）
        return next((r for r in self.rules if r.name == "其他文档"), None)

    def organize_file(self,
                      source_path: str,
                      content_preview: str = "",
                      preserve_name: bool = True,
                      copy: bool = False) -> Dict:
        """
        整理单个文件

        Args:
            source_path: 源文件路径
            content_preview: 内容预览（用于分类）
            preserve_name: 是否保留原文件名
            copy: 是否复制而非移动

        Returns:
            操作结果信息
        """
        source = Path(source_path)
        if not source.exists():
            return {"success": False, "error": f"文件不存在: {source_path}"}

        try:
            # 确定分类
            category = self.categorize_file(source, content_preview)

            # 创建分类目录
            category_dir = self.base_dir / category.folder_name
            category_dir.mkdir(parents=True, exist_ok=True)

            # 生成目标文件名
            if preserve_name:
                target_name = source.name
                # 如果存在同名文件，添加时间戳
                target_path = category_dir / target_name
                counter = 1
                while target_path.exists():
                    stem = source.stem
                    suffix = source.suffix
                    target_name = f"{stem}_{counter:03d}{suffix}"
                    target_path = category_dir / target_name
                    counter += 1
            else:
                # 使用哈希命名
                file_hash = self._calculate_hash(source)
                target_name = f"{file_hash}{source.suffix}"
                target_path = category_dir / target_name

            # 执行移动或复制
            if copy:
                shutil.copy2(source, target_path)
                action = "copied"
            else:
                shutil.move(str(source), str(target_path))
                action = "moved"

            # 记录操作
            record = {
                "timestamp": datetime.now().isoformat(),
                "source": str(source.absolute()),
                "target": str(target_path.absolute()),
                "category": category.name,
                "folder": category.folder_name,
                "action": action,
                "filename": target_name,
                "file_size": target_path.stat().st_size
            }
            self.history.append(record)
            self.stats["processed"] += 1
            self.stats["categorized"] += 1

            return {
                "success": True,
                "source": str(source),
                "target": str(target_path),
                "category": category.name,
                "folder": category.folder_name,
                "action": action
            }

        except Exception as e:
            self.stats["errors"] += 1
            return {"success": False, "error": str(e)}

    def organize_batch(self,
                       source_dir: str,
                       pattern: str = "*",
                       recursive: bool = True,
                       copy: bool = False) -> List[Dict]:
        """
        批量整理文件

        Args:
            source_dir: 源目录
            pattern: 文件匹配模式
            recursive: 是否递归子目录
            copy: 是否复制而非移动

        Returns:
            操作结果列表
        """
        source_path = Path(source_dir)
        if not source_path.exists():
            return [{"success": False, "error": f"目录不存在: {source_dir}"}]

        results = []

        # 获取文件列表
        if recursive:
            files = list(source_path.rglob(pattern))
        else:
            files = list(source_path.glob(pattern))

        # 只处理文件
        files = [f for f in files if f.is_file()]

        print(f"[INFO] 发现 {len(files)} 个文件待整理")

        for i, file_path in enumerate(files, 1):
            print(f"[PROCESS] ({i}/{len(files)}) {file_path.name}")

            # 尝试读取内容预览（文本文件）
            content_preview = ""
            try:
                if file_path.suffix.lower() in ['.txt', '.md', '.csv']:
                    content_preview = file_path.read_text(encoding='utf-8', errors='ignore')[:1000]
            except:
                pass

            result = self.organize_file(file_path, content_preview, copy=copy)
            results.append(result)

            if result["success"]:
                print(f"   [OK] -> {result['category']}/{result['filename']}")
            else:
                print(f"   [ERROR] {result.get('error', '')}")

        return results

    def _calculate_hash(self, file_path: Path) -> str:
        """计算文件哈希（用于命名）"""
        hash_md5 = hashlib.md5()
        with open(file_path, "rb") as f:
            for chunk in iter(lambda: f.read(4096), b""):
                hash_md5.update(chunk)
        return hash_md5.hexdigest()[:12]

    def save_history(self, output_path: str = None):
        """保存整理历史到 JSON"""
        if output_path is None:
            output_path = self.base_dir / "_organize_history.json"

        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump({
                "stats": self.stats,
                "history": self.history
            }, f, ensure_ascii=False, indent=2)

        return output_path

    def get_category_stats(self) -> Dict[str, int]:
        """获取各分类的统计"""
        stats = {}
        for record in self.history:
            category = record.get("category", "未知")
            stats[category] = stats.get(category, 0) + 1
        return stats
