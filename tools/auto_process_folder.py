#!/usr/bin/env python3
"""
一键自动处理文件夹 - 批量处理所有文档
用法: python auto_process_folder.py <文件夹路径>

功能:
- 自动识别所有支持的文件
- 文档 → 解析 → 知识库 → 分类归档
- 图片 → OCR → 知识库 → 归档
- 视频/音频 → 仅归档
- 自动生成索引
"""
import sys
import os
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

ARCHIVE_DIR = get_archive_dir()
KB_PATH = os.path.join(ARCHIVE_DIR, "knowledge_base")

SUPPORTED_EXTS = {'.pdf', '.docx', '.doc', '.xlsx', '.xls', '.pptx', '.ppt', '.txt', '.md', '.html', '.htm'}
MEDIA_EXTS = {'.mp4', '.avi', '.mkv', '.mov', '.wmv', '.flv', '.webm', '.mp3', '.wav', '.flac', '.aac', '.ogg', '.m4a', '.wma'}
IMAGE_EXTS = {'.jpg', '.jpeg', '.png', '.gif', '.bmp', '.tiff', '.webp'}
ALL_EXTS = SUPPORTED_EXTS | MEDIA_EXTS | IMAGE_EXTS


def log(msg: str):
    timestamp = datetime.now().strftime('%H:%M:%S')
    print(f"[{timestamp}] {msg}")


def process_all_files(source_dir: Path, archive_dir: Path, kb):
    """处理目录中的所有文件"""

    # 收集所有文件
    all_files = []
    for ext in ALL_EXTS:
        all_files.extend(source_dir.rglob(f"*{ext}"))
        all_files.extend(source_dir.rglob(f"*{ext.upper()}"))

    # 去重并过滤系统文件
    all_files = [f for f in set(all_files) if not f.name.startswith('~') and not f.name.startswith('.')]

    log(f"=" * 60)
    log(f"Found {len(all_files)} files in {source_dir}")
    log(f"=" * 60)

    if not all_files:
        log("No supported files found")
        return []

    results = []

    for i, file_path in enumerate(all_files, 1):
        log(f"\n[{i}/{len(all_files)}] {file_path.name}")

        ext = file_path.suffix.lower()

        try:
            if ext in MEDIA_EXTS:
                # 媒体文件：仅归档
                result = process_media(file_path, archive_dir)
            elif ext in IMAGE_EXTS:
                # 图片：OCR + 知识库
                result = process_image(file_path, archive_dir, kb)
            else:
                # 文档：解析 + 知识库 + 分类
                result = process_document(file_path, archive_dir, kb)

            results.append({**result, "file": file_path.name})

            # 显示进度
            if result.get("success"):
                log(f"  [OK] {result.get('action', 'Processed')}")
            else:
                log(f"  [FAIL] {result.get('error', 'Failed')}")

        except Exception as e:
            log(f"  [ERR] {e}")
            results.append({"success": False, "file": file_path.name, "error": str(e)})

    return results


def copy_to_pending_conversion(file_path: Path, archive_dir: Path, ext: str) -> dict:
    """将旧格式文件复制到待转换目录"""
    pending_dir = archive_dir / "00-待转换格式"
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
        f.write(f"来源: {file_path}\n")
        f.write(f"大小: {file_path.stat().st_size / 1024:.1f} KB\n")
        f.write(f"复制时间: {datetime.now().isoformat()}\n\n")
        f.write("说明: 此文件需要转换为新版格式后才能处理\n")
        f.write("转换方法:\n")
        if ext == ".doc":
            f.write("  1. 用 Microsoft Word 打开此文件\n")
            f.write("  2. 另存为 -> Word 文档 (*.docx)\n")
            f.write("  3. 或将此文件移动到源目录重新运行处理程序\n")
        elif ext == ".xls":
            f.write("  1. 用 Microsoft Excel 打开此文件\n")
            f.write("  2. 另存为 -> Excel 工作簿 (*.xlsx)\n")
            f.write("  3. 或将此文件移动到源目录重新运行处理程序\n")
        f.write("\n")
        f.write("或使用自动转换工具:\n")
        f.write(f"  python tools/convert_old_formats.py \"{pending_dir}\"\n")

    return {
        "success": True,
        "action": f"Copied to 00-待转换格式 ({ext} -> 待转换)",
        "category": "待转换格式"
    }


