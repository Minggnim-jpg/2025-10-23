"""
错误处理中间件
统一处理应用中的各种错误和异常
提供友好的错误响应格式
"""

from fastapi import Request, Response
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware
import time
import uuid
from typing import Callable

from app.core.logging import winston_logger
from app.models.enums import ErrorCode


class ErrorHandlerMiddleware(BaseHTTPMiddleware):
    """
    错误处理中间件
    捕获和处理应用中的各种错误
    """
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """
        处理请求和响应
        捕获异常并返回统一的错误格式
        """
        try:
            response = await call_next(request)
            return response
        except Exception as exc:
            # 生成错误ID用于追踪
            error_id = str(uuid.uuid4())
            
            # 记录错误日志
            winston_logger.error(
                f"中间件捕获异常: {str(exc)}",
                error_id=error_id,
                path=request.url.path,
                method=request.method,
                exception_type=type(exc).__name__
            )
            
            # 返回统一错误响应
            return JSONResponse(
                status_code=500,
                content={
                    "success": False,
                    "error": ErrorCode.INTERNAL_ERROR,
                    "message": "服务器内部错误",
                    "error_id": error_id,
                    "timestamp": time.time()
                }
            )
