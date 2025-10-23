"""
FAISS向量库服务模块
使用FAISS进行高效的向量检索和索引管理
支持相似度搜索和索引持久化
"""

import faiss
import numpy as np
import pickle
from pathlib import Path
from typing import List, Dict, Any, Optional, Tuple
import time

from app.config.settings import settings
from app.core.logging import winston_logger


class FAISSService:
    """
    FAISS向量库服务类
    负责向量索引的创建、更新和检索
    """
    
    def __init__(self):
        """初始化FAISS服务"""
        self.dimension = settings.embedding_dimension
        self.index_type = settings.faiss_index_type
        self.nprobe = settings.faiss_nprobe
        self.index = None
        self.metadata = {}
    
    async def create_index(
        self, 
        vectors: List[np.ndarray], 
        chunks: List[Dict[str, Any]], 
        index_path: str
    ) -> None:
        """
        创建FAISS索引
        
        Args:
            vectors: 向量列表
            chunks: 文本块元数据
            index_path: 索引文件路径
        """
        try:
            start_time = time.time()
            
            winston_logger.info(
                f"开始创建FAISS索引",
                vectors_count=len(vectors),
                dimension=self.dimension,
                index_type=self.index_type,
                index_path=index_path
            )
            
            # 创建索引
            self.index = self._create_faiss_index(len(vectors))
            
            # 转换为numpy数组
            vectors_array = np.array(vectors).astype('float32')
            
            # 添加到索引
            self.index.add(vectors_array)
            
            # 保存元数据
            self.metadata = {
                "chunks": chunks,
                "dimension": self.dimension,
                "index_type": self.index_type,
                "vectors_count": len(vectors),
                "created_at": time.time()
            }
            
            # 保存索引和元数据
            await self._save_index(index_path)
            
            duration = time.time() - start_time
            
            winston_logger.info(
                f"FAISS索引创建完成",
                vectors_count=len(vectors),
                dimension=self.dimension,
                duration=duration,
                index_path=index_path
            )
            
        except Exception as exc:
            winston_logger.error(
                f"FAISS索引创建失败: {str(exc)}",
                vectors_count=len(vectors),
                index_path=index_path,
                exception_type=type(exc).__name__
            )
            raise exc
    
    async def load_index(self, index_path: str) -> bool:
        """
        加载FAISS索引
        
        Args:
            index_path: 索引文件路径
            
        Returns:
            bool: 是否加载成功
        """
        try:
            winston_logger.info(f"开始加载FAISS索引: {index_path}")
            
            index_file = Path(index_path)
            metadata_file = Path(index_path + ".meta")
            
            if not index_file.exists() or not metadata_file.exists():
                winston_logger.warn(f"索引文件不存在: {index_path}")
                return False
            
            # 加载索引
            self.index = faiss.read_index(str(index_file))
            
            # 加载元数据
            with open(metadata_file, 'rb') as f:
                self.metadata = pickle.load(f)
            
            # 设置搜索参数
            if hasattr(self.index, 'nprobe'):
                self.index.nprobe = self.nprobe
            
            winston_logger.info(
                f"FAISS索引加载完成",
                index_path=index_path,
                vectors_count=self.metadata.get("vectors_count", 0),
                dimension=self.metadata.get("dimension", 0)
            )
            
            return True
            
        except Exception as exc:
            winston_logger.error(
                f"FAISS索引加载失败: {str(exc)}",
                index_path=index_path,
                exception_type=type(exc).__name__
            )
            return False
    
    async def search_similar(
        self, 
        query_vector: np.ndarray, 
        top_k: int = 8
    ) -> List[Dict[str, Any]]:
        """
        搜索相似向量
        
        Args:
            query_vector: 查询向量
            top_k: 返回数量
            
        Returns:
            List[Dict[str, Any]]: 搜索结果
        """
        try:
            if self.index is None:
                raise ValueError("索引未加载")
            
            start_time = time.time()
            
            winston_logger.debug(
                f"开始向量检索",
                top_k=top_k,
                query_dimension=len(query_vector)
            )
            
            # 确保查询向量是float32格式
            query_vector = query_vector.astype('float32').reshape(1, -1)
            
            # 执行搜索
            scores, indices = self.index.search(query_vector, top_k)
            
            # 构建结果
            results = []
            for i, (score, idx) in enumerate(zip(scores[0], indices[0])):
                if idx != -1:  # 有效结果
                    chunk_info = self.metadata["chunks"][idx]
                    result = {
                        "chunk_id": chunk_info["chunk_id"],
                        "doc_id": chunk_info["doc_id"],
                        "page": chunk_info["page"],
                        "text": chunk_info["text"],
                        "score": float(score),
                        "rank": i + 1,
                        "start_offset": chunk_info["start_offset"],
                        "end_offset": chunk_info["end_offset"]
                    }
                    results.append(result)
            
            duration = time.time() - start_time
            
            winston_logger.log_retrieval_query(
                query_length=len(query_vector[0]),
                top_k=top_k,
                results_count=len(results),
                duration=duration * 1000  # 转换为毫秒
            )
            
            return results
            
        except Exception as exc:
            winston_logger.error(
                f"向量检索失败: {str(exc)}",
                top_k=top_k,
                exception_type=type(exc).__name__
            )
            raise exc
    
    async def add_vectors(
        self, 
        vectors: List[np.ndarray], 
        chunks: List[Dict[str, Any]]
    ) -> None:
        """
        添加向量到现有索引
        
        Args:
            vectors: 新向量列表
            chunks: 新文本块元数据
        """
        try:
            if self.index is None:
                raise ValueError("索引未加载")
            
            winston_logger.info(
                f"开始添加向量到索引",
                new_vectors_count=len(vectors),
                current_vectors_count=self.index.ntotal
            )
            
            # 转换为numpy数组
            vectors_array = np.array(vectors).astype('float32')
            
            # 添加到索引
            self.index.add(vectors_array)
            
            # 更新元数据
            self.metadata["chunks"].extend(chunks)
            self.metadata["vectors_count"] = self.index.ntotal
            self.metadata["updated_at"] = time.time()
            
            winston_logger.info(
                f"向量添加完成",
                new_vectors_count=len(vectors),
                total_vectors_count=self.index.ntotal
            )
            
        except Exception as exc:
            winston_logger.error(
                f"添加向量失败: {str(exc)}",
                vectors_count=len(vectors),
                exception_type=type(exc).__name__
            )
            raise exc
    
    async def remove_vectors(self, chunk_ids: List[str]) -> None:
        """
        从索引中移除向量
        
        Args:
            chunk_ids: 要移除的文本块ID列表
        """
        try:
            if self.index is None:
                raise ValueError("索引未加载")
            
            winston_logger.info(
                f"开始从索引移除向量",
                chunk_ids_count=len(chunk_ids)
            )
            
            # 找到要移除的向量索引
            indices_to_remove = []
            for i, chunk in enumerate(self.metadata["chunks"]):
                if chunk["chunk_id"] in chunk_ids:
                    indices_to_remove.append(i)
            
            if not indices_to_remove:
                winston_logger.warn("没有找到要移除的向量")
                return
            
            # 创建新的索引（FAISS不支持直接删除）
            remaining_chunks = []
            remaining_vectors = []
            
            for i, chunk in enumerate(self.metadata["chunks"]):
                if i not in indices_to_remove:
                    remaining_chunks.append(chunk)
                    # 获取对应的向量
                    vector = self.index.reconstruct(i)
                    remaining_vectors.append(vector)
            
            # 重新创建索引
            if remaining_vectors:
                new_index = self._create_faiss_index(len(remaining_vectors))
                vectors_array = np.array(remaining_vectors).astype('float32')
                new_index.add(vectors_array)
                
                self.index = new_index
                self.metadata["chunks"] = remaining_chunks
                self.metadata["vectors_count"] = len(remaining_vectors)
                self.metadata["updated_at"] = time.time()
            
            winston_logger.info(
                f"向量移除完成",
                removed_count=len(indices_to_remove),
                remaining_count=len(remaining_chunks)
            )
            
        except Exception as exc:
            winston_logger.error(
                f"移除向量失败: {str(exc)}",
                chunk_ids_count=len(chunk_ids),
                exception_type=type(exc).__name__
            )
            raise exc
    
    def _create_faiss_index(self, vectors_count: int) -> faiss.Index:
        """
        创建FAISS索引
        
        Args:
            vectors_count: 向量数量
            
        Returns:
            faiss.Index: FAISS索引对象
        """
        if self.index_type == "IndexFlatIP":
            # 内积索引，适合余弦相似度
            index = faiss.IndexFlatIP(self.dimension)
        elif self.index_type == "IndexFlatL2":
            # L2距离索引
            index = faiss.IndexFlatL2(self.dimension)
        elif self.index_type == "IndexIVFFlat":
            # IVF索引，适合大规模数据
            quantizer = faiss.IndexFlatL2(self.dimension)
            index = faiss.IndexIVFFlat(quantizer, self.dimension, min(vectors_count, 100))
        else:
            # 默认使用内积索引
            index = faiss.IndexFlatIP(self.dimension)
        
        return index
    
    async def _save_index(self, index_path: str) -> None:
        """
        保存索引到文件
        
        Args:
            index_path: 索引文件路径
        """
        try:
            # 确保目录存在
            Path(index_path).parent.mkdir(parents=True, exist_ok=True)
            
            # 保存索引
            faiss.write_index(self.index, index_path)
            
            # 保存元数据
            metadata_path = index_path + ".meta"
            with open(metadata_path, 'wb') as f:
                pickle.dump(self.metadata, f)
            
            winston_logger.info(
                f"索引保存完成",
                index_path=index_path,
                metadata_path=metadata_path
            )
            
        except Exception as exc:
            winston_logger.error(
                f"索引保存失败: {str(exc)}",
                index_path=index_path,
                exception_type=type(exc).__name__
            )
            raise exc
    
    def get_index_info(self) -> Dict[str, Any]:
        """
        获取索引信息
        
        Returns:
            Dict[str, Any]: 索引信息
        """
        if self.index is None:
            return {"status": "not_loaded"}
        
        return {
            "status": "loaded",
            "vectors_count": self.index.ntotal,
            "dimension": self.dimension,
            "index_type": self.index_type,
            "nprobe": self.nprobe,
            "metadata": self.metadata
        }
