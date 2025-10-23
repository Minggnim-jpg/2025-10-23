"""
LLM服务模块
集成阿里云百炼平台，提供大语言模型调用功能
支持OpenAI兼容接口和流式响应
"""

import json
import time
from typing import Dict, Any, Optional
import httpx
import asyncio

from app.config.settings import settings
from app.core.logging import winston_logger
from app.models.enums import LLMProvider


class LLMService:
    """
    LLM服务类
    负责调用大语言模型生成答案
    """
    
    def __init__(self):
        """初始化LLM服务"""
        self.provider = settings.llm_provider
        self.api_key = self._get_api_key()
        self.base_url = self._get_base_url()
        self.model = self._get_model()
        self.client = httpx.AsyncClient(timeout=30.0)
    
    def _get_api_key(self) -> str:
        """获取API密钥"""
        if self.provider == LLMProvider.ALIBABA:
            return settings.alibaba_api_key
        elif self.provider == LLMProvider.OPENAI:
            return settings.openai_api_key
        else:
            raise ValueError(f"不支持的LLM提供商: {self.provider}")
    
    def _get_base_url(self) -> str:
        """获取API基础URL"""
        if self.provider == LLMProvider.ALIBABA:
            return settings.alibaba_base_url
        elif self.provider == LLMProvider.OPENAI:
            return settings.openai_base_url
        else:
            raise ValueError(f"不支持的LLM提供商: {self.provider}")
    
    def _get_model(self) -> str:
        """获取模型名称"""
        if self.provider == LLMProvider.ALIBABA:
            return settings.alibaba_model
        elif self.provider == LLMProvider.OPENAI:
            return settings.openai_model
        else:
            raise ValueError(f"不支持的LLM提供商: {self.provider}")
    
    async def generate_answer(self, prompt: str) -> str:
        """
        生成答案
        
        Args:
            prompt: 输入提示词
            
        Returns:
            str: 生成的答案
        """
        try:
            start_time = time.time()
            
            # 记录LLM调用开始
            winston_logger.info(
                f"开始调用LLM生成答案",
                provider=self.provider,
                model=self.model,
                prompt_length=len(prompt)
            )
            
            # 构建请求数据
            request_data = self._build_request_data(prompt)
            
            # 发送请求
            response = await self._send_request(request_data)
            
            # 解析响应
            answer = self._parse_response(response)
            
            # 计算耗时
            duration = time.time() - start_time
            
            # 记录LLM调用完成
            winston_logger.log_llm_generation(
                model=self.model,
                prompt_length=len(prompt),
                response_length=len(answer),
                duration=duration
            )
            
            return answer
            
        except Exception as exc:
            winston_logger.error(
                f"LLM调用失败: {str(exc)}",
                provider=self.provider,
                model=self.model,
                prompt_length=len(prompt),
                exception_type=type(exc).__name__
            )
            raise exc
    
    def _build_request_data(self, prompt: str) -> Dict[str, Any]:
        """
        构建请求数据
        
        Args:
            prompt: 输入提示词
            
        Returns:
            Dict[str, Any]: 请求数据
        """
        if self.provider == LLMProvider.ALIBABA:
            return {
                "model": self.model,
                "messages": [
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                "temperature": 0.7,
                "max_tokens": 2000,
                "stream": False
            }
        elif self.provider == LLMProvider.OPENAI:
            return {
                "model": self.model,
                "messages": [
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                "temperature": 0.7,
                "max_tokens": 2000,
                "stream": False
            }
        else:
            raise ValueError(f"不支持的LLM提供商: {self.provider}")
    
    async def _send_request(self, request_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        发送HTTP请求
        
        Args:
            request_data: 请求数据
            
        Returns:
            Dict[str, Any]: 响应数据
        """
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        
        url = f"{self.base_url}/chat/completions"
        
        try:
            response = await self.client.post(url, json=request_data, headers=headers)
            response.raise_for_status()
            
            return response.json()
            
        except httpx.HTTPStatusError as exc:
            winston_logger.error(
                f"LLM API HTTP错误: {exc.response.status_code}",
                status_code=exc.response.status_code,
                response_text=exc.response.text
            )
            raise exc
        except httpx.RequestError as exc:
            winston_logger.error(f"LLM API请求错误: {str(exc)}")
            raise exc
    
    def _parse_response(self, response: Dict[str, Any]) -> str:
        """
        解析响应数据
        
        Args:
            response: 响应数据
            
        Returns:
            str: 解析后的答案
        """
        try:
            if "choices" in response and len(response["choices"]) > 0:
                choice = response["choices"][0]
                if "message" in choice and "content" in choice["message"]:
                    return choice["message"]["content"].strip()
            
            # 如果没有找到预期的响应格式，记录警告
            winston_logger.warn(
                f"LLM响应格式异常",
                response_keys=list(response.keys())
            )
            
            return "抱歉，无法生成有效的答案。"
            
        except Exception as exc:
            winston_logger.error(
                f"LLM响应解析失败: {str(exc)}",
                response=response,
                exception_type=type(exc).__name__
            )
            raise exc
    
    async def test_connection(self) -> bool:
        """
        测试LLM连接
        
        Returns:
            bool: 连接是否正常
        """
        try:
            test_prompt = "你好，请回复'连接正常'"
            answer = await self.generate_answer(test_prompt)
            
            winston_logger.info(
                f"LLM连接测试成功",
                provider=self.provider,
                model=self.model,
                test_response=answer[:50]
            )
            
            return True
            
        except Exception as exc:
            winston_logger.error(
                f"LLM连接测试失败: {str(exc)}",
                provider=self.provider,
                model=self.model,
                exception_type=type(exc).__name__
            )
            return False
    
    def get_service_info(self) -> Dict[str, Any]:
        """
        获取服务信息
        
        Returns:
            Dict[str, Any]: 服务信息
        """
        return {
            "provider": self.provider,
            "model": self.model,
            "base_url": self.base_url,
            "api_key_configured": bool(self.api_key)
        }
    
    async def close(self):
        """关闭HTTP客户端"""
        await self.client.aclose()
