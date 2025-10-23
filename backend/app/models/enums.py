"""
枚举类型定义
定义系统中使用的各种枚举值
提供类型安全和代码可读性
"""

from enum import Enum


class DocumentStatus(str, Enum):
    """文档处理状态枚举"""
    UPLOADED = "uploaded"      # 已上传
    PARSING = "parsing"        # 解析中
    CHUNKING = "chunking"      # 分块中
    INDEXING = "indexing"      # 索引中
    READY = "ready"           # 就绪
    FAILED = "failed"         # 失败


class ProcessingStage(str, Enum):
    """处理阶段枚举"""
    UPLOAD = "upload"         # 上传阶段
    PARSE = "parse"           # 解析阶段
    CHUNK = "chunk"           # 分块阶段
    EMBED = "embed"           # 向量化阶段
    INDEX = "index"           # 索引阶段
    COMPLETE = "complete"     # 完成阶段


class LLMProvider(str, Enum):
    """LLM提供商枚举"""
    ALIBABA = "alibaba"       # 阿里云
    OPENAI = "openai"         # OpenAI
    LOCAL = "local"           # 本地模型


class EmbeddingModel(str, Enum):
    """向量化模型枚举"""
    BGE_LARGE_ZH = "bge-large-zh-v1.5"        # 中文大模型
    BGE_BASE_ZH = "bge-base-zh-v1.5"          # 中文基础模型
    TEXT_EMBEDDING_3_LARGE = "text-embedding-3-large"  # OpenAI大模型
    TEXT_EMBEDDING_3_SMALL = "text-embedding-3-small"   # OpenAI小模型


class RerankModel(str, Enum):
    """重排序模型枚举"""
    BGE_RERANKER_BASE = "bge-reranker-base"   # 基础重排序模型
    BGE_RERANKER_LARGE = "bge-reranker-large" # 大重排序模型


class FileType(str, Enum):
    """文件类型枚举"""
    PDF = "pdf"               # PDF文件
    DOCX = "docx"             # Word文档
    TXT = "txt"               # 文本文件


class LogLevel(str, Enum):
    """日志级别枚举"""
    DEBUG = "DEBUG"           # 调试级别
    INFO = "INFO"             # 信息级别
    WARNING = "WARNING"        # 警告级别
    ERROR = "ERROR"            # 错误级别
    CRITICAL = "CRITICAL"      # 严重级别


class ErrorCode(str, Enum):
    """错误代码枚举"""
    # 文档相关错误
    DOC_NOT_FOUND = "DOC_001"          # 文档不存在
    DOC_UPLOAD_FAILED = "DOC_002"     # 文档上传失败
    DOC_PARSE_FAILED = "DOC_003"      # 文档解析失败
    DOC_DELETE_FAILED = "DOC_004"     # 文档删除失败
    
    # 文件相关错误
    FILE_TOO_LARGE = "FILE_001"        # 文件过大
    FILE_TYPE_NOT_SUPPORTED = "FILE_002"  # 文件类型不支持
    FILE_NOT_FOUND = "FILE_003"        # 文件不存在
    FILE_CORRUPTED = "FILE_004"        # 文件损坏
    
    # 向量化相关错误
    EMBEDDING_FAILED = "EMB_001"       # 向量化失败
    EMBEDDING_MODEL_NOT_FOUND = "EMB_002"  # 向量化模型不存在
    EMBEDDING_DIMENSION_MISMATCH = "EMB_003"  # 向量维度不匹配
    
    # 检索相关错误
    RETRIEVAL_FAILED = "RET_001"       # 检索失败
    NO_SIMILAR_CHUNKS = "RET_002"      # 未找到相似文本块
    RETRIEVAL_TIMEOUT = "RET_003"      # 检索超时
    
    # LLM相关错误
    LLM_API_ERROR = "LLM_001"          # LLM API错误
    LLM_RATE_LIMIT = "LLM_002"         # LLM速率限制
    LLM_MODEL_NOT_FOUND = "LLM_003"    # LLM模型不存在
    LLM_RESPONSE_INVALID = "LLM_004"   # LLM响应无效
    
    # 系统相关错误
    DATABASE_ERROR = "SYS_001"         # 数据库错误
    CONFIG_ERROR = "SYS_002"           # 配置错误
    INTERNAL_ERROR = "SYS_003"        # 内部错误
    SERVICE_UNAVAILABLE = "SYS_004"    # 服务不可用


class APIResponseStatus(str, Enum):
    """API响应状态枚举"""
    SUCCESS = "success"        # 成功
    ERROR = "error"            # 错误
    WARNING = "warning"        # 警告
    INFO = "info"              # 信息


class CacheKey(str, Enum):
    """缓存键枚举"""
    DOCUMENT_STATUS = "doc_status:{doc_id}"      # 文档状态缓存
    EMBEDDING_CACHE = "embedding:{text_hash}"    # 向量缓存
    RETRIEVAL_CACHE = "retrieval:{query_hash}"   # 检索缓存
    LLM_CACHE = "llm:{prompt_hash}"              # LLM缓存
    SYSTEM_STATS = "system_stats"                # 系统统计缓存
