"""
向量化服务模块
使用bge-large-zh模型生成文本向量
支持批量处理和缓存机制
"""

import numpy as np
import json
from typing import List, Dict, Any, Optional
from sentence_transformers import SentenceTransformer
import time
import hashlib

from app.config.settings import settings
from app.core.logging import winston_logger
from app.models.enums import EmbeddingModel


class EmbeddingService:
    """
    向量化服务类
    负责文本向量化和向量管理
    """
    
    def __init__(self):
        """初始化向量化服务"""
        self.model_name = settings.embedding_model
        self.dimension = settings.embedding_dimension
        self.batch_size = settings.embedding_batch_size
        self.model = None
        self._load_model()
    
    def _load_model(self) -> None:
        """
        加载向量化模型
        使用SentenceTransformer加载bge-large-zh模型
        """
        try:
            winston_logger.info(
                f"开始加载向量化模型: {self.model_name}",
                model_name=self.model_name,
                dimension=self.dimension
            )
            
            # 加载模型
            self.model = SentenceTransformer(self.model_name)
            
            # 验证模型维度
            test_vector = self.model.encode(["测试文本"])
            actual_dimension = len(test_vector[0])
            
            if actual_dimension != self.dimension:
                winston_logger.warn(
                    f"模型维度不匹配: 期望{self.dimension}, 实际{actual_dimension}",
                    expected_dimension=self.dimension,
                    actual_dimension=actual_dimension
                )
                self.dimension = actual_dimension
            
            winston_logger.info(
                f"向量化模型加载完成: {self.model_name}",
                model_name=self.model_name,
                dimension=self.dimension,
                batch_size=self.batch_size
            )
            
        except Exception as exc:
            winston_logger.error(
                f"向量化模型加载失败: {str(exc)}",
                model_name=self.model_name,
                exception_type=type(exc).__name__
            )
            raise exc
    
    async def generate_embedding(self, text: str) -> np.ndarray:
        """
        生成单个文本的向量
        
        Args:
            text: 输入文本
            
        Returns:
            np.ndarray: 文本向量
        """
        try:
            start_time = time.time()
            
            # 记录向量生成开始
            winston_logger.debug(
                f"开始生成向量",
                text_length=len(text),
                model=self.model_name
            )
            
            # 生成向量
            vector = self.model.encode([text])[0]
            
            # 计算耗时
            duration = time.time() - start_time
            
            # 记录向量生成完成
            winston_logger.log_embedding_generation(
                text_length=len(text),
                model=self.model_name,
                duration=duration
            )
            
            return vector
            
        except Exception as exc:
            winston_logger.error(
                f"向量生成失败: {str(exc)}",
                text_length=len(text),
                model=self.model_name,
                exception_type=type(exc).__name__
            )
            raise exc
    
    async def generate_batch_embeddings(self, texts: List[str]) -> List[np.ndarray]:
        """
        批量生成文本向量
        
        Args:
            texts: 文本列表
            
        Returns:
            List[np.ndarray]: 向量列表
        """
        try:
            start_time = time.time()
            
            # 记录批量向量生成开始
            winston_logger.info(
                f"开始批量生成向量",
                text_count=len(texts),
                batch_size=self.batch_size,
                model=self.model_name
            )
            
            vectors = []
            
            # 分批处理
            for i in range(0, len(texts), self.batch_size):
                batch_texts = texts[i:i + self.batch_size]
                
                # 生成批次向量
                batch_vectors = self.model.encode(batch_texts)
                vectors.extend(batch_vectors)
                
                winston_logger.debug(
                    f"批次向量生成完成",
                    batch_index=i // self.batch_size + 1,
                    batch_size=len(batch_texts),
                    total_processed=i + len(batch_texts)
                )
            
            # 计算总耗时
            duration = time.time() - start_time
            
            # 记录批量向量生成完成
            winston_logger.info(
                f"批量向量生成完成",
                text_count=len(texts),
                vector_count=len(vectors),
                duration=duration,
                average_time_per_text=duration / len(texts) if texts else 0
            )
            
            return vectors
            
        except Exception as exc:
            winston_logger.error(
                f"批量向量生成失败: {str(exc)}",
                text_count=len(texts),
                model=self.model_name,
                exception_type=type(exc).__name__
            )
            raise exc
    
    def vector_to_json(self, vector: np.ndarray) -> str:
        """
        将向量转换为JSON字符串
        
        Args:
            vector: 向量数组
            
        Returns:
            str: JSON字符串
        """
        return json.dumps(vector.tolist())
    
    def json_to_vector(self, json_str: str) -> np.ndarray:
        """
        将JSON字符串转换为向量
        
        Args:
            json_str: JSON字符串
            
        Returns:
            np.ndarray: 向量数组
        """
        return np.array(json.loads(json_str))
    
    def calculate_similarity(self, vector1: np.ndarray, vector2: np.ndarray) -> float:
        """
        计算两个向量的相似度
        
        Args:
            vector1: 向量1
            vector2: 向量2
            
        Returns:
            float: 相似度分数（0-1）
        """
        # 使用余弦相似度
        dot_product = np.dot(vector1, vector2)
        norm1 = np.linalg.norm(vector1)
        norm2 = np.linalg.norm(vector2)
        
        if norm1 == 0 or norm2 == 0:
            return 0.0
        
        similarity = dot_product / (norm1 * norm2)
        return float(similarity)
    
    def get_text_hash(self, text: str) -> str:
        """
        获取文本的哈希值，用于缓存
        
        Args:
            text: 输入文本
            
        Returns:
            str: 文本哈希值
        """
        return hashlib.md5(text.encode('utf-8')).hexdigest()
    
    def validate_vector(self, vector: np.ndarray) -> bool:
        """
        验证向量是否有效
        
        Args:
            vector: 向量数组
            
        Returns:
            bool: 向量是否有效
        """
        if not isinstance(vector, np.ndarray):
            return False
        
        if len(vector.shape) != 1:
            return False
        
        if len(vector) != self.dimension:
            return False
        
        if np.any(np.isnan(vector)) or np.any(np.isinf(vector)):
            return False
        
        return True
    
    def get_model_info(self) -> Dict[str, Any]:
        """
        获取模型信息
        
        Returns:
            Dict[str, Any]: 模型信息
        """
        return {
            "model_name": self.model_name,
            "dimension": self.dimension,
            "batch_size": self.batch_size,
            "is_loaded": self.model is not None
        }
