"""
健康检查服务模块
提供系统健康状态监控功能
检查数据库、存储、模型等组件的状态
"""

import os
import time
from pathlib import Path
from typing import Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy import text

from app.config.settings import settings
from app.core.logging import winston_logger
from app.services.embedding_service import EmbeddingService
from app.services.llm_service import LLMService


class HealthService:
    """
    健康检查服务类
    负责系统各组件的健康状态检查
    """
    
    def __init__(self):
        """初始化健康检查服务"""
        self.embedding_service = EmbeddingService()
        self.llm_service = LLMService()
    
    async def check_system_health(self, db: Session) -> Dict[str, Any]:
        """
        检查系统整体健康状态
        
        Args:
            db: 数据库会话
            
        Returns:
            Dict[str, Any]: 健康状态信息
        """
        try:
            winston_logger.debug("开始系统健康检查")
            
            # 检查各个组件
            database_status = await self._check_database(db)
            storage_status = await self._check_storage()
            embedding_status = await self._check_embedding_service()
            llm_status = await self._check_llm_service()
            
            # 确定整体状态
            overall_status = "healthy"
            if not all([
                database_status["healthy"],
                storage_status["healthy"],
                embedding_status["healthy"],
                llm_status["healthy"]
            ]):
                overall_status = "unhealthy"
            
            health_info = {
                "status": overall_status,
                "timestamp": time.time(),
                "components": {
                    "database": database_status,
                    "storage": storage_status,
                    "embedding": embedding_status,
                    "llm": llm_status
                }
            }
            
            winston_logger.debug(
                f"系统健康检查完成",
                status=overall_status,
                database_healthy=database_status["healthy"],
                storage_healthy=storage_status["healthy"],
                embedding_healthy=embedding_status["healthy"],
                llm_healthy=llm_status["healthy"]
            )
            
            return health_info
            
        except Exception as exc:
            winston_logger.error(
                f"系统健康检查失败: {str(exc)}",
                exception_type=type(exc).__name__
            )
            
            return {
                "status": "unhealthy",
                "timestamp": time.time(),
                "error": str(exc),
                "components": {}
            }
    
    async def _check_database(self, db: Session) -> Dict[str, Any]:
        """
        检查数据库连接状态
        
        Args:
            db: 数据库会话
            
        Returns:
            Dict[str, Any]: 数据库状态信息
        """
        try:
            # 执行简单查询测试连接
            result = db.execute(text("SELECT 1")).fetchone()
            
            if result and result[0] == 1:
                return {
                    "healthy": True,
                    "status": "connected",
                    "message": "数据库连接正常"
                }
            else:
                return {
                    "healthy": False,
                    "status": "error",
                    "message": "数据库查询异常"
                }
                
        except Exception as exc:
            return {
                "healthy": False,
                "status": "error",
                "message": f"数据库连接失败: {str(exc)}"
            }
    
    async def _check_storage(self) -> Dict[str, Any]:
        """
        检查存储系统状态
        
        Returns:
            Dict[str, Any]: 存储状态信息
        """
        try:
            # 检查上传目录
            upload_dir = Path(settings.upload_dir)
            upload_healthy = upload_dir.exists() and upload_dir.is_dir()
            
            # 检查向量目录
            vector_dir = Path(settings.vector_dir)
            vector_healthy = vector_dir.exists() and vector_dir.is_dir()
            
            # 检查数据库文件
            db_path = Path(settings.database_url.replace("sqlite:///", ""))
            db_healthy = db_path.exists() and db_path.is_file()
            
            overall_healthy = upload_healthy and vector_healthy and db_healthy
            
            return {
                "healthy": overall_healthy,
                "status": "ok" if overall_healthy else "error",
                "message": "存储系统正常" if overall_healthy else "存储系统异常",
                "details": {
                    "upload_dir": {
                        "exists": upload_healthy,
                        "path": str(upload_dir)
                    },
                    "vector_dir": {
                        "exists": vector_healthy,
                        "path": str(vector_dir)
                    },
                    "database_file": {
                        "exists": db_healthy,
                        "path": str(db_path)
                    }
                }
            }
            
        except Exception as exc:
            return {
                "healthy": False,
                "status": "error",
                "message": f"存储检查失败: {str(exc)}"
            }
    
    async def _check_embedding_service(self) -> Dict[str, Any]:
        """
        检查向量化服务状态
        
        Returns:
            Dict[str, Any]: 向量化服务状态信息
        """
        try:
            # 获取模型信息
            model_info = self.embedding_service.get_model_info()
            
            if model_info["is_loaded"]:
                return {
                    "healthy": True,
                    "status": "loaded",
                    "message": "向量化模型已加载",
                    "details": model_info
                }
            else:
                return {
                    "healthy": False,
                    "status": "not_loaded",
                    "message": "向量化模型未加载",
                    "details": model_info
                }
                
        except Exception as exc:
            return {
                "healthy": False,
                "status": "error",
                "message": f"向量化服务检查失败: {str(exc)}"
            }
    
    async def _check_llm_service(self) -> Dict[str, Any]:
        """
        检查LLM服务状态
        
        Returns:
            Dict[str, Any]: LLM服务状态信息
        """
        try:
            # 获取服务信息
            service_info = self.llm_service.get_service_info()
            
            if service_info["api_key_configured"]:
                # 测试连接
                connection_ok = await self.llm_service.test_connection()
                
                if connection_ok:
                    return {
                        "healthy": True,
                        "status": "connected",
                        "message": "LLM服务连接正常",
                        "details": service_info
                    }
                else:
                    return {
                        "healthy": False,
                        "status": "connection_failed",
                        "message": "LLM服务连接失败",
                        "details": service_info
                    }
            else:
                return {
                    "healthy": False,
                    "status": "not_configured",
                    "message": "LLM服务未配置",
                    "details": service_info
                }
                
        except Exception as exc:
            return {
                "healthy": False,
                "status": "error",
                "message": f"LLM服务检查失败: {str(exc)}"
            }
    
    async def get_system_stats(self, db: Session) -> Dict[str, Any]:
        """
        获取系统统计信息
        
        Args:
            db: 数据库会话
            
        Returns:
            Dict[str, Any]: 系统统计信息
        """
        try:
            # 统计文档数量
            from app.models.database import Document, Chunk, Answer, Citation
            
            total_documents = db.query(Document).count()
            total_chunks = db.query(Chunk).count()
            total_answers = db.query(Answer).count()
            total_citations = db.query(Citation).count()
            
            # 计算存储大小
            upload_dir = Path(settings.upload_dir)
            vector_dir = Path(settings.vector_dir)
            
            storage_size = 0
            if upload_dir.exists():
                storage_size += sum(f.stat().st_size for f in upload_dir.rglob('*') if f.is_file())
            if vector_dir.exists():
                storage_size += sum(f.stat().st_size for f in vector_dir.rglob('*') if f.is_file())
            
            return {
                "total_documents": total_documents,
                "total_chunks": total_chunks,
                "total_answers": total_answers,
                "total_citations": total_citations,
                "storage_size": storage_size,
                "storage_size_mb": round(storage_size / (1024 * 1024), 2)
            }
            
        except Exception as exc:
            winston_logger.error(
                f"获取系统统计信息失败: {str(exc)}",
                exception_type=type(exc).__name__
            )
            return {}
