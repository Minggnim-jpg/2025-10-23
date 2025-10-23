"""
文档处理器模块
异步处理文档解析、分块和索引任务
使用Celery进行任务队列管理
"""

import asyncio
import numpy as np
from typing import List, Dict, Any
from pathlib import Path
from sqlalchemy.orm import Session

from app.config.settings import settings
from app.core.logging import winston_logger
from app.models.enums import FileType, DocumentStatus
from app.services.file_service import FileService
from app.services.text_processor import TextProcessor
from app.services.embedding_service import EmbeddingService
from app.services.faiss_service import FAISSService
from app.config.database import SessionLocal
from app.models.database import Document, Chunk, Embedding


class DocumentProcessor:
    """
    文档处理器类
    负责文档的完整处理流程
    """
    
    def __init__(self):
        """初始化文档处理器"""
        self.file_service = FileService()
        self.text_processor = TextProcessor()
        self.embedding_service = EmbeddingService()
        self.faiss_service = FAISSService()
    
    async def parse_document(self, doc_id: str) -> Dict[str, Any]:
        """
        解析文档内容
        
        Args:
            doc_id: 文档ID
            
        Returns:
            Dict[str, Any]: 解析结果
        """
        try:
            winston_logger.log_workflow(
                workflow="document_processing",
                step="parse_start",
                status="started",
                doc_id=doc_id
            )
            
            # 确定文件类型和路径
            file_type = self._detect_file_type(doc_id)
            file_path = self.file_service.get_file_path(doc_id, file_type)
            
            if not file_path.exists():
                raise FileNotFoundError(f"文档文件不存在: {file_path}")
            
            # 根据文件类型选择解析方法
            if file_type == FileType.PDF:
                parsed_content = await self.text_processor.parse_pdf(file_path)
            elif file_type == FileType.DOCX:
                parsed_content = await self.text_processor.parse_docx(file_path)
            else:
                raise ValueError(f"不支持的文件类型: {file_type}")
            
            # 更新数据库中的文档信息
            await self._update_document_info(doc_id, parsed_content)
            
            winston_logger.log_workflow(
                workflow="document_processing",
                step="parse_complete",
                status="success",
                doc_id=doc_id,
                total_pages=parsed_content["total_pages"],
                total_text_length=parsed_content["total_text_length"]
            )
            
            return parsed_content
            
        except Exception as exc:
            winston_logger.log_workflow(
                workflow="document_processing",
                step="parse_failed",
                status="failed",
                doc_id=doc_id,
                error=str(exc)
            )
            raise exc
    
    async def chunk_text(self, parsed_content: Dict[str, Any], doc_id: str) -> List[Dict[str, Any]]:
        """
        文本分块处理
        
        Args:
            parsed_content: 解析的文档内容
            doc_id: 文档ID
            
        Returns:
            List[Dict[str, Any]]: 分块结果
        """
        try:
            winston_logger.log_workflow(
                workflow="document_processing",
                step="chunk_start",
                status="started",
                doc_id=doc_id
            )
            
            # 执行文本分块
            chunks = await self.text_processor.chunk_text(parsed_content, doc_id)
            
            # 保存分块到数据库
            await self._save_chunks_to_db(chunks)
            
            winston_logger.log_workflow(
                workflow="document_processing",
                step="chunk_complete",
                status="success",
                doc_id=doc_id,
                chunks_count=len(chunks)
            )
            
            return chunks
            
        except Exception as exc:
            winston_logger.log_workflow(
                workflow="document_processing",
                step="chunk_failed",
                status="failed",
                doc_id=doc_id,
                error=str(exc)
            )
            raise exc
    
    async def index_chunks(self, chunks: List[Dict[str, Any]], doc_id: str) -> None:
        """
        索引文本块
        
        Args:
            chunks: 文本块列表
            doc_id: 文档ID
            
        Returns:
            None
        """
        try:
            winston_logger.log_workflow(
                workflow="document_processing",
                step="index_start",
                status="started",
                doc_id=doc_id
            )
            
            # 提取文本内容
            texts = [chunk["text"] for chunk in chunks]
            
            # 批量生成向量
            vectors = await self.embedding_service.generate_batch_embeddings(texts)
            
            # 创建FAISS索引
            index_path = Path(settings.vector_dir) / f"{doc_id}.faiss"
            await self.faiss_service.create_index(vectors, chunks, str(index_path))
            
            # 保存向量到数据库
            await self._save_embeddings_to_db(chunks, vectors)
            
            winston_logger.log_workflow(
                workflow="document_processing",
                step="index_complete",
                status="success",
                doc_id=doc_id,
                vectors_count=len(vectors)
            )
            
        except Exception as exc:
            winston_logger.log_workflow(
                workflow="document_processing",
                step="index_failed",
                status="failed",
                doc_id=doc_id,
                error=str(exc)
            )
            raise exc
    
    def _detect_file_type(self, doc_id: str) -> FileType:
        """
        检测文件类型
        
        Args:
            doc_id: 文档ID
            
        Returns:
            FileType: 文件类型
        """
        # 尝试PDF
        if self.file_service.file_exists(doc_id, FileType.PDF):
            return FileType.PDF
        
        # 尝试DOCX
        if self.file_service.file_exists(doc_id, FileType.DOCX):
            return FileType.DOCX
        
        raise ValueError(f"无法检测文档类型: {doc_id}")
    
    async def _update_document_info(self, doc_id: str, parsed_content: Dict[str, Any]) -> None:
        """
        更新文档信息到数据库
        
        Args:
            doc_id: 文档ID
            parsed_content: 解析内容
        """
        try:
            db = SessionLocal()
            
            # 更新文档信息
            document = db.query(Document).filter(Document.doc_id == doc_id).first()
            if document:
                document.pages = parsed_content["total_pages"]
                document.status = DocumentStatus.PARSING
                db.commit()
            
            db.close()
            
        except Exception as exc:
            winston_logger.error(
                f"更新文档信息失败: {str(exc)}",
                doc_id=doc_id,
                exception_type=type(exc).__name__
            )
            raise exc
    
    async def _save_chunks_to_db(self, chunks: List[Dict[str, Any]]) -> None:
        """
        保存分块到数据库
        
        Args:
            chunks: 分块列表
        """
        try:
            db = SessionLocal()
            
            # 批量插入分块
            for chunk_data in chunks:
                chunk = Chunk(
                    chunk_id=chunk_data["chunk_id"],
                    doc_id=chunk_data["doc_id"],
                    page=chunk_data["page"],
                    start_offset=chunk_data["start_offset"],
                    end_offset=chunk_data["end_offset"],
                    chunk_index=chunk_data["chunk_index"],
                    text=chunk_data["text"],
                    text_length=chunk_data["text_length"]
                )
                db.add(chunk)
            
            db.commit()
            db.close()
            
            winston_logger.info(
                f"分块保存到数据库完成",
                chunks_count=len(chunks)
            )
            
        except Exception as exc:
            winston_logger.error(
                f"保存分块到数据库失败: {str(exc)}",
                chunks_count=len(chunks),
                exception_type=type(exc).__name__
            )
            raise exc
    
    async def _save_embeddings_to_db(self, chunks: List[Dict[str, Any]], vectors: List[np.ndarray]) -> None:
        """
        保存向量到数据库
        
        Args:
            chunks: 分块列表
            vectors: 向量列表
        """
        try:
            db = SessionLocal()
            
            # 批量插入向量
            for chunk_data, vector in zip(chunks, vectors):
                embedding = Embedding(
                    chunk_id=chunk_data["chunk_id"],
                    vector=self.embedding_service.vector_to_json(vector),
                    model_name=settings.embedding_model,
                    dimension=len(vector)
                )
                db.add(embedding)
            
            db.commit()
            db.close()
            
            winston_logger.info(
                f"向量保存到数据库完成",
                vectors_count=len(vectors)
            )
            
        except Exception as exc:
            winston_logger.error(
                f"保存向量到数据库失败: {str(exc)}",
                vectors_count=len(vectors),
                exception_type=type(exc).__name__
            )
            raise exc
