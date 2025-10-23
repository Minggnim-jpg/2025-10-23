"""
数据库模型定义
使用SQLAlchemy ORM定义所有数据表结构
包含文档、文本块、向量、答案和引用等核心实体
"""

from sqlalchemy import Column, String, Integer, Float, DateTime, Text, ForeignKey, Boolean
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from datetime import datetime
from enum import Enum
import uuid

from app.config.database import Base


class DocumentStatus(str, Enum):
    """文档处理状态枚举"""
    UPLOADED = "uploaded"
    PARSING = "parsing"
    CHUNKING = "chunking"
    INDEXING = "indexing"
    READY = "ready"
    FAILED = "failed"


class Document(Base):
    """
    文档表
    存储上传文档的基本信息和处理状态
    """
    __tablename__ = "documents"
    
    # 主键
    doc_id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    
    # 基本信息
    name = Column(String(255), nullable=False, comment="文件名")
    size = Column(Integer, nullable=False, comment="文件大小(字节)")
    pages = Column(Integer, nullable=True, comment="页数")
    
    # 状态信息
    status = Column(String(20), nullable=False, default=DocumentStatus.UPLOADED, comment="处理状态")
    upload_time = Column(DateTime, nullable=False, default=func.now(), comment="上传时间")
    index_time = Column(DateTime, nullable=True, comment="索引完成时间")
    
    # 文件路径
    file_path = Column(String(500), nullable=False, comment="文件存储路径")
    
    # 错误信息
    error_message = Column(Text, nullable=True, comment="错误信息")
    
    # 关系
    chunks = relationship("Chunk", back_populates="document", cascade="all, delete-orphan")
    answers = relationship("Answer", back_populates="document", cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<Document(doc_id='{self.doc_id}', name='{self.name}', status='{self.status}')>"


class Chunk(Base):
    """
    文本块表
    存储文档分块后的文本片段信息
    """
    __tablename__ = "chunks"
    
    # 主键
    chunk_id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    
    # 外键
    doc_id = Column(String, ForeignKey("documents.doc_id"), nullable=False, comment="文档ID")
    
    # 位置信息
    page = Column(Integer, nullable=False, comment="页码")
    start_offset = Column(Integer, nullable=False, comment="起始字符偏移")
    end_offset = Column(Integer, nullable=False, comment="结束字符偏移")
    chunk_index = Column(Integer, nullable=False, comment="块序号")
    
    # 文本内容
    text = Column(Text, nullable=False, comment="文本内容")
    text_length = Column(Integer, nullable=False, comment="文本长度")
    
    # 时间戳
    created_at = Column(DateTime, nullable=False, default=func.now(), comment="创建时间")
    
    # 关系
    document = relationship("Document", back_populates="chunks")
    embedding = relationship("Embedding", back_populates="chunk", uselist=False, cascade="all, delete-orphan")
    citations = relationship("Citation", back_populates="chunk", cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<Chunk(chunk_id='{self.chunk_id}', doc_id='{self.doc_id}', page={self.page})>"


class Embedding(Base):
    """
    向量表
    存储文本块的向量表示
    """
    __tablename__ = "embeddings"
    
    # 主键
    embedding_id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    
    # 外键
    chunk_id = Column(String, ForeignKey("chunks.chunk_id"), nullable=False, unique=True, comment="文本块ID")
    
    # 向量信息
    vector = Column(Text, nullable=False, comment="向量数据(JSON格式)")
    model_name = Column(String(100), nullable=False, comment="使用的模型名称")
    dimension = Column(Integer, nullable=False, comment="向量维度")
    
    # 时间戳
    created_at = Column(DateTime, nullable=False, default=func.now(), comment="创建时间")
    
    # 关系
    chunk = relationship("Chunk", back_populates="embedding")
    
    def __repr__(self):
        return f"<Embedding(embedding_id='{self.embedding_id}', chunk_id='{self.chunk_id}', model='{self.model_name}')>"


class Answer(Base):
    """
    答案表
    存储用户问答记录
    """
    __tablename__ = "answers"
    
    # 主键
    answer_id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    
    # 外键
    doc_id = Column(String, ForeignKey("documents.doc_id"), nullable=False, comment="文档ID")
    
    # 问答内容
    question = Column(Text, nullable=False, comment="用户问题")
    answer_text = Column(Text, nullable=False, comment="生成的答案")
    
    # 模型信息
    used_model = Column(String(100), nullable=False, comment="使用的LLM模型")
    
    # 时间戳
    answer_time = Column(DateTime, nullable=False, default=func.now(), comment="回答时间")
    
    # 关系
    document = relationship("Document", back_populates="answers")
    citations = relationship("Citation", back_populates="answer", cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<Answer(answer_id='{self.answer_id}', doc_id='{self.doc_id}', model='{self.used_model}')>"


class Citation(Base):
    """
    引用表
    存储答案中引用的文本块信息
    """
    __tablename__ = "citations"
    
    # 主键
    citation_id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    
    # 外键
    answer_id = Column(String, ForeignKey("answers.answer_id"), nullable=False, comment="答案ID")
    chunk_id = Column(String, ForeignKey("chunks.chunk_id"), nullable=False, comment="文本块ID")
    
    # 引用信息
    score = Column(Float, nullable=False, comment="相似度分数")
    rank = Column(Integer, nullable=False, comment="排序位置")
    
    # 时间戳
    created_at = Column(DateTime, nullable=False, default=func.now(), comment="创建时间")
    
    # 关系
    answer = relationship("Answer", back_populates="citations")
    chunk = relationship("Chunk", back_populates="citations")
    
    def __repr__(self):
        return f"<Citation(citation_id='{self.citation_id}', answer_id='{self.answer_id}', score={self.score})>"
