"""
文档管理API路由
处理文档状态查询、列表获取和删除等操作
"""

from fastapi import APIRouter, Depends, HTTPException, Query
from typing import List, Optional
from sqlalchemy.orm import Session

from app.config.database import get_db
from app.core.logging import winston_logger
from app.models.schemas import (
    DocumentStatusResponse, 
    DocumentListResponse, 
    DocumentDeleteResponse,
    DocumentInfo
)
from app.services.document_service import DocumentService
from app.models.enums import ErrorCode, DocumentStatus

router = APIRouter()


@router.get("/documents/{doc_id}/status", response_model=DocumentStatusResponse)
async def get_document_status(
    doc_id: str,
    db: Session = Depends(get_db),
    document_service: DocumentService = Depends()
):
    """
    获取文档处理状态
    
    Args:
        doc_id: 文档ID
        db: 数据库会话
        document_service: 文档服务依赖
        
    Returns:
        DocumentStatusResponse: 文档状态信息
        
    Raises:
        HTTPException: 文档不存在
    """
    try:
        # 记录状态查询
        winston_logger.info(f"查询文档状态: {doc_id}")
        
        # 获取文档状态
        status_info = await document_service.get_document_status(doc_id, db)
        
        if not status_info:
            raise HTTPException(
                status_code=404,
                detail=f"文档不存在: {doc_id}"
            )
        
        # 记录状态查询成功
        winston_logger.info(
            f"文档状态查询成功: {doc_id}",
            status=status_info.status,
            progress=status_info.progress
        )
        
        return status_info
        
    except HTTPException:
        raise
    except Exception as exc:
        winston_logger.error(
            f"文档状态查询失败: {str(exc)}",
            doc_id=doc_id,
            exception_type=type(exc).__name__
        )
        
        raise HTTPException(
            status_code=500,
            detail="文档状态查询失败"
        )


@router.get("/documents", response_model=DocumentListResponse)
async def get_document_list(
    skip: int = Query(0, ge=0, description="跳过数量"),
    limit: int = Query(100, ge=1, le=1000, description="返回数量"),
    status: Optional[DocumentStatus] = Query(None, description="文档状态过滤"),
    db: Session = Depends(get_db),
    document_service: DocumentService = Depends()
):
    """
    获取文档列表
    
    Args:
        skip: 跳过数量
        limit: 返回数量
        status: 状态过滤
        db: 数据库会话
        document_service: 文档服务依赖
        
    Returns:
        DocumentListResponse: 文档列表
    """
    try:
        # 记录列表查询
        winston_logger.info(
            f"查询文档列表",
            skip=skip,
            limit=limit,
            status=status
        )
        
        # 获取文档列表
        documents, total = await document_service.get_document_list(
            db, skip=skip, limit=limit, status=status
        )
        
        # 记录列表查询成功
        winston_logger.info(
            f"文档列表查询成功",
            total=total,
            returned=len(documents)
        )
        
        return DocumentListResponse(
            documents=documents,
            total=total,
            message=f"获取到 {len(documents)} 个文档"
        )
        
    except Exception as exc:
        winston_logger.error(
            f"文档列表查询失败: {str(exc)}",
            exception_type=type(exc).__name__
        )
        
        raise HTTPException(
            status_code=500,
            detail="文档列表查询失败"
        )


@router.delete("/documents/{doc_id}", response_model=DocumentDeleteResponse)
async def delete_document(
    doc_id: str,
    db: Session = Depends(get_db),
    document_service: DocumentService = Depends()
):
    """
    删除文档及其相关数据
    
    Args:
        doc_id: 文档ID
        db: 数据库会话
        document_service: 文档服务依赖
        
    Returns:
        DocumentDeleteResponse: 删除结果
        
    Raises:
        HTTPException: 文档不存在或删除失败
    """
    try:
        # 记录删除操作
        winston_logger.info(f"开始删除文档: {doc_id}")
        
        # 删除文档
        success = await document_service.delete_document(doc_id, db)
        
        if not success:
            raise HTTPException(
                status_code=404,
                detail=f"文档不存在: {doc_id}"
            )
        
        # 记录删除成功
        winston_logger.info(f"文档删除成功: {doc_id}")
        
        return DocumentDeleteResponse(
            doc_id=doc_id,
            message="文档删除成功"
        )
        
    except HTTPException:
        raise
    except Exception as exc:
        winston_logger.error(
            f"文档删除失败: {str(exc)}",
            doc_id=doc_id,
            exception_type=type(exc).__name__
        )
        
        raise HTTPException(
            status_code=500,
            detail="文档删除失败"
        )
