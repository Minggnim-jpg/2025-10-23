"""
健康检查API路由
提供系统健康状态监控接口
"""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from datetime import datetime

from app.config.database import get_db
from app.config.settings import settings
from app.core.logging import winston_logger
from app.models.schemas import HealthResponse
from app.services.health_service import HealthService

router = APIRouter()


@router.get("/health", response_model=HealthResponse)
async def health_check(
    db: Session = Depends(get_db),
    health_service: HealthService = Depends()
):
    """
    系统健康检查
    
    Args:
        db: 数据库会话
        health_service: 健康检查服务依赖
        
    Returns:
        HealthResponse: 健康状态信息
    """
    try:
        # 记录健康检查请求
        winston_logger.debug("执行健康检查")
        
        # 执行健康检查
        health_status = await health_service.check_system_health(db)
        
        # 记录健康检查结果
        winston_logger.debug(
            f"健康检查完成",
            status=health_status.status,
            database=health_status.database_status,
            storage=health_status.storage_status
        )
        
        return HealthResponse(
            status=health_status.status,
            version=settings.app_version,
            message="系统运行正常" if health_status.status == "healthy" else "系统异常",
            timestamp=datetime.utcnow()
        )
        
    except Exception as exc:
        winston_logger.error(
            f"健康检查失败: {str(exc)}",
            exception_type=type(exc).__name__
        )
        
        return HealthResponse(
            status="unhealthy",
            version=settings.app_version,
            message="健康检查失败",
            timestamp=datetime.utcnow()
        )