def process_ppt_file(file_path: Path, archive_dir: Path, kb) -> dict:
    """处理旧版PPT文件（仅归档+生成元数据）"""
    # 旧版PPT格式较复杂，暂时仅归档并创建描述文件
    pptx_dir = archive_dir / "09-演示文稿"
    pptx_dir.mkdir(exist_ok=True)

    # 复制PPT文件
    target = pptx_dir / file_path.name
    if target.exists():
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        target = pptx_dir / f"{file_path.stem}_{timestamp}{file_path.suffix}"

    shutil.copy2(file_path, target)

    # 创建描述文件
    desc_path = pptx_dir / f"{file_path.stem}_info.txt"
    with open(desc_path, 'w', encoding='utf-8') as f:
        f.write(f"Title: {file_path.stem}\n")
        f.write(f"Source: {file_path}\n")
        f.write(f"Format: PowerPoint 97-2003 (.ppt)\n")
        f.write(f"Size: {file_path.stat().st_size / 1024:.1f} KB\n")
        f.write(f"Archived: {datetime.now().isoformat()}\n")
        f.write(f"Note: Old PPT format - archived only\n")

    # 导入描述文件到知识库
    kb.import_document(str(desc_path))

    return {
        "success": True,
        "action": "PPT archived (legacy format)",
        "category": "演示文稿"
    }


def process_document(file_path: Path, archive_dir: Path, kb) -> dict:
    """处理文档"""
    ext = file_path.suffix.lower()

    # PPT文件特殊处理
    if ext == '.ppt':
        return process_ppt_file(file_path, archive_dir, kb)

    # DOC/XLS旧格式文件复制到待转换目录
    if ext in {'.doc', '.xls'}:
        return copy_to_pending_conversion(file_path, archive_dir, ext)

    converter = DocumentConverter()
    result = converter.convert(str(file_path))
    content = result.document.export_to_markdown()

    # 生成 Markdown 文件（同步生成）
    md_path = file_path.with_suffix('.md')
    try:
        with open(md_path, 'w', encoding='utf-8') as f:
            f.write(f"---\n")
            f.write(f"title: {file_path.stem}\n")
            f.write(f"source: {file_path}\n")
            f.write(f"converted_at: {datetime.now().isoformat()}\n")
            f.write(f"---\n\n")
            f.write(content)
        md_generated = True
    except Exception as e:
        log(f"  [WARN] MD generation failed: {e}")
        md_generated = False

    # 导入知识库（优先导入生成的MD文件）
    if md_generated and md_path.exists():
        kb.import_document(str(md_path))
    else:
        kb.import_document(str(file_path))

    # 智能分类
    organizer = FileOrganizer(archive_dir)
    org_result = organizer.organize_file(str(file_path), content_preview=content[:1000])

    category = org_result.get("category", "Unknown") if org_result.get("success") else "Unknown"

    return {
        "success": True,
        "action": f"Document → {category} (MD: {md_generated})",
        "category": category,
        "content_length": len(content),
        "md_generated": md_generated,
        "md_path": str(md_path) if md_generated else None
    }


