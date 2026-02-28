"""
简单导入测试
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

print("Testing imports...")

try:
    print("1. Importing core models...")
    from src.core.models import Document, Chunk, SearchResult
    print("   OK")

    print("2. Importing indexing modules...")
    from src.indexing.chunker import TextChunker
    print("   chunker OK")
    from src.indexing.vector_store import VectorStore
    print("   vector_store OK")

    print("3. Importing parsing module...")
    from src.parsing.docling_parser import DoclingParser
    print("   OK")

    print("4. Importing ingestion modules...")
    from src.ingestion.file_watcher import FileWatcher
    print("   file_watcher OK")
    from src.ingestion.batch_processor import BatchProcessor
    print("   batch_processor OK")

    print("\nAll imports successful!")

except Exception as e:
    print(f"\nImport failed: {type(e).__name__}: {e}")
    import traceback
    traceback.print_exc()
