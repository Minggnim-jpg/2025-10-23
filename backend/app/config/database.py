"""
数据库连接和会话管理模块
使用SQLAlchemy进行数据库操作，支持异步操作
"""

from sqlalchemy import create_engine, MetaData
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from typing import Generator

from app.config.settings import settings

# 创建数据库引擎
# 使用StaticPool确保SQLite在多线程环境下的稳定性
engine = create_engine(
    settings.database_url,
    echo=settings.database_echo,
    poolclass=StaticPool,
    connect_args={"check_same_thread": False} if "sqlite" in settings.database_url else {}
)

# 创建会话工厂
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# 创建基础模型类
Base = declarative_base()

# 创建元数据对象
metadata = MetaData()


def get_db() -> Generator:
    """
    数据库会话依赖注入函数
    用于FastAPI的依赖注入系统
    确保每个请求都有独立的数据库会话
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def create_tables() -> None:
    """
    创建所有数据库表
    在应用启动时调用
    """
    Base.metadata.create_all(bind=engine)


def drop_tables() -> None:
    """
    删除所有数据库表
    仅在开发和测试时使用
    """
    Base.metadata.drop_all(bind=engine)
