"""
问答API路由
处理用户问答相关的HTTP请求
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.config.database import get_db
from app.core.logging import winston_logger
from app.models.schemas import ChatRequest, ChatResponse
from app.services.chat_service import ChatService
from app.models.enums import ErrorCode

router = APIRouter()


@router.post("/chat/ask", response_model=ChatResponse)
async def ask_question(
    request: ChatRequest,
    db: Session = Depends(get_db),
    chat_service: ChatService = Depends()
):
    """
    处理用户问答请求
    
    Args:
        request: 问答请求数据
        db: 数据库会话
        chat_service: 聊天服务依赖
        
    Returns:
        ChatResponse: 问答结果
        
    Raises:
        HTTPException: 文档不存在或处理失败
    """
    try:
        # 记录问答请求
        winston_logger.info(
            f"收到问答请求",
            doc_id=request.doc_id,
            question_length=len(request.question),
            top_k=request.top_k,
            use_rerank=request.use_rerank
        )
        
        # 处理问答请求
        response = await chat_service.process_question(request, db)
        
        # 记录问答成功
        winston_logger.info(
            f"问答处理成功",
            doc_id=request.doc_id,
            answer_length=len(response.answer),
            citations_count=len(response.citations),
            used_model=response.used_model
        )
        
        return response
        
    except HTTPException:
        raise
    except Exception as exc:
        winston_logger.error(
            f"问答处理失败: {str(exc)}",
            doc_id=request.doc_id,
            question=request.question[:100] + "..." if len(request.question) > 100 else request.question,
            exception_type=type(exc).__name__
        )
        
        raise HTTPException(
            status_code=500,
            detail="问答处理失败，请稍后重试"
        )
