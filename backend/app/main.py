"""
FastAPI主应用入口
配置应用实例、中间件、路由和异常处理
"""

from fastapi import FastAPI, Request, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException
import time
import uuid
from contextlib import asynccontextmanager

from app.config.settings import settings
from app.config.database import create_tables
from app.core.logging import winston_logger
from app.api.routes import upload, document, chat, health
from app.api.middleware.error import ErrorHandlerMiddleware
from app.api.middleware.logging import LoggingMiddleware


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    应用生命周期管理
    在应用启动和关闭时执行必要的初始化操作
    """
    # 启动时执行
    winston_logger.info("应用启动中...", app_name=settings.app_name, version=settings.app_version)
    
    # 确保目录存在
    settings.ensure_directories()
    winston_logger.info("目录结构已创建", 
                       upload_dir=settings.upload_dir,
                       vector_dir=settings.vector_dir,
                       log_file=settings.log_file)
    
    # 创建数据库表
    create_tables()
    winston_logger.info("数据库表已创建")
    
    winston_logger.info("应用启动完成", 
                       host=settings.host, 
                       port=settings.port,
                       debug=settings.debug)
    
    yield
    
    # 关闭时执行
    winston_logger.info("应用关闭中...")


# 创建FastAPI应用实例
app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="基于RAG的文档问答系统",
    docs_url="/docs" if settings.debug else None,
    redoc_url="/redoc" if settings.debug else None,
    lifespan=lifespan
)

# 添加CORS中间件
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=settings.cors_methods,
    allow_headers=["*"],
)

# 添加受信任主机中间件
app.add_middleware(
    TrustedHostMiddleware,
    allowed_hosts=["*"] if settings.debug else ["localhost", "127.0.0.1"]
)

# 添加自定义中间件
app.add_middleware(ErrorHandlerMiddleware)
app.add_middleware(LoggingMiddleware)


# 全局异常处理器
@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(request: Request, exc: StarletteHTTPException):
    """
    处理HTTP异常
    将HTTP异常转换为统一的错误响应格式
    """
    winston_logger.error(
        f"HTTP异常: {exc.status_code} - {exc.detail}",
        status_code=exc.status_code,
        path=request.url.path,
        method=request.method
    )
    
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "success": False,
            "error": "HTTP_ERROR",
            "message": exc.detail,
            "status_code": exc.status_code,
            "timestamp": time.time()
        }
    )


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    """
    处理请求验证异常
    将Pydantic验证错误转换为友好的错误响应
    """
    winston_logger.error(
        f"请求验证失败: {exc.errors()}",
        path=request.url.path,
        method=request.method,
        errors=exc.errors()
    )
    
    return JSONResponse(
        status_code=422,
        content={
            "success": False,
            "error": "VALIDATION_ERROR",
            "message": "请求参数验证失败",
            "details": exc.errors(),
            "timestamp": time.time()
        }
    )


@app.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception):
    """
    处理通用异常
    捕获所有未处理的异常并记录日志
    """
    error_id = str(uuid.uuid4())
    winston_logger.error(
        f"未处理的异常: {str(exc)}",
        error_id=error_id,
        path=request.url.path,
        method=request.method,
        exception_type=type(exc).__name__
    )
    
    return JSONResponse(
        status_code=500,
        content={
            "success": False,
            "error": "INTERNAL_ERROR",
            "message": "服务器内部错误",
            "error_id": error_id,
            "timestamp": time.time()
        }
    )


# 注册路由
app.include_router(upload.router, prefix="/api", tags=["文件上传"])
app.include_router(document.router, prefix="/api", tags=["文档管理"])
app.include_router(chat.router, prefix="/api", tags=["问答"])
app.include_router(health.router, prefix="/api", tags=["健康检查"])


# 根路径
@app.get("/")
async def root():
    """
    根路径处理器
    返回应用基本信息
    """
    return {
        "app": settings.app_name,
        "version": settings.app_version,
        "status": "running",
        "docs": "/docs" if settings.debug else "disabled"
    }


if __name__ == "__main__":
    import uvicorn
    
    uvicorn.run(
        "main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.debug,
        log_level=settings.log_level.lower()
    )
