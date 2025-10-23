"""
Pydantic模型定义
用于API请求和响应的数据验证和序列化
提供类型安全和自动文档生成功能
"""

from pydantic import BaseModel, Field, validator
from typing import List, Optional, Dict, Any
from datetime import datetime
from enum import Enum


class DocumentStatus(str, Enum):
    """文档状态枚举"""
    UPLOADED = "uploaded"
    PARSING = "parsing"
    CHUNKING = "chunking"
    INDEXING = "indexing"
    READY = "ready"
    FAILED = "failed"


# 基础响应模型
class BaseResponse(BaseModel):
    """基础响应模型"""
    success: bool = Field(default=True, description="请求是否成功")
    message: str = Field(default="操作成功", description="响应消息")
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="响应时间")


# 文档相关模型
class DocumentUploadResponse(BaseResponse):
    """文档上传响应模型"""
    doc_id: str = Field(description="文档ID")
    status: DocumentStatus = Field(description="文档状态")


class DocumentStatusResponse(BaseResponse):
    """文档状态响应模型"""
    doc_id: str = Field(description="文档ID")
    status: DocumentStatus = Field(description="文档状态")
    progress: int = Field(ge=0, le=100, description="处理进度百分比")
    message: Optional[str] = Field(default=None, description="状态描述")


class DocumentInfo(BaseModel):
    """文档信息模型"""
    doc_id: str = Field(description="文档ID")
    name: str = Field(description="文件名")
    size: int = Field(description="文件大小(字节)")
    pages: Optional[int] = Field(default=None, description="页数")
    status: DocumentStatus = Field(description="文档状态")
    upload_time: datetime = Field(description="上传时间")
    index_time: Optional[datetime] = Field(default=None, description="索引完成时间")


class DocumentListResponse(BaseResponse):
    """文档列表响应模型"""
    documents: List[DocumentInfo] = Field(description="文档列表")
    total: int = Field(description="文档总数")


class DocumentDeleteResponse(BaseResponse):
    """文档删除响应模型"""
    doc_id: str = Field(description="文档ID")
    status: str = Field(default="deleted", description="删除状态")


# 问答相关模型
class ChatRequest(BaseModel):
    """聊天请求模型"""
    doc_id: str = Field(description="文档ID")
    question: str = Field(min_length=1, max_length=1000, description="用户问题")
    top_k: int = Field(default=8, ge=1, le=20, description="检索数量")
    use_rerank: bool = Field(default=True, description="是否使用重排序")
    
    @validator('question')
    def validate_question(cls, v):
        """验证问题内容"""
        if not v.strip():
            raise ValueError("问题不能为空")
        return v.strip()


class CitationInfo(BaseModel):
    """引用信息模型"""
    chunk_id: str = Field(description="文本块ID")
    page: int = Field(description="页码")
    text_snippet: str = Field(description="文本片段")
    score: float = Field(ge=0, le=1, description="相似度分数")
    rank: int = Field(description="排序位置")


class ChatResponse(BaseResponse):
    """聊天响应模型"""
    answer: str = Field(description="生成的答案")
    citations: List[CitationInfo] = Field(description="引用信息列表")
    used_model: str = Field(description="使用的LLM模型")
    answer_time: datetime = Field(default_factory=datetime.utcnow, description="回答时间")


# 健康检查模型
class HealthResponse(BaseResponse):
    """健康检查响应模型"""
    status: str = Field(default="healthy", description="服务状态")
    version: str = Field(description="应用版本")
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="检查时间")


# 错误响应模型
class ErrorResponse(BaseModel):
    """错误响应模型"""
    success: bool = Field(default=False, description="请求是否成功")
    error: str = Field(description="错误类型")
    message: str = Field(description="错误消息")
    details: Optional[Dict[str, Any]] = Field(default=None, description="错误详情")
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="错误时间")


# 文件上传模型
class FileUploadResponse(BaseResponse):
    """文件上传响应模型"""
    filename: str = Field(description="文件名")
    size: int = Field(description="文件大小")
    content_type: str = Field(description="文件类型")


# 配置相关模型
class SystemConfig(BaseModel):
    """系统配置模型"""
    chunk_size: int = Field(description="文本块大小")
    chunk_overlap: int = Field(description="文本块重叠")
    default_top_k: int = Field(description="默认检索数量")
    similarity_threshold: float = Field(description="相似度阈值")
    use_rerank: bool = Field(description="是否使用重排序")
    embedding_model: str = Field(description="向量化模型")
    llm_model: str = Field(description="LLM模型")


class ConfigResponse(BaseResponse):
    """配置响应模型"""
    config: SystemConfig = Field(description="系统配置")


# 统计信息模型
class SystemStats(BaseModel):
    """系统统计信息模型"""
    total_documents: int = Field(description="文档总数")
    total_chunks: int = Field(description="文本块总数")
    total_answers: int = Field(description="答案总数")
    total_citations: int = Field(description="引用总数")
    storage_size: int = Field(description="存储大小(字节)")


class StatsResponse(BaseResponse):
    """统计信息响应模型"""
    stats: SystemStats = Field(description="系统统计信息")
