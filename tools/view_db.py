"""
查看向量数据库内容

用法:
    python tools/view_db.py                    # 查看默认数据库
    python tools/view_db.py --db-path <path>   # 查看指定数据库
"""
import sys
import argparse
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent.resolve()))

from src.indexing.vector_store import VectorStore
from src.config import get_db_path


def main():
    default_db = get_db_path()
    parser = argparse.ArgumentParser(description="查看向量数据库内容")
    parser.add_argument("--db-path", default=default_db,
                       help=f"数据库路径 (默认: {default_db})")
    parser.add_argument("--collection", default="documents",
                       help="集合名称 (默认: documents)")
    args = parser.parse_args()

    print("=" * 60)
    print("Vector Database Viewer")
    print("=" * 60)

    # 连接数据库
    store = VectorStore(
        collection_name=args.collection,
        persist_directory=args.db_path,
        embedding_dimension=768
    )

    # 统计信息
    print(f"\n[Database Path]: {args.db_path}")
    stats = store.get_collection_stats()
    for key, value in stats.items():
        print(f"  {key}: {value}")

    # 列出所有文档
    print("\n[Documents]:")
    doc_ids = store.list_documents()
    if doc_ids:
        for doc_id in doc_ids:
            print(f"  - {doc_id}")
    else:
        print("  No documents found")

    # 查看具体内容
    print("\n[Content Sample]:")
    results = store.collection.get(
        include=["documents", "metadatas"],
        limit=5
    )

    if results and results["documents"]:
        for i, (doc, meta) in enumerate(zip(results["documents"], results["metadatas"]), 1):
            print(f"\n  [{i}] ID: {results['ids'][i-1]}")
            print(f"      Source: {meta.get('source_file', 'N/A')}")
            print(f"      Content: {doc[:150]}..." if len(doc) > 150 else f"      Content: {doc}")
    else:
        print("  No content found")

    print("\n" + "=" * 60)


if __name__ == "__main__":
    main()
