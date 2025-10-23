"""
系统测试脚本
用于验证RAG系统的基本功能
"""

import sys
import asyncio
from pathlib import Path

# 添加项目根目录到Python路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from app.config.settings import settings
from app.core.logging import winston_logger
from app.services.embedding_service import EmbeddingService
from app.services.llm_service import LLMService


async def test_embedding_service():
    """测试向量化服务"""
    print("🧪 测试向量化服务...")
    
    try:
        embedding_service = EmbeddingService()
        
        # 测试单个文本向量化
        test_text = "这是一个测试文本"
        vector = await embedding_service.generate_embedding(test_text)
        
        print(f"✅ 向量化成功: 维度 {len(vector)}")
        
        # 测试批量向量化
        test_texts = ["文本1", "文本2", "文本3"]
        vectors = await embedding_service.generate_batch_embeddings(test_texts)
        
        print(f"✅ 批量向量化成功: {len(vectors)} 个向量")
        
        return True
        
    except Exception as exc:
        print(f"❌ 向量化服务测试失败: {str(exc)}")
        return False


async def test_llm_service():
    """测试LLM服务"""
    print("🧪 测试LLM服务...")
    
    try:
        llm_service = LLMService()
        
        # 测试连接
        connection_ok = await llm_service.test_connection()
        
        if connection_ok:
            print("✅ LLM服务连接正常")
            
            # 测试问答
            test_prompt = "请简单介绍一下人工智能"
            answer = await llm_service.generate_answer(test_prompt)
            
            print(f"✅ LLM问答成功: {answer[:50]}...")
            return True
        else:
            print("❌ LLM服务连接失败")
            return False
            
    except Exception as exc:
        print(f"❌ LLM服务测试失败: {str(exc)}")
        return False


async def test_configuration():
    """测试配置"""
    print("🧪 测试系统配置...")
    
    try:
        # 检查关键配置
        required_configs = [
            'embedding_model',
            'alibaba_api_key',
            'upload_dir',
            'vector_dir'
        ]
        
        missing_configs = []
        for config in required_configs:
            if not hasattr(settings, config) or not getattr(settings, config):
                missing_configs.append(config)
        
        if missing_configs:
            print(f"❌ 缺少配置: {', '.join(missing_configs)}")
            return False
        
        print("✅ 配置检查通过")
        return True
        
    except Exception as exc:
        print(f"❌ 配置测试失败: {str(exc)}")
        return False


async def main():
    """主测试函数"""
    print("🚀 开始RAG系统测试...")
    print("=" * 50)
    
    # 测试配置
    config_ok = await test_configuration()
    if not config_ok:
        print("\n❌ 配置测试失败，请检查.env文件")
        return
    
    # 测试向量化服务
    embedding_ok = await test_embedding_service()
    
    # 测试LLM服务
    llm_ok = await test_llm_service()
    
    print("\n" + "=" * 50)
    print("📊 测试结果汇总:")
    print(f"配置检查: {'✅ 通过' if config_ok else '❌ 失败'}")
    print(f"向量化服务: {'✅ 通过' if embedding_ok else '❌ 失败'}")
    print(f"LLM服务: {'✅ 通过' if llm_ok else '❌ 失败'}")
    
    if all([config_ok, embedding_ok, llm_ok]):
        print("\n🎉 所有测试通过！系统可以正常使用。")
    else:
        print("\n⚠️  部分测试失败，请检查相关配置和服务。")


if __name__ == "__main__":
    asyncio.run(main())
