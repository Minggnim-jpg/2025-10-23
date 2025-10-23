"""
Winston风格的日志配置模块
使用loguru提供结构化日志记录功能
支持不同日志级别和格式化输出
"""

import sys
from pathlib import Path
from loguru import logger
from typing import Dict, Any
import json
from datetime import datetime

from app.config.settings import settings


class WinstonLogger:
    """
    Winston风格的日志记录器
    提供结构化日志记录功能
    """
    
    def __init__(self):
        """初始化日志记录器"""
        self._setup_logger()
    
    def _setup_logger(self) -> None:
        """配置日志记录器"""
        # 移除默认处理器
        logger.remove()
        
        # 控制台输出配置
        logger.add(
            sys.stdout,
            format=self._get_console_format(),
            level=settings.log_level,
            colorize=True,
            backtrace=True,
            diagnose=True
        )
        
        # 文件输出配置
        log_file_path = Path(settings.log_file)
        log_file_path.parent.mkdir(parents=True, exist_ok=True)
        
        logger.add(
            str(log_file_path),
            format=self._get_file_format(),
            level=settings.log_level,
            rotation=settings.log_rotation,
            retention=settings.log_retention,
            compression="zip",
            backtrace=True,
            diagnose=True
        )
    
    def _get_console_format(self) -> str:
        """获取控制台日志格式"""
        return (
            "<green>{time:YYYY-MM-DD HH:mm:ss.SSS}</green> | "
            "<level>{level: <8}</level> | "
            "<cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> | "
            "<level>{message}</level>"
        )
    
    def _get_file_format(self) -> str:
        """获取文件日志格式"""
        return (
            "{time:YYYY-MM-DD HH:mm:ss.SSS} | "
            "{level: <8} | "
            "{name}:{function}:{line} | "
            "{message}"
        )
    
    def info(self, message: str, **kwargs: Any) -> None:
        """记录信息级别日志"""
        logger.bind(**kwargs).info(message)
    
    def warn(self, message: str, **kwargs: Any) -> None:
        """记录警告级别日志"""
        logger.bind(**kwargs).warning(message)
    
    def error(self, message: str, **kwargs: Any) -> None:
        """记录错误级别日志"""
        logger.bind(**kwargs).error(message)
    
    def debug(self, message: str, **kwargs: Any) -> None:
        """记录调试级别日志"""
        logger.bind(**kwargs).debug(message)
    
    def log_workflow(self, workflow: str, step: str, status: str, **kwargs: Any) -> None:
        """
        记录工作流程日志
        用于跟踪文档处理流程的各个步骤
        """
        logger.bind(
            workflow=workflow,
            step=step,
            status=status,
            timestamp=datetime.utcnow().isoformat(),
            **kwargs
        ).info(f"Workflow: {workflow} | Step: {step} | Status: {status}")
    
    def log_api_call(self, method: str, endpoint: str, status_code: int, 
                     duration: float, **kwargs: Any) -> None:
        """
        记录API调用日志
        用于监控API性能和状态
        """
        logger.bind(
            method=method,
            endpoint=endpoint,
            status_code=status_code,
            duration=duration,
            timestamp=datetime.utcnow().isoformat(),
            **kwargs
        ).info(f"API Call: {method} {endpoint} | Status: {status_code} | Duration: {duration}ms")
    
    def log_document_processing(self, doc_id: str, stage: str, 
                               progress: float, **kwargs: Any) -> None:
        """
        记录文档处理日志
        用于跟踪文档处理的各个阶段
        """
        logger.bind(
            doc_id=doc_id,
            stage=stage,
            progress=progress,
            timestamp=datetime.utcnow().isoformat(),
            **kwargs
        ).info(f"Document Processing: {doc_id} | Stage: {stage} | Progress: {progress}%")
    
    def log_embedding_generation(self, text_length: int, model: str, 
                                 duration: float, **kwargs: Any) -> None:
        """
        记录向量生成日志
        用于监控向量化性能
        """
        logger.bind(
            text_length=text_length,
            model=model,
            duration=duration,
            timestamp=datetime.utcnow().isoformat(),
            **kwargs
        ).info(f"Embedding Generation: Model: {model} | Text Length: {text_length} | Duration: {duration}s")
    
    def log_retrieval_query(self, query_length: int, top_k: int, 
                           results_count: int, duration: float, **kwargs: Any) -> None:
        """
        记录检索查询日志
        用于监控检索性能
        """
        logger.bind(
            query_length=query_length,
            top_k=top_k,
            results_count=results_count,
            duration=duration,
            timestamp=datetime.utcnow().isoformat(),
            **kwargs
        ).info(f"Retrieval Query: Top-K: {top_k} | Results: {results_count} | Duration: {duration}s")
    
    def log_llm_generation(self, model: str, prompt_length: int, 
                          response_length: int, duration: float, **kwargs: Any) -> None:
        """
        记录LLM生成日志
        用于监控LLM调用性能
        """
        logger.bind(
            model=model,
            prompt_length=prompt_length,
            response_length=response_length,
            duration=duration,
            timestamp=datetime.utcnow().isoformat(),
            **kwargs
        ).info(f"LLM Generation: Model: {model} | Prompt: {prompt_length} | Response: {response_length} | Duration: {duration}s")


# 全局日志记录器实例
winston_logger = WinstonLogger()


def get_logger() -> WinstonLogger:
    """
    获取日志记录器实例的依赖注入函数
    用于FastAPI的依赖注入系统
    """
    return winston_logger
