"""
本地知识库全局配置
统一配置数据库路径、模型等参数
"""
import os
from pathlib import Path

# ============================================================
# 默认配置 (可根据需要修改)
# ============================================================

# 默认知识库数据库路径
# 可选值:
#   - "./chroma_db"  (本地当前目录)
#   - "F:\\claude.整理 (2)\\knowledge_base"  (指定存档目录)
#
# 建议: 与存档目录保持一致，避免数据分散
DEFAULT_DB_PATH = r"F:\claude.整理 (2)\knowledge_base"

# 默认存档目录（用于文件分类归档）
DEFAULT_ARCHIVE_DIR = r"F:\claude.整理 (2)"

# 嵌入模型配置
DEFAULT_EMBEDDING_MODEL = "BAAI/bge-base-zh-v1.5"
DEFAULT_CHUNK_SIZE = 512
DEFAULT_CHUNK_OVERLAP = 50

# ============================================================
# 路径辅助函数
# ============================================================

def get_db_path(custom_path: str = None) -> str:
    """
    获取数据库路径，优先级:
    1. 传入的参数
    2. 环境变量 KNOWLEDGE_BASE_DB_PATH
    3. 默认配置 DEFAULT_DB_PATH
    """
    if custom_path:
        return custom_path

    env_path = os.environ.get("KNOWLEDGE_BASE_DB_PATH")
    if env_path:
        return env_path

    return DEFAULT_DB_PATH


def get_archive_dir(custom_dir: str = None) -> str:
    """
    获取存档目录，优先级:
    1. 传入的参数
    2. 环境变量 KNOWLEDGE_BASE_ARCHIVE_DIR
    3. 默认配置 DEFAULT_ARCHIVE_DIR
    """
    if custom_dir:
        return custom_dir

    env_dir = os.environ.get("KNOWLEDGE_BASE_ARCHIVE_DIR")
    if env_dir:
        return env_dir

    return DEFAULT_ARCHIVE_DIR


# 确保目录存在
def ensure_dir(path: str) -> str:
    """确保目录存在，不存在则创建"""
    Path(path).mkdir(parents=True, exist_ok=True)
    return path
