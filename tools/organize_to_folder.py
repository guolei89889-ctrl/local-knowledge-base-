#!/usr/bin/env python3
"""
文件分类整理工具 - 整理到指定文件夹

使用:
    python organize_to_folder.py <文件或目录路径>

示例:
    python organize_to_folder.py ./document.pdf
    python organize_to_folder.py ./documents_folder
"""

import sys
import shutil
from pathlib import Path
from datetime import datetime
from typing import List, Dict

# 分类规则
CATEGORIES = {
    "01-企业工商": {
        "keywords": ["企查查", "天眼查", "营业执照", "工商", "统一社会信用代码",
                    "法定代表人", "注册资本", "股东", "企业年报", "存续", "小微企业"],
        "extensions": [".pdf", ".docx", ".doc", ".jpg", ".jpeg", ".png"]
    },
    "02-合同协议": {
        "keywords": ["合同", "协议", "约定", "条款", "甲方", "乙方", "签订"],
        "extensions": [".pdf", ".docx", ".doc"]
    },
    "03-法律诉讼": {
        "keywords": ["起诉", "判决", "裁定", "法院", "原告", "被告", "案号", "诉讼", "仲裁"],
        "extensions": [".pdf", ".docx", ".doc"]
    },
    "04-财务税务": {
        "keywords": ["发票", "税务", "财务", "审计", "报表", "凭证", "纳税"],
        "extensions": [".pdf", ".xlsx", ".xls"]
    },
    "05-知识产权": {
        "keywords": ["专利", "商标", "著作权", "知识产权", "申请号", "授权"],
        "extensions": [".pdf", ".docx"]
    },
    "06-人力资源": {
        "keywords": ["劳动合同", "社保", "公积金", "员工", "薪酬", "招聘"],
        "extensions": [".pdf", ".docx", ".xlsx"]
    },
    "07-图片资料": {
        "keywords": [],
        "extensions": [".jpg", ".jpeg", ".png", ".gif", ".bmp", ".webp"]
    },
    "08-电子表格": {
        "keywords": [],
        "extensions": [".xlsx", ".xls", ".csv"]
    },
    "09-演示文稿": {
        "keywords": [],
        "extensions": [".pptx", ".ppt"]
    },
    "10-文本文档": {
        "keywords": [],
        "extensions": [".txt", ".md"]
    },
    "99-其他文档": {
        "keywords": [],
        "extensions": []
    }
}


def categorize_file(file_path: Path) -> str:
    """根据文件名和扩展名分类"""
    file_name = file_path.name.lower()
    file_ext = file_path.suffix.lower()

    # 按优先级检查每个分类
    for category, rules in CATEGORIES.items():
        # 检查扩展名
        if rules["extensions"]:
            if file_ext in [e.lower() for e in rules["extensions"]]:
                # 如果有关键词，进一步检查
                if rules["keywords"]:
                    for keyword in rules["keywords"]:
                        if keyword.lower() in file_name:
                            return category
                else:
                    # 没有关键词，扩展名匹配即可
                    return category
        # 检查关键词
        elif rules["keywords"]:
            for keyword in rules["keywords"]:
                if keyword.lower() in file_name:
                    return category

    return "99-其他文档"


def organize_file(source_path: Path, target_base: Path, copy: bool = True) -> Dict:
    """整理单个文件"""
    if not source_path.exists():
        return {"success": False, "error": "文件不存在"}

    try:
        # 确定分类
        category = categorize_file(source_path)

        # 创建分类目录
        category_dir = target_base / category
        category_dir.mkdir(parents=True, exist_ok=True)

        # 生成目标路径（处理重名）
        target_path = category_dir / source_path.name
        counter = 1
        while target_path.exists():
            stem = source_path.stem
            suffix = source_path.suffix
            target_path = category_dir / f"{stem}_{counter:03d}{suffix}"
            counter += 1

        # 复制或移动文件
        if copy:
            shutil.copy2(source_path, target_path)
            action = "复制"
        else:
            shutil.move(str(source_path), str(target_path))
            action = "移动"

        return {
            "success": True,
            "source": str(source_path),
            "target": str(target_path),
            "category": category,
            "action": action,
            "filename": target_path.name
        }

    except Exception as e:
        return {"success": False, "error": str(e)}