def process_image(file_path: Path, archive_dir: Path, kb) -> dict:
    """处理图片 - OCR识别并生成MD"""
    converter = DocumentConverter()
    result = converter.convert(str(file_path))
    content = result.document.export_to_markdown()

    # 保存OCR结果为Markdown文件
    md_path = archive_dir / f"{file_path.stem}_ocr.md"
    with open(md_path, 'w', encoding='utf-8') as f:
        f.write(f"---\n")
        f.write(f"title: {file_path.stem} (OCR)\n")
        f.write(f"source: {file_path}\n")
        f.write(f"type: image_ocr\n")
        f.write(f"converted_at: {datetime.now().isoformat()}\n")
        f.write(f"---\n\n")
        f.write(f"## OCR识别结果\n\n")
        f.write(content)

    # 导入MD文件到知识库
    kb.import_document(str(md_path))

    # 复制原图片到图片目录
    img_dir = archive_dir / "07-图片资料"
    img_dir.mkdir(exist_ok=True)
    shutil.copy2(file_path, img_dir / file_path.name)

    return {
        "success": True,
        "action": "Image OCR → MD",
        "ocr_length": len(content),
        "md_path": str(md_path)
    }


def process_media(file_path: Path, archive_dir: Path) -> dict:
    """处理媒体文件"""
    media_dir = archive_dir / "98-视频音频"
    media_dir.mkdir(exist_ok=True)

    target = media_dir / file_path.name
    if target.exists():
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        target = media_dir / f"{file_path.stem}_{timestamp}{file_path.suffix}"

    shutil.copy2(file_path, target)
    size_mb = file_path.stat().st_size / (1024 * 1024)

    return {
        "success": True,
        "action": f"Media ({size_mb:.1f}MB)",
        "size_mb": round(size_mb, 2)
    }


def print_summary(results: list, archive_dir: Path):
    """打印汇总"""
    success = [r for r in results if r.get("success")]
    failed = [r for r in results if not r.get("success")]

    log(f"\n" + "=" * 60)
    log("SUMMARY")
    log(f"=" * 60)
    log(f"Total: {len(results)}")
    log(f"Success: {len(success)}")
    log(f"Failed: {len(failed)}")

    # 分类统计
    categories = {}
    for r in success:
        cat = r.get("category", "Media/Other")
        categories[cat] = categories.get(cat, 0) + 1

    if categories:
        log(f"\nCategories:")
        for cat, count in categories.items():
            log(f"  - {cat}: {count}")

    if failed:
        log(f"\nFailed files:")
        for r in failed:
            log(f"  - {r['file']}: {r.get('error', 'Unknown')}")

    log(f"\nOutput: {archive_dir}")
    log(f"Index: {archive_dir / '文档索引.md'}")
    log("=" * 60)


def main():
    # 获取文件夹路径
    if len(sys.argv) > 1:
        source_dir = Path(sys.argv[1])
    else:
        # 默认路径
        source_dir = Path(r"G:\待处理文档")

    if not source_dir.exists():
        log(f"[ERROR] Directory not found: {source_dir}")
        log("Creating directory...")
        source_dir.mkdir(parents=True, exist_ok=True)

    archive_dir = Path(ARCHIVE_DIR)
    archive_dir.mkdir(parents=True, exist_ok=True)

    log("=" * 60)
    log("AUTO PROCESS FOLDER")
    log("=" * 60)
    log(f"Source: {source_dir}")
    log(f"Archive: {archive_dir}")

    # 初始化知识库
    log("\nInitializing Knowledge Base...")
    kb = DocumentKnowledgeBase(
        db_path=KB_PATH,
        embedding_model="BAAI/bge-base-zh-v1.5"
    )
    log("KB ready\n")

    # 处理所有文件
    results = process_all_files(source_dir, archive_dir, kb)

    # 生成索引
    if results:
        log("\nGenerating index...")
        try:
            index_gen = MarkdownIndexGenerator(archive_dir)
            index_path = index_gen.generate_index()
            index_name = Path(index_path).name if isinstance(index_path, str) else index_path.name
            log(f"Index: {index_name}")
        except Exception as e:
            log(f"Index error: {e}")

    # 打印汇总
    print_summary(results, archive_dir)

    log("\nDone!")


if __name__ == "__main__":
    main()
