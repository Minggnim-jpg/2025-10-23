"""
重排序服务模块
使用bge-reranker模型对检索结果进行重新排序
提高检索结果的相关性和准确性
"""

import time
from typing import List, Dict, Any
from sentence_transformers import CrossEncoder
import numpy as np

from app.config.settings import settings
from app.core.logging import winston_logger
from app.models.enums import RerankModel


class RerankService:
    """
    重排序服务类
    负责对检索结果进行重新排序
    """
    
    def __init__(self):
        """初始化重排序服务"""
        self.model_name = settings.rerank_model
        self.model = None
        self._load_model()
    
    def _load_model(self) -> None:
        """
        加载重排序模型
        使用CrossEncoder加载bge-reranker模型
        """
        try:
            winston_logger.info(
                f"开始加载重排序模型: {self.model_name}",
                model_name=self.model_name
            )
            
            # 加载模型
            self.model = CrossEncoder(self.model_name)
            
            winston_logger.info(
                f"重排序模型加载完成: {self.model_name}",
                model_name=self.model_name
            )
            
        except Exception as exc:
            winston_logger.error(
                f"重排序模型加载失败: {str(exc)}",
                model_name=self.model_name,
                exception_type=type(exc).__name__
            )
            raise exc
    
    async def rerank_results(
        self, 
        query: str, 
        search_results: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """
        对检索结果进行重新排序
        
        Args:
            query: 查询文本
            search_results: 检索结果列表
            
        Returns:
            List[Dict[str, Any]]: 重新排序后的结果
        """
        try:
            if not search_results:
                return search_results
            
            start_time = time.time()
            
            # 记录重排序开始
            winston_logger.info(
                f"开始重排序检索结果",
                query_length=len(query),
                results_count=len(search_results),
                model=self.model_name
            )
            
            # 准备输入对
            pairs = []
            for result in search_results:
                text = result["text"]
                pairs.append([query, text])
            
            # 计算重排序分数
            rerank_scores = self.model.predict(pairs)
            
            # 更新结果分数和排序
            for i, result in enumerate(search_results):
                result["rerank_score"] = float(rerank_scores[i])
                result["original_score"] = result["score"]
                result["score"] = float(rerank_scores[i])
            
            # 按重排序分数排序
            reranked_results = sorted(
                search_results, 
                key=lambda x: x["rerank_score"], 
                reverse=True
            )
            
            # 更新排序位置
            for i, result in enumerate(reranked_results):
                result["rank"] = i + 1
            
            # 计算耗时
            duration = time.time() - start_time
            
            # 记录重排序完成
            winston_logger.info(
                f"重排序完成",
                query_length=len(query),
                results_count=len(reranked_results),
                duration=duration,
                model=self.model_name
            )
            
            return reranked_results
            
        except Exception as exc:
            winston_logger.error(
                f"重排序失败: {str(exc)}",
                query_length=len(query),
                results_count=len(search_results),
                model=self.model_name,
                exception_type=type(exc).__name__
            )
            # 如果重排序失败，返回原始结果
            return search_results
    
    async def rerank_with_threshold(
        self, 
        query: str, 
        search_results: List[Dict[str, Any]], 
        threshold: float = 0.5
    ) -> List[Dict[str, Any]]:
        """
        带阈值过滤的重排序
        
        Args:
            query: 查询文本
            search_results: 检索结果列表
            threshold: 相似度阈值
            
        Returns:
            List[Dict[str, Any]]: 过滤和排序后的结果
        """
        try:
            # 先进行重排序
            reranked_results = await self.rerank_results(query, search_results)
            
            # 过滤低分结果
            filtered_results = [
                result for result in reranked_results 
                if result["rerank_score"] >= threshold
            ]
            
            winston_logger.info(
                f"重排序阈值过滤完成",
                original_count=len(search_results),
                filtered_count=len(filtered_results),
                threshold=threshold
            )
            
            return filtered_results
            
        except Exception as exc:
            winston_logger.error(
                f"阈值重排序失败: {str(exc)}",
                threshold=threshold,
                exception_type=type(exc).__name__
            )
            return search_results
    
    def get_model_info(self) -> Dict[str, Any]:
        """
        获取模型信息
        
        Returns:
            Dict[str, Any]: 模型信息
        """
        return {
            "model_name": self.model_name,
            "is_loaded": self.model is not None,
            "model_type": "CrossEncoder"
        }
