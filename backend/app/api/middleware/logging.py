"""
日志记录中间件
记录所有API请求和响应的详细信息
用于监控和调试
"""

from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware
import time
import uuid
from typing import Callable

from app.core.logging import winston_logger


class LoggingMiddleware(BaseHTTPMiddleware):
    """
    日志记录中间件
    记录所有HTTP请求和响应的详细信息
    """
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """
        处理请求和响应
        记录请求开始和结束的详细信息
        """
        # 生成请求ID
        request_id = str(uuid.uuid4())
        
        # 记录请求开始
        start_time = time.time()
        
        winston_logger.info(
            f"请求开始: {request.method} {request.url.path}",
            request_id=request_id,
            method=request.method,
            path=request.url.path,
            query_params=str(request.query_params),
            client_ip=request.client.host if request.client else None,
            user_agent=request.headers.get("user-agent")
        )
        
        # 处理请求
        response = await call_next(request)
        
        # 计算处理时间
        process_time = (time.time() - start_time) * 1000  # 转换为毫秒
        
        # 记录请求结束
        winston_logger.log_api_call(
            method=request.method,
            endpoint=request.url.path,
            status_code=response.status_code,
            duration=process_time,
            request_id=request_id,
            client_ip=request.client.host if request.client else None
        )
        
        # 添加请求ID到响应头
        response.headers["X-Request-ID"] = request_id
        response.headers["X-Process-Time"] = str(process_time)
        
        return response
