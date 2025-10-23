"""
文件上传API路由
处理文档上传相关的HTTP请求
"""

from fastapi import APIRouter, UploadFile, File, Depends, HTTPException
from fastapi.responses import JSONResponse
import time
import uuid

from app.config.settings import settings
from app.core.logging import winston_logger
from app.models.schemas import DocumentUploadResponse, ErrorResponse
from app.services.document_service import DocumentService
from app.models.enums import ErrorCode

router = APIRouter()


@router.post("/upload", response_model=DocumentUploadResponse)
async def upload_document(
    file: UploadFile = File(...),
    document_service: DocumentService = Depends()
):
    """
    上传文档文件
    
    Args:
        file: 上传的文件
        document_service: 文档服务依赖
        
    Returns:
        DocumentUploadResponse: 上传结果
        
    Raises:
        HTTPException: 文件格式或大小不符合要求
    """
    try:
        # 记录上传开始
        winston_logger.info(
            f"开始上传文件: {file.filename}",
            filename=file.filename,
            content_type=file.content_type,
            size=file.size
        )
        
        # 验证文件
        if not file.filename:
            raise HTTPException(
                status_code=400,
                detail="文件名不能为空"
            )
        
        # 检查文件扩展名
        file_extension = file.filename.split('.')[-1].lower()
        if file_extension not in settings.allowed_extensions:
            raise HTTPException(
                status_code=400,
                detail=f"不支持的文件格式: {file_extension}，支持的格式: {settings.allowed_extensions}"
            )
        
        # 检查文件大小
        if file.size and file.size > settings.max_file_size:
            raise HTTPException(
                status_code=400,
                detail=f"文件大小超过限制: {file.size} > {settings.max_file_size}"
            )
        
        # 上传文件
        result = await document_service.upload_document(file)
        
        # 记录上传成功
        winston_logger.info(
            f"文件上传成功: {file.filename}",
            doc_id=result.doc_id,
            filename=file.filename,
            size=file.size
        )
        
        return DocumentUploadResponse(
            doc_id=result.doc_id,
            status=result.status,
            message="文件上传成功"
        )
        
    except HTTPException:
        # 重新抛出HTTP异常
        raise
    except Exception as exc:
        # 记录错误并返回通用错误响应
        winston_logger.error(
            f"文件上传失败: {str(exc)}",
            filename=file.filename if file else None,
            exception_type=type(exc).__name__
        )
        
        raise HTTPException(
            status_code=500,
            detail="文件上传失败，请稍后重试"
        )