def generate_markdown_index(target_base: Path) -> str:
    """生成 Markdown 索引文件"""
    index_path = target_base / "文档索引.md"

    lines = [
        "# 文档资料索引",
        "",
        f"> 生成时间: {datetime.now().strftime('%Y年%m月%d日 %H:%M')}",
        "",
        "## 目录",
        ""
    ]

    # 扫描分类
    categories = []
    for folder in sorted(target_base.iterdir()):
        if not folder.is_dir() or folder.name.startswith('.') or folder.name.startswith('_'):
            continue

        files = [f for f in folder.iterdir() if f.is_file() and not f.name.startswith('.')]
        if files:
            categories.append({
                "name": folder.name,
                "display_name": folder.name.split('-', 1)[1] if '-' in folder.name else folder.name,
                "files": files
            })

    # 目录
    for cat in categories:
        lines.append(f"- [{cat['display_name']}](#{cat['display_name']}) ({len(cat['files'])} 个文件)")

    lines.extend(["", "---", ""])

    # 详细内容
    for cat in categories:
        lines.extend([
            f"## {cat['display_name']}",
            ""
        ])

        for f in sorted(cat["files"]):
            stat = f.stat()
            size = f"{stat.st_size / 1024:.1f} KB" if stat.st_size < 1024*1024 else f"{stat.st_size / (1024*1024):.1f} MB"
            rel_path = f"{cat['name']}/{f.name}"
            lines.append(f"- [{f.name}]({rel_path}) - {size}")

        lines.append("")

    # 写入文件
    with open(index_path, 'w', encoding='utf-8') as f:
        f.write('\n'.join(lines))

    return str(index_path)


def main():
    # 目标文件夹
    TARGET_FOLDER = r"F:\claude.整理 (2)"

    # 检查参数
    if len(sys.argv) < 2:
        print("用法: python organize_to_folder.py <文件或目录路径>")
        print(f"目标文件夹: {TARGET_FOLDER}")
        sys.exit(1)

    source = Path(sys.argv[1])
    target_base = Path(TARGET_FOLDER)

    # 确保目标目录存在
    target_base.mkdir(parents=True, exist_ok=True)

    print(f"目标文件夹: {target_base}")
    print("-" * 50)

    results = []

    if source.is_file():
        # 处理单个文件
        print(f"处理文件: {source.name}")
        result = organize_file(source, target_base, copy=True)
        results.append(result)

        if result["success"]:
            print(f"  [OK] -> {result['category']}/{result['filename']}")
        else:
            print(f"  [ERROR] {result.get('error', '')}")

    elif source.is_dir():
        # 处理目录
        files = [f for f in source.rglob("*") if f.is_file()]
        print(f"发现 {len(files)} 个文件\n")

        for i, file_path in enumerate(files, 1):
            print(f"[{i}/{len(files)}] {file_path.name}")
            result = organize_file(file_path, target_base, copy=True)
            results.append(result)

            if result["success"]:
                print(f"  [OK] -> {result['category']}")
            else:
                print(f"  [ERROR] {result.get('error', '')}")

    else:
        print(f"[ERROR] 路径不存在: {source}")
        sys.exit(1)

    # 生成索引
    print("\n" + "=" * 50)
    print("生成索引文件...")
    index_path = generate_markdown_index(target_base)
    print(f"[OK] 索引文件: {index_path}")

    # 统计
    success_count = sum(1 for r in results if r["success"])
    print(f"\n处理完成: {success_count}/{len(results)} 个文件")

    # 分类统计
    from collections import Counter
    categories = [r["category"] for r in results if r["success"]]
    cat_count = Counter(categories)
    print("\n分类统计:")
    for cat, count in cat_count.most_common():
        display = cat.split('-', 1)[1] if '-' in cat else cat
        print(f"  {display}: {count}")


if __name__ == "__main__":
    main()
