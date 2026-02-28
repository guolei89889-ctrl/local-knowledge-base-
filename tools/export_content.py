"""
导出数据库内容为Markdown文件
"""
import sys
import argparse
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent.resolve()))

from src.indexing.vector_store import VectorStore
from src.config import get_db_path

print("Exporting database content...")

# 解析参数
parser = argparse.ArgumentParser(description="导出知识库内容")
parser.add_argument("--db-path", default=get_db_path(), help="数据库路径")
args = parser.parse_args()

# 连接数据库
store = VectorStore(
    collection_name="documents",
    persist_directory=args.db_path,
    embedding_dimension=768
)

# 获取所有内容
results = store.collection.get(
    include=["documents", "metadatas"]
)

if not results or not results["documents"]:
    print("No content found")
    sys.exit(1)

# 导出到Markdown文件
output_file = Path("./exported_content.md")
with open(output_file, "w", encoding="utf-8") as f:
    f.write("# Exported Document Content\n\n")
    f.write(f"**Total Chunks:** {len(results['documents'])}\n\n")
    f.write("---\n\n")

    for i, (doc_id, doc, meta) in enumerate(zip(results["ids"], results["documents"], results["metadatas"]), 1):
        f.write(f"## Chunk {i}\n\n")
        f.write(f"- **ID:** `{doc_id}`\n")
        f.write(f"- **Source:** {meta.get('source_file', 'N/A')}\n")
        f.write(f"- **Document ID:** {meta.get('document_id', 'N/A')}\n")
        f.write(f"- **Chunk Index:** {meta.get('chunk_index', 'N/A')}\n\n")
        f.write("**Content:**\n\n")
        f.write(f"```\n{doc}\n```\n\n")
        f.write("---\n\n")

print(f"[OK] Content exported to: {output_file.absolute()}")
print(f"Total chunks: {len(results['documents'])}")
