"""
应用配置管理模块
负责加载和管理所有环境变量和配置参数
使用Pydantic Settings进行类型验证和默认值管理
"""

import os
from pathlib import Path
from typing import List, Optional
from pydantic import Field, validator
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """
    应用配置类
    使用Pydantic Settings自动从环境变量加载配置
    支持类型验证和默认值设置
    """
    
    # 应用基础配置
    app_name: str = Field(default="Chat with Your Docs", description="应用名称")
    app_version: str = Field(default="1.0.0", description="应用版本")
    debug: bool = Field(default=False, description="调试模式")
    host: str = Field(default="0.0.0.0", description="服务器主机")
    port: int = Field(default=8000, description="服务器端口")
    
    # 数据库配置
    database_url: str = Field(
        default="sqlite:///./data/database/rag_system.db",
        description="数据库连接URL"
    )
    database_echo: bool = Field(default=False, description="数据库SQL日志")
    
    # 文件存储配置
    upload_dir: str = Field(default="./data/uploads", description="上传文件目录")
    vector_dir: str = Field(default="./data/vectors", description="向量文件目录")
    max_file_size: int = Field(default=20971520, description="最大文件大小(字节)")
    allowed_extensions: str = Field(default="pdf,docx", description="允许的文件扩展名")
    
    # 向量化模型配置
    embedding_model: str = Field(default="bge-large-zh-v1.5", description="向量化模型名称")
    embedding_dimension: int = Field(default=1024, description="向量维度")
    embedding_batch_size: int = Field(default=32, description="批量向量化大小")
    
    # FAISS配置
    faiss_index_type: str = Field(default="IndexFlatIP", description="FAISS索引类型")
    faiss_nprobe: int = Field(default=10, description="FAISS搜索参数")
    
    # LLM配置
    llm_provider: str = Field(default="alibaba", description="LLM提供商")
    alibaba_api_key: Optional[str] = Field(default=None, description="阿里云API密钥")
    alibaba_base_url: str = Field(
        default="https://dashscope.aliyuncs.com/compatible-mode/v1",
        description="阿里云API基础URL"
    )
    alibaba_model: str = Field(default="qwen-turbo", description="阿里云模型名称")
    openai_api_key: Optional[str] = Field(default=None, description="OpenAI API密钥")
    openai_base_url: str = Field(default="https://api.openai.com/v1", description="OpenAI API基础URL")
    openai_model: str = Field(default="gpt-3.5-turbo", description="OpenAI模型名称")
    
    # 检索配置
    default_top_k: int = Field(default=8, description="默认检索数量")
    max_top_k: int = Field(default=20, description="最大检索数量")
    similarity_threshold: float = Field(default=0.7, description="相似度阈值")
    use_rerank: bool = Field(default=True, description="是否使用重排序")
    rerank_model: str = Field(default="bge-reranker-base", description="重排序模型")
    
    # 文本处理配置
    chunk_size: int = Field(default=600, description="文本块大小")
    chunk_overlap: int = Field(default=100, description="文本块重叠")
    min_chunk_size: int = Field(default=100, description="最小文本块大小")
    max_chunk_size: int = Field(default=1000, description="最大文本块大小")
    
    # 日志配置
    log_level: str = Field(default="INFO", description="日志级别")
    log_file: str = Field(default="./logs/app.log", description="日志文件路径")
    log_rotation: str = Field(default="1 day", description="日志轮转周期")
    log_retention: str = Field(default="30 days", description="日志保留时间")
    
    # Redis配置
    redis_url: str = Field(default="redis://localhost:6379/0", description="Redis连接URL")
    redis_password: Optional[str] = Field(default=None, description="Redis密码")
    redis_db: int = Field(default=0, description="Redis数据库")
    
    # Celery配置
    celery_broker_url: str = Field(default="redis://localhost:6379/1", description="Celery代理URL")
    celery_result_backend: str = Field(default="redis://localhost:6379/2", description="Celery结果后端")
    
    # 安全配置
    secret_key: str = Field(default="your-secret-key-change-in-production", description="JWT密钥")
    access_token_expire_minutes: int = Field(default=30, description="访问令牌过期时间(分钟)")
    algorithm: str = Field(default="HS256", description="JWT算法")
    
    # CORS配置
    cors_origins: str = Field(
        default="http://localhost:3000,http://127.0.0.1:3000",
        description="CORS允许的源"
    )
    cors_methods: str = Field(default="GET,POST,PUT,DELETE", description="CORS允许的方法")
    cors_headers: str = Field(default="*", description="CORS允许的头部")
    
    # 速率限制
    rate_limit_per_minute: int = Field(default=60, description="每分钟请求限制")
    rate_limit_burst: int = Field(default=10, description="突发请求限制")
    
    @validator('allowed_extensions')
    def validate_extensions(cls, v):
        """验证文件扩展名格式"""
        if not v:
            raise ValueError("允许的文件扩展名不能为空")
        return [ext.strip().lower() for ext in v.split(',')]
    
    @validator('cors_origins')
    def validate_cors_origins(cls, v):
        """验证CORS源格式"""
        if not v:
            raise ValueError("CORS源不能为空")
        return [origin.strip() for origin in v.split(',')]
    
    @validator('cors_methods')
    def validate_cors_methods(cls, v):
        """验证CORS方法格式"""
        if not v:
            raise ValueError("CORS方法不能为空")
        return [method.strip().upper() for method in v.split(',')]
    
    @validator('similarity_threshold')
    def validate_similarity_threshold(cls, v):
        """验证相似度阈值范围"""
        if not 0 <= v <= 1:
            raise ValueError("相似度阈值必须在0-1之间")
        return v
    
    @validator('chunk_size')
    def validate_chunk_size(cls, v):
        """验证文本块大小"""
        if v < 50:
            raise ValueError("文本块大小不能小于50")
        return v
    
    @property
    def upload_path(self) -> Path:
        """获取上传路径的Path对象"""
        return Path(self.upload_dir)
    
    @property
    def vector_path(self) -> Path:
        """获取向量路径的Path对象"""
        return Path(self.vector_dir)
    
    @property
    def database_path(self) -> Path:
        """获取数据库路径的Path对象"""
        return Path(self.database_url.replace("sqlite:///", ""))
    
    def ensure_directories(self) -> None:
        """确保所有必要的目录存在"""
        self.upload_path.mkdir(parents=True, exist_ok=True)
        self.vector_path.mkdir(parents=True, exist_ok=True)
        self.database_path.parent.mkdir(parents=True, exist_ok=True)
        Path(self.log_file).parent.mkdir(parents=True, exist_ok=True)
    
    class Config:
        """Pydantic配置"""
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False


# 全局配置实例
settings = Settings()


def get_settings() -> Settings:
    """
    获取配置实例的依赖注入函数
    用于FastAPI的依赖注入系统
    """
    return settings
