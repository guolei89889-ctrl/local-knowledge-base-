"""
本地嵌入模型 - 基于sentence-transformers的文本嵌入
"""
import numpy as np
from typing import List, Optional, Union
from pathlib import Path

try:
    from sentence_transformers import SentenceTransformer
    SENTENCE_TRANSFORMERS_AVAILABLE = True
except ImportError:
    SENTENCE_TRANSFORMERS_AVAILABLE = False
    print("[WARN] sentence-transformers not installed, run: pip install sentence-transformers")

from ..core.models import Chunk, Document


class LocalEmbedder:
    """本地嵌入模型"""

    # 推荐的本地模型
    RECOMMENDED_MODELS = {
        "bge-large-zh": "BAAI/bge-large-zh-v1.5",  # 中文最佳
        "bge-base-zh": "BAAI/bge-base-zh-v1.5",    # 中文轻量
        "bge-m3": "BAAI/bge-m3",                    # 多语言
        "paraphrase-multilingual": "paraphrase-multilingual-MiniLM-L12-v2",  # 轻量多语言
    }

    def __init__(self, model_name: str = "BAAI/bge-base-zh-v1.5", device: str = "auto"):
        """
        Args:
            model_name: HuggingFace模型名称或本地路径
            device: 计算设备 (auto/cpu/cuda)
        """
        if not SENTENCE_TRANSFORMERS_AVAILABLE:
            raise ImportError("sentence-transformers未安装")

        self.model_name = model_name
        self.device = self._resolve_device(device)
        self.model = None
        self._load_model()

    def _resolve_device(self, device: str) -> str:
        """Resolve 'auto' to actual device"""
        if device == "auto":
            import torch
            return "cuda" if torch.cuda.is_available() else "cpu"
        return device

    def _load_model(self):
        """加载模型"""
        print(f"[LOAD] Loading embedding model: {self.model_name}")
        self.model = SentenceTransformer(self.model_name, device=self.device)
        self.dimension = self.model.get_sentence_embedding_dimension()
        print(f"[OK] Model loaded, dimension: {self.dimension}")

    def embed(self, text: str) -> List[float]:
        """
        嵌入单个文本

        Args:
            text: 输入文本

        Returns:
            嵌入向量
        """
        # BGE模型需要添加instruction
        if "bge" in self.model_name.lower():
            text = f"Represent this sentence for searching relevant passages: {text}"

        embedding = self.model.encode(text, normalize_embeddings=True)
        return embedding.tolist()

    def embed_batch(self, texts: List[str], batch_size: int = 32) -> List[List[float]]:
        """
        批量嵌入文本

        Args:
            texts: 文本列表
            batch_size: 批处理大小

        Returns:
            嵌入向量列表
        """
        # 添加instruction
        if "bge" in self.model_name.lower():
            texts = [f"Represent this sentence for searching relevant passages: {t}" for t in texts]

        embeddings = self.model.encode(
            texts,
            batch_size=batch_size,
            normalize_embeddings=True,
            show_progress_bar=True
        )
        return embeddings.tolist()

    def embed_chunks(self, chunks: List[Chunk]) -> List[Chunk]:
        """
        为文本块生成嵌入

        Args:
            chunks: 文本块列表

        Returns:
            带有嵌入的文本块列表
        """
        texts = [chunk.content for chunk in chunks]
        embeddings = self.embed_batch(texts)

        for chunk, embedding in zip(chunks, embeddings):
            chunk.embedding = embedding

        return chunks

    def embed_query(self, query: str) -> List[float]:
        """
        嵌入查询（针对搜索优化）

        Args:
            query: 查询文本

        Returns:
            查询向量
        """
        # BGE模型查询需要不同的instruction
        if "bge" in self.model_name.lower():
            query = f"Represent this query for searching relevant passages: {query}"

        embedding = self.model.encode(query, normalize_embeddings=True)
        return embedding.tolist()

    def compute_similarity(self, text1: str, text2: str) -> float:
        """计算两个文本的相似度"""
        emb1 = self.embed(text1)
        emb2 = self.embed(text2)

        # 余弦相似度
        dot_product = sum(a * b for a, b in zip(emb1, emb2))
        return float(dot_product)

    @property
    def vector_dimension(self) -> int:
        """获取向量维度"""
        return self.dimension
