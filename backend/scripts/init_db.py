"""
数据库初始化脚本
创建所有必要的数据库表和初始数据
"""

import sys
from pathlib import Path

# 添加项目根目录到Python路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from app.config.database import create_tables, engine
from app.config.settings import settings
from app.core.logging import winston_logger


def init_database():
    """
    初始化数据库
    创建所有表结构
    """
    try:
        winston_logger.info("开始初始化数据库")
        
        # 确保数据库目录存在
        settings.ensure_directories()
        
        # 创建所有表
        create_tables()
        
        winston_logger.info("数据库初始化完成")
        print("✅ 数据库初始化成功！")
        
    except Exception as exc:
        winston_logger.error(f"数据库初始化失败: {str(exc)}")
        print(f"❌ 数据库初始化失败: {str(exc)}")
        sys.exit(1)


if __name__ == "__main__":
    init_database()
