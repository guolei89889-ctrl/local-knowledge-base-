#!/usr/bin/env python3
"""
视频/音频文件归档脚本
仅归档，不处理内容
"""
import os
import shutil
from pathlib import Path
from datetime import datetime

# 配置
ARCHIVE_DIR = r"F:\claude.整理 (2)"
VIDEO_DIR = os.path.join(ARCHIVE_DIR, "98-视频音频")

# 视频/音频文件扩展名
VIDEO_EXTENSIONS = {'.mp4', '.avi', '.mkv', '.mov', '.wmv', '.flv', '.webm', '.m4v', '.mpg', '.mpeg'}
AUDIO_EXTENSIONS = {'.mp3', '.wav', '.flac', '.aac', '.ogg', '.m4a', '.wma', '.opus'}
ALL_MEDIA_EXTENSIONS = VIDEO_EXTENSIONS | AUDIO_EXTENSIONS


def archive_media_file(source_path: str, copy: bool = True) -> dict:
    """
    归档媒体文件

    Args:
        source_path: 源文件路径
        copy: True=复制, False=移动

    Returns:
        归档结果
    """
    source = Path(source_path)

    if not source.exists():
        return {"success": False, "error": "File not found"}

    # 检查扩展名
    ext = source.suffix.lower()
    if ext not in ALL_MEDIA_EXTENSIONS:
        return {"success": False, "error": f"Not a media file: {ext}"}

    # 创建目标目录
    target_dir = Path(VIDEO_DIR)
    target_dir.mkdir(parents=True, exist_ok=True)

    # 目标路径
    target = target_dir / source.name

    # 如果已存在，添加时间戳
    if target.exists():
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        target = target_dir / f"{source.stem}_{timestamp}{source.suffix}"

    try:
        # 获取文件信息
        file_size = source.stat().st_size
        file_size_mb = file_size / (1024 * 1024)

        # 复制或移动
        if copy:
            shutil.copy2(source_path, target)
            action = "copied"
        else:
            shutil.move(source_path, target)
            action = "moved"

        # 判断类型
        file_type = "Video" if ext in VIDEO_EXTENSIONS else "Audio"

        return {
            "success": True,
            "source": str(source),
            "target": str(target),
            "action": action,
            "type": file_type,
            "size_mb": round(file_size_mb, 2),
            "extension": ext
        }

    except Exception as e:
        return {"success": False, "error": str(e)}


def create_media_index():
    """创建媒体文件索引"""
    index_path = Path(VIDEO_DIR) / "_视频音频索引.md"

    content = f"""# 视频音频文件索引

> 生成时间: {datetime.now().strftime('%Y年%m月%d日 %H:%M')}

## 目录

{VIDEO_DIR}

## 文件列表

"""

    # 扫描所有媒体文件
    media_files = []
    for ext in ALL_MEDIA_EXTENSIONS:
        media_files.extend(Path(VIDEO_DIR).glob(f"*{ext}"))
        media_files.extend(Path(VIDEO_DIR).glob(f"*{ext.upper()}"))

    # 去重并排序
    media_files = sorted(set(media_files), key=lambda x: x.stat().st_mtime, reverse=True)

    # 视频文件
    videos = [f for f in media_files if f.suffix.lower() in VIDEO_EXTENSIONS]
    if videos:
        content += "### 视频文件 ({}个)\n\n".format(len(videos))
        content += "| 文件名 | 大小 | 修改时间 |\n"
        content += "|--------|------|----------|\n"
        for f in videos:
            size_mb = f.stat().st_size / (1024 * 1024)
            mtime = datetime.fromtimestamp(f.stat().st_mtime).strftime('%Y-%m-%d %H:%M')
            content += f"| {f.name} | {size_mb:.1f} MB | {mtime} |\n"
        content += "\n"

    # 音频文件
    audios = [f for f in media_files if f.suffix.lower() in AUDIO_EXTENSIONS]
    if audios:
        content += "### 音频文件 ({}个)\n\n".format(len(audios))
        content += "| 文件名 | 大小 | 修改时间 |\n"
        content += "|--------|------|----------|\n"
        for f in audios:
            size_mb = f.stat().st_size / (1024 * 1024)
            mtime = datetime.fromtimestamp(f.stat().st_mtime).strftime('%Y-%m-%d %H:%M')
            content += f"| {f.name} | {size_mb:.1f} MB | {mtime} |\n"
        content += "\n"

    # 统计
    total_size = sum(f.stat().st_size for f in media_files) / (1024 * 1024 * 1024)
    content += f"""
## 统计

- 视频文件: {len(videos)} 个
- 音频文件: {len(audios)} 个
- 总文件数: {len(media_files)} 个
- 总大小: {total_size:.2f} GB

---

*自动生成于 {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}*
"""

    with open(index_path, 'w', encoding='utf-8') as f:
        f.write(content)

    return str(index_path)


def main():
    print("=" * 70)
    print("视频/音频文件归档")
    print("=" * 70)

    # 要处理的文件列表
    media_files = [
        r"c:\Users\wufen\Desktop\da55f153efa58a38b73613104dfd3f61.mp4",
    ]

    print(f"\n[Config]")
    print(f"  Archive Directory: {ARCHIVE_DIR}")
    print(f"  Video Directory: {VIDEO_DIR}")
    print(f"  Files to process: {len(media_files)}")

    # 确保目录存在
    Path(VIDEO_DIR).mkdir(parents=True, exist_ok=True)
    print(f"\n  [OK] Directory ready: {VIDEO_DIR}")

    # 处理每个文件
    print("\n[Processing]")
    results = []
    for file_path in media_files:
        print(f"\n  File: {Path(file_path).name}")

        if not os.path.exists(file_path):
            print(f"  [SKIP] File not found: {file_path}")
            continue

        result = archive_media_file(file_path, copy=True)
        results.append(result)

        if result["success"]:
            print(f"  [OK] {result['action'].upper()}")
            print(f"  Type: {result['type']}")
            print(f"  Size: {result['size_mb']} MB")
            print(f"  Target: {Path(result['target']).name}")
        else:
            print(f"  [ERROR] {result.get('error', 'Unknown')}")

    # 生成索引
    print("\n[Generating Index]")
    index_path = create_media_index()
    print(f"  [OK] Index: {index_path}")

    # 汇总
    print("\n" + "=" * 70)
    print("SUMMARY")
    print("=" * 70)

    success_count = sum(1 for r in results if r.get("success"))
    total_size = sum(r.get("size_mb", 0) for r in results if r.get("success"))

    print(f"  Total files: {len(results)}")
    print(f"  Success: {success_count}")
    print(f"  Failed: {len(results) - success_count}")
    print(f"  Total size: {total_size:.2f} MB")
    print(f"\n  Video folder: {VIDEO_DIR}")
    print("=" * 70)


if __name__ == "__main__":
    main()
