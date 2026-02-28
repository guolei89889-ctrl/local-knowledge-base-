"""
向量存储模块 - 基于ChromaDB的本地向量存储
"""
from pathlib import Path
from typing import List, Dict, Optional, Any
import uuid

try:
    import chromadb
    from chromadb.config import Settings
    CHROMADB_AVAILABLE = True
except ImportError:
    CHROMADB_AVAILABLE = False
    print("[WARN] ChromaDB not installed, run: pip install chromadb")

from ..core.models import Chunk, Document, SearchResult


class VectorStore:
    """向量存储器"""

    def __init__(self,
                 collection_name: str = "documents",
                 persist_directory: str = "./chroma_db",
                 embedding_dimension: int = 768):
        """
        Args:
            collection_name: 集合名称
            persist_directory: 持久化目录
            embedding_dimension: 嵌入向量维度
        """
        if not CHROMADB_AVAILABLE:
            raise ImportError("ChromaDB未安装，请运行: pip install chromadb")

        self.collection_name = collection_name
        self.persist_directory = Path(persist_directory)
        self.embedding_dimension = embedding_dimension

        # 创建客户端
        self.client = chromadb.PersistentClient(
            path=str(self.persist_directory),
            settings=Settings(
                anonymized_telemetry=False,
                allow_reset=True,
            )
        )

        # 获取或创建集合
        self.collection = self._get_or_create_collection()

    def _get_or_create_collection(self):
        """获取或创建集合"""
        try:
            collection = self.client.get_collection(name=self.collection_name)
            print(f"[DB] Using existing collection: {self.collection_name}")
        except Exception:
            collection = self.client.create_collection(
                name=self.collection_name,
                metadata={"hnsw:space": "cosine"}  # 使用余弦相似度
            )
            print(f"[DB] Created new collection: {self.collection_name}")
        return collection

    def add_chunks(self, chunks: List[Chunk]) -> bool:
        """
        添加文本块到向量存储

        Args:
            chunks: 文本块列表（需包含embedding）

        Returns:
            是否成功
        """
        if not chunks:
            return True

        # 准备数据
        ids = [chunk.id for chunk in chunks]
        embeddings = [chunk.embedding for chunk in chunks if chunk.embedding]
        documents = [chunk.content for chunk in chunks]
        metadatas = [{
            "document_id": chunk.document_id,
            "chunk_index": chunk.index,
            **chunk.metadata
        } for chunk in chunks]

        if len(embeddings) != len(chunks):
            raise ValueError("所有块必须包含embedding")

        # 批量添加
        self.collection.add(
            ids=ids,
            embeddings=embeddings,
            documents=documents,
            metadatas=metadatas
        )

        print(f"[OK] Added {len(chunks)} vectors")
        return True

    def add_document(self, document: Document, chunks: List[Chunk]) -> bool:
        """
        添加完整文档

        Args:
            document: 文档对象
            chunks: 文本块列表

        Returns:
            是否成功
        """
        # 先删除已存在的文档
        self.delete_document(document.id)

        # 添加新块
        return self.add_chunks(chunks)

    def search(self, query_embedding: List[float], top_k: int = 5,
               filters: Optional[Dict] = None) -> List[SearchResult]:
        """
        向量搜索

        Args:
            query_embedding: 查询向量
            top_k: 返回结果数量
            filters: 元数据过滤条件

        Returns:
            搜索结果列表
        """
        results = self.collection.query(
            query_embeddings=[query_embedding],
            n_results=top_k,
            where=filters,
            include=["documents", "metadatas", "distances"]
        )

        search_results = []
        for i, (doc_id, document, metadata, distance) in enumerate(zip(
            results["ids"][0],
            results["documents"][0],
            results["metadatas"][0],
            results["distances"][0]
        )):
            # 余弦距离转相似度
            score = 1 - distance

            chunk = Chunk(
                id=doc_id,
                document_id=metadata.get("document_id", ""),
                content=document,
                metadata={k: v for k, v in metadata.items() if k not in ["document_id", "chunk_index"]},
                index=metadata.get("chunk_index", i)
            )

            search_results.append(SearchResult(chunk=chunk, score=score))

        return search_results

    def delete_document(self, document_id: str) -> bool:
        """
        删除文档的所有块

        Args:
            document_id: 文档ID

        Returns:
            是否成功
        """
        try:
            self.collection.delete(where={"document_id": document_id})
            return True
        except Exception as e:
            print(f"[WARN] Delete document failed: {e}")
            return False

    def get_collection_stats(self) -> Dict[str, Any]:
        """获取集合统计信息"""
        count = self.collection.count()
        return {
            "collection_name": self.collection_name,
            "total_chunks": count,
            "persist_directory": str(self.persist_directory),
            "embedding_dimension": self.embedding_dimension
        }

    def list_documents(self) -> List[str]:
        """列出所有文档ID"""
        results = self.collection.get(include=["metadatas"])
        if not results["metadatas"]:
            return []

        doc_ids = set()
        for metadata in results["metadatas"]:
            if metadata and "document_id" in metadata:
                doc_ids.add(metadata["document_id"])

        return sorted(list(doc_ids))

    def reset(self) -> bool:
        """重置集合（删除所有数据）"""
        try:
            self.client.delete_collection(name=self.collection_name)
            self.collection = self._get_or_create_collection()
            print(f"🗑️  已重置集合: {self.collection_name}")
            return True
        except Exception as e:
            print(f"❌ 重置失败: {e}")
            return False
