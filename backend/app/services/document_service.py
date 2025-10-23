"""
文档服务模块
处理文档上传、解析、分块和索引等核心业务逻辑
使用异步处理提高性能
"""

import os
import uuid
import shutil
from pathlib import Path
from typing import List, Optional, Tuple
from sqlalchemy.orm import Session
from fastapi import UploadFile
import asyncio

from app.config.settings import settings
from app.core.logging import winston_logger
from app.models.database import Document, Chunk, Embedding
from app.models.schemas import DocumentStatusResponse, DocumentInfo
from app.models.enums import DocumentStatus, ErrorCode
from app.services.file_service import FileService
from app.services.text_processor import TextProcessor
from app.services.embedding_service import EmbeddingService
from app.workers.document_processor import DocumentProcessor


class DocumentService:
    """
    文档服务类
    负责文档的完整生命周期管理
    """
    
    def __init__(self):
        """初始化文档服务"""
        self.file_service = FileService()
        self.text_processor = TextProcessor()
        self.embedding_service = EmbeddingService()
        self.document_processor = DocumentProcessor()
    
    async def upload_document(self, file: UploadFile) -> DocumentStatusResponse:
        """
        上传文档文件
        
        Args:
            file: 上传的文件对象
            
        Returns:
            DocumentStatusResponse: 上传结果
        """
        # 生成文档ID
        doc_id = str(uuid.uuid4())
        
        # 记录上传开始
        winston_logger.log_workflow(
            workflow="document_upload",
            step="upload_start",
            status="started",
            doc_id=doc_id,
            filename=file.filename,
            size=file.size
        )
        
        try:
            # 保存文件
            file_path = await self.file_service.save_uploaded_file(file, doc_id)
            
            # 创建数据库记录
            document = Document(
                doc_id=doc_id,
                name=file.filename,
                size=file.size or 0,
                status=DocumentStatus.UPLOADED,
                file_path=str(file_path)
            )
            
            # 记录上传成功
            winston_logger.log_workflow(
                workflow="document_upload",
                step="upload_complete",
                status="success",
                doc_id=doc_id,
                file_path=str(file_path)
            )
            
            # 启动异步处理任务
            asyncio.create_task(self._process_document_async(doc_id))
            
            return DocumentStatusResponse(
                doc_id=doc_id,
                status=DocumentStatus.UPLOADED,
                progress=0,
                message="文件上传成功，开始处理"
            )
            
        except Exception as exc:
            # 记录上传失败
            winston_logger.log_workflow(
                workflow="document_upload",
                step="upload_failed",
                status="failed",
                doc_id=doc_id,
                error=str(exc)
            )
            raise exc
    
    async def _process_document_async(self, doc_id: str) -> None:
        """
        异步处理文档
        在后台执行文档解析、分块和索引
        
        Args:
            doc_id: 文档ID
        """
        try:
            # 更新状态为解析中
            await self._update_document_status(doc_id, DocumentStatus.PARSING, 10)
            
            # 解析文档
            parsed_content = await self.document_processor.parse_document(doc_id)
            
            # 更新状态为分块中
            await self._update_document_status(doc_id, DocumentStatus.CHUNKING, 30)
            
            # 文本分块
            chunks = await self.document_processor.chunk_text(parsed_content, doc_id)
            
            # 更新状态为索引中
            await self._update_document_status(doc_id, DocumentStatus.INDEXING, 60)
            
            # 生成向量并索引
            await self.document_processor.index_chunks(chunks, doc_id)
            
            # 更新状态为完成
            await self._update_document_status(doc_id, DocumentStatus.READY, 100)
            
            winston_logger.log_workflow(
                workflow="document_processing",
                step="complete",
                status="success",
                doc_id=doc_id,
                chunks_count=len(chunks)
            )
            
        except Exception as exc:
            # 更新状态为失败
            await self._update_document_status(doc_id, DocumentStatus.FAILED, 0, str(exc))
            
            winston_logger.log_workflow(
                workflow="document_processing",
                step="failed",
                status="failed",
                doc_id=doc_id,
                error=str(exc)
            )
    
    async def _update_document_status(
        self, 
        doc_id: str, 
        status: DocumentStatus, 
        progress: int,
        error_message: Optional[str] = None
    ) -> None:
        """
        更新文档状态
        
        Args:
            doc_id: 文档ID
            status: 新状态
            progress: 进度百分比
            error_message: 错误信息
        """
        # 这里应该更新数据库中的文档状态
        # 为了简化，我们只记录日志
        winston_logger.log_document_processing(
            doc_id=doc_id,
            stage=status.value,
            progress=progress,
            error_message=error_message
        )
    
    async def get_document_status(self, doc_id: str, db: Session) -> Optional[DocumentStatusResponse]:
        """
        获取文档状态
        
        Args:
            doc_id: 文档ID
            db: 数据库会话
            
        Returns:
            DocumentStatusResponse: 文档状态信息
        """
        # 查询文档
        document = db.query(Document).filter(Document.doc_id == doc_id).first()
        
        if not document:
            return None
        
        # 计算进度
        progress = self._calculate_progress(document.status)
        
        return DocumentStatusResponse(
            doc_id=document.doc_id,
            status=document.status,
            progress=progress,
            message=self._get_status_message(document.status)
        )
    
    async def get_document_list(
        self, 
        db: Session, 
        skip: int = 0, 
        limit: int = 100,
        status: Optional[DocumentStatus] = None
    ) -> Tuple[List[DocumentInfo], int]:
        """
        获取文档列表
        
        Args:
            db: 数据库会话
            skip: 跳过数量
            limit: 返回数量
            status: 状态过滤
            
        Returns:
            Tuple[List[DocumentInfo], int]: 文档列表和总数
        """
        query = db.query(Document)
        
        if status:
            query = query.filter(Document.status == status)
        
        # 获取总数
        total = query.count()
        
        # 获取文档列表
        documents = query.offset(skip).limit(limit).all()
        
        # 转换为响应格式
        document_infos = [
            DocumentInfo(
                doc_id=doc.doc_id,
                name=doc.name,
                size=doc.size,
                pages=doc.pages,
                status=doc.status,
                upload_time=doc.upload_time,
                index_time=doc.index_time
            )
            for doc in documents
        ]
        
        return document_infos, total
    
    async def delete_document(self, doc_id: str, db: Session) -> bool:
        """
        删除文档及其相关数据
        
        Args:
            doc_id: 文档ID
            db: 数据库会话
            
        Returns:
            bool: 是否删除成功
        """
        try:
            # 查询文档
            document = db.query(Document).filter(Document.doc_id == doc_id).first()
            
            if not document:
                return False
            
            # 记录删除开始
            winston_logger.log_workflow(
                workflow="document_deletion",
                step="delete_start",
                status="started",
                doc_id=doc_id
            )
            
            # 删除文件
            if os.path.exists(document.file_path):
                os.remove(document.file_path)
            
            # 删除向量文件
            vector_file = Path(settings.vector_dir) / f"{doc_id}.faiss"
            if vector_file.exists():
                vector_file.unlink()
            
            # 删除数据库记录（级联删除相关数据）
            db.delete(document)
            db.commit()
            
            # 记录删除成功
            winston_logger.log_workflow(
                workflow="document_deletion",
                step="delete_complete",
                status="success",
                doc_id=doc_id
            )
            
            return True
            
        except Exception as exc:
            db.rollback()
            winston_logger.log_workflow(
                workflow="document_deletion",
                step="delete_failed",
                status="failed",
                doc_id=doc_id,
                error=str(exc)
            )
            raise exc
    
    def _calculate_progress(self, status: DocumentStatus) -> int:
        """
        根据状态计算进度百分比
        
        Args:
            status: 文档状态
            
        Returns:
            int: 进度百分比
        """
        progress_map = {
            DocumentStatus.UPLOADED: 0,
            DocumentStatus.PARSING: 20,
            DocumentStatus.CHUNKING: 40,
            DocumentStatus.INDEXING: 70,
            DocumentStatus.READY: 100,
            DocumentStatus.FAILED: 0
        }
        return progress_map.get(status, 0)
    
    def _get_status_message(self, status: DocumentStatus) -> str:
        """
        获取状态描述信息
        
        Args:
            status: 文档状态
            
        Returns:
            str: 状态描述
        """
        message_map = {
            DocumentStatus.UPLOADED: "文件已上传，等待处理",
            DocumentStatus.PARSING: "正在解析文档内容",
            DocumentStatus.CHUNKING: "正在分块处理文本",
            DocumentStatus.INDEXING: "正在生成向量索引",
            DocumentStatus.READY: "文档处理完成，可以开始问答",
            DocumentStatus.FAILED: "文档处理失败"
        }
        return message_map.get(status, "未知状态")
