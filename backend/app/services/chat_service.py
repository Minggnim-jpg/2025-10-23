"""
聊天服务模块
处理用户问答请求，协调检索和LLM生成
提供完整的问答流程管理
"""

import time
from typing import List, Dict, Any, Optional
from sqlalchemy.orm import Session
import uuid

from app.config.settings import settings
from app.core.logging import winston_logger
from app.models.schemas import ChatRequest, ChatResponse, CitationInfo
from app.models.enums import ErrorCode
from app.services.embedding_service import EmbeddingService
from app.services.faiss_service import FAISSService
from app.services.llm_service import LLMService
from app.services.rerank_service import RerankService
from app.config.database import SessionLocal
from app.models.database import Document, Answer, Citation


class ChatService:
    """
    聊天服务类
    负责处理用户问答请求
    """
    
    def __init__(self):
        """初始化聊天服务"""
        self.embedding_service = EmbeddingService()
        self.faiss_service = FAISSService()
        self.llm_service = LLMService()
        self.rerank_service = RerankService() if settings.use_rerank else None
    
    async def process_question(self, request: ChatRequest, db: Session) -> ChatResponse:
        """
        处理用户问答请求
        
        Args:
            request: 问答请求
            db: 数据库会话
            
        Returns:
            ChatResponse: 问答响应
        """
        try:
            start_time = time.time()
            
            # 记录问答开始
            winston_logger.info(
                f"开始处理问答请求",
                doc_id=request.doc_id,
                question_length=len(request.question),
                top_k=request.top_k,
                use_rerank=request.use_rerank
            )
            
            # 1. 验证文档状态
            await self._validate_document(request.doc_id, db)
            
            # 2. 生成问题向量
            query_vector = await self.embedding_service.generate_embedding(request.question)
            
            # 3. 加载文档索引
            await self._load_document_index(request.doc_id)
            
            # 4. 向量检索
            search_results = await self.faiss_service.search_similar(
                query_vector, 
                top_k=request.top_k
            )
            
            if not search_results:
                return ChatResponse(
                    answer="抱歉，未找到与您的问题相关的内容。请尝试重新表述您的问题。",
                    citations=[],
                    used_model=settings.alibaba_model,
                    message="未找到相关内容"
                )
            
            # 5. 重排序（可选）
            if request.use_rerank and self.rerank_service:
                search_results = await self.rerank_service.rerank_results(
                    request.question, 
                    search_results
                )
                # 取前4个结果
                search_results = search_results[:4]
            
            # 6. 构建Prompt
            context_text = self._build_context(search_results)
            prompt = self._build_prompt(request.question, context_text)
            
            # 7. 调用LLM生成答案
            llm_response = await self.llm_service.generate_answer(prompt)
            
            # 8. 解析答案和引用
            answer_text, citations = self._parse_llm_response(llm_response, search_results)
            
            # 9. 保存问答记录
            answer_id = await self._save_answer_record(request, answer_text, db)
            
            # 10. 保存引用记录
            await self._save_citation_records(answer_id, citations, db)
            
            # 计算处理时间
            duration = time.time() - start_time
            
            # 记录问答完成
            winston_logger.log_llm_generation(
                model=settings.alibaba_model,
                prompt_length=len(prompt),
                response_length=len(answer_text),
                duration=duration
            )
            
            return ChatResponse(
                answer=answer_text,
                citations=citations,
                used_model=settings.alibaba_model,
                message="问答处理完成"
            )
            
        except Exception as exc:
            winston_logger.error(
                f"问答处理失败: {str(exc)}",
                doc_id=request.doc_id,
                question=request.question[:100] + "..." if len(request.question) > 100 else request.question,
                exception_type=type(exc).__name__
            )
            raise exc
    
    async def _validate_document(self, doc_id: str, db: Session) -> None:
        """
        验证文档状态
        
        Args:
            doc_id: 文档ID
            db: 数据库会话
        """
        document = db.query(Document).filter(Document.doc_id == doc_id).first()
        
        if not document:
            raise ValueError(f"文档不存在: {doc_id}")
        
        if document.status != "ready":
            raise ValueError(f"文档未就绪，当前状态: {document.status}")
    
    async def _load_document_index(self, doc_id: str) -> None:
        """
        加载文档的FAISS索引
        
        Args:
            doc_id: 文档ID
        """
        index_path = f"{settings.vector_dir}/{doc_id}.faiss"
        success = await self.faiss_service.load_index(index_path)
        
        if not success:
            raise ValueError(f"无法加载文档索引: {doc_id}")
    
    def _build_context(self, search_results: List[Dict[str, Any]]) -> str:
        """
        构建上下文文本
        
        Args:
            search_results: 搜索结果
            
        Returns:
            str: 上下文文本
        """
        context_parts = []
        
        for i, result in enumerate(search_results, 1):
            context_part = f"[{i}] 第{result['page']}页: {result['text'][:200]}..."
            context_parts.append(context_part)
        
        return "\n\n".join(context_parts)
    
    def _build_prompt(self, question: str, context: str) -> str:
        """
        构建LLM Prompt
        
        Args:
            question: 用户问题
            context: 上下文文本
            
        Returns:
            str: 完整的Prompt
        """
        prompt_template = f"""你是一个专业的文档问答助手。请基于以下文档内容回答用户的问题。

文档内容：
{context}

用户问题：{question}

请按照以下要求回答：
1. 基于提供的文档内容回答问题
2. 如果文档中没有相关信息，请明确说明
3. 在回答中引用具体的文档片段，格式为[1]、[2]等
4. 回答要准确、简洁、有条理
5. 使用中文回答

回答："""
        
        return prompt_template
    
    def _parse_llm_response(
        self, 
        llm_response: str, 
        search_results: List[Dict[str, Any]]
    ) -> tuple[str, List[CitationInfo]]:
        """
        解析LLM响应，提取答案和引用
        
        Args:
            llm_response: LLM原始响应
            search_results: 搜索结果
            
        Returns:
            tuple: (答案文本, 引用列表)
        """
        # 简单的引用解析（实际项目中可以使用更复杂的解析逻辑）
        citations = []
        
        # 查找引用标记
        import re
        citation_pattern = r'\[(\d+)\]'
        citation_matches = re.findall(citation_pattern, llm_response)
        
        for match in citation_matches:
            index = int(match) - 1
            if 0 <= index < len(search_results):
                result = search_results[index]
                citation = CitationInfo(
                    chunk_id=result["chunk_id"],
                    page=result["page"],
                    text_snippet=result["text"][:100] + "...",
                    score=result["score"],
                    rank=result["rank"]
                )
                citations.append(citation)
        
        return llm_response, citations
    
    async def _save_answer_record(
        self, 
        request: ChatRequest, 
        answer_text: str, 
        db: Session
    ) -> str:
        """
        保存问答记录到数据库
        
        Args:
            request: 问答请求
            answer_text: 答案文本
            db: 数据库会话
            
        Returns:
            str: 答案ID
        """
        answer_id = str(uuid.uuid4())
        
        answer = Answer(
            answer_id=answer_id,
            doc_id=request.doc_id,
            question=request.question,
            answer_text=answer_text,
            used_model=settings.alibaba_model
        )
        
        db.add(answer)
        db.commit()
        
        return answer_id
    
    async def _save_citation_records(
        self, 
        answer_id: str, 
        citations: List[CitationInfo], 
        db: Session
    ) -> None:
        """
        保存引用记录到数据库
        
        Args:
            answer_id: 答案ID
            citations: 引用列表
            db: 数据库会话
        """
        for citation in citations:
            citation_record = Citation(
                answer_id=answer_id,
                chunk_id=citation.chunk_id,
                score=citation.score,
                rank=citation.rank
            )
            db.add(citation_record)
        
        db.commit()
