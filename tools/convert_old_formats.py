#!/usr/bin/env python3
"""
批量转换旧格式文件为新版格式

支持的转换:
- .ppt → .pptx (需要安装 LibreOffice 或 Microsoft Office)
- .doc → .docx (需要安装 LibreOffice 或 Microsoft Office)
- .xls → .xlsx (需要安装 LibreOffice 或 Microsoft Office)

用法:
    python tools/convert_old_formats.py <输入文件夹> [输出文件夹]

示例:
    python tools/convert_old_formats.py "F:/claude.整理 (2)/00-待转换格式"
    python tools/convert_old_formats.py "F:/claude.整理 (2)/00-待转换格式" "F:/converted"
"""

import sys
import subprocess
import os
from pathlib import Path
from typing import List, Tuple


def find_libreoffice() -> str:
    """查找 LibreOffice 可执行文件"""
    possible_paths = [
        r"C:\Program Files\LibreOffice\program\soffice.exe",
        r"C:\Program Files (x86)\LibreOffice\program\soffice.exe",
        r"C:\Program Files\LibreOffice 5\program\soffice.exe",
        r"C:\Program Files (x86)\LibreOffice 5\program\soffice.exe",
    ]
    for path in possible_paths:
        if os.path.exists(path):
            return path
    return None


def convert_file(input_file: Path, output_dir: Path, libreoffice_path: str) -> Tuple[bool, str]:
    """
    使用 LibreOffice 转换单个文件

    Returns:
        (是否成功, 输出文件路径或错误信息)
    """
    try:
        # LibreOffice 命令
        cmd = [
            libreoffice_path,
            "--headless",
            "--convert-to", "pptx" if input_file.suffix == ".ppt" else
                          "docx" if input_file.suffix == ".doc" else
                          "xlsx" if input_file.suffix == ".xls" else "",
            "--outdir", str(output_dir),
            str(input_file)
        ]

        result = subprocess.run(cmd, capture_output=True, text=True, timeout=120)

        if result.returncode == 0:
            # 确定输出文件名
            new_ext = ".pptx" if input_file.suffix == ".ppt" else \
                     ".docx" if input_file.suffix == ".doc" else \
                     ".xlsx" if input_file.suffix == ".xls" else ""
            output_file = output_dir / (input_file.stem + new_ext)
            return True, str(output_file)
        else:
            return False, result.stderr

    except subprocess.TimeoutExpired:
        return False, "转换超时"
    except Exception as e:
        return False, str(e)


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)

    input_dir = Path(sys.argv[1])
    output_dir = Path(sys.argv[2]) if len(sys.argv) > 2 else input_dir / "converted"

    if not input_dir.exists():
        print(f"[ERROR] 输入目录不存在: {input_dir}")
        sys.exit(1)

    # 查找 LibreOffice
    libreoffice = find_libreoffice()
    if not libreoffice:
        print("[ERROR] 未找到 LibreOffice")
        print("请安装 LibreOffice 或手动转换文件:")
        print("  - .ppt → .pptx")
        print("  - .doc → .docx")
        print("  - .xls → .xlsx")
        sys.exit(1)

    print(f"[INFO] 使用 LibreOffice: {libreoffice}")
    print(f"[INFO] 输入目录: {input_dir}")
    print(f"[INFO] 输出目录: {output_dir}")
    print("-" * 50)

    # 创建输出目录
    output_dir.mkdir(parents=True, exist_ok=True)

    # 查找旧格式文件
    old_extensions = {".ppt", ".doc", ".xls"}
    files = [f for f in input_dir.iterdir() if f.is_file() and f.suffix.lower() in old_extensions]

    if not files:
        print("[INFO] 未找到旧格式文件 (.ppt, .doc, .xls)")
        sys.exit(0)

    print(f"[INFO] 发现 {len(files)} 个待转换文件")
    print()

    # 批量转换
    success_count = 0
    failed_files = []

    for i, file_path in enumerate(files, 1):
        print(f"[{i}/{len(files)}] 转换: {file_path.name}")
        success, result = convert_file(file_path, output_dir, libreoffice)

        if success:
            print(f"   [OK] → {Path(result).name}")
            success_count += 1
        else:
            print(f"   [ERROR] {result}")
            failed_files.append(file_path.name)

    # 统计
    print()
    print("=" * 50)
    print(f"[STATS] 转换完成: {success_count}/{len(files)}")

    if failed_files:
        print(f"\n[FAILED] 以下文件转换失败:")
        for name in failed_files:
            print(f"  - {name}")

    print()
    print(f"[INFO] 转换后的文件保存在: {output_dir}")
    print("[INFO] 转换完成后，可以重新导入知识库:")
    print(f"  python main.py import-dir \"{output_dir}\" --db-path \"F:/claude.整理 (2)/knowledge_base\"")


if __name__ == "__main__":
    main()
