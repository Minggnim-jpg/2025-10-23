#!/usr/bin/env python3
"""
RAG系统启动脚本
用于启动FastAPI应用
"""

import sys
import uvicorn
from pathlib import Path

# 添加项目根目录到Python路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from app.config.settings import settings
from app.core.logging import winston_logger


def main():
    """
    启动应用主函数
    """
    try:
        winston_logger.info(
            f"启动RAG系统",
            app_name=settings.app_name,
            version=settings.app_version,
            host=settings.host,
            port=settings.port,
            debug=settings.debug
        )
        
        # 启动FastAPI应用
        uvicorn.run(
            "app.main:app",
            host=settings.host,
            port=settings.port,
            reload=settings.debug,
            log_level=settings.log_level.lower(),
            access_log=True
        )
        
    except KeyboardInterrupt:
        winston_logger.info("应用被用户中断")
        print("\n👋 应用已停止")
    except Exception as exc:
        winston_logger.error(f"应用启动失败: {str(exc)}")
        print(f"❌ 应用启动失败: {str(exc)}")
        sys.exit(1)


if __name__ == "__main__":
    main()
