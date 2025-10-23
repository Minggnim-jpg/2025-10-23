"""
文本处理服务模块
处理文档解析、文本分块和预处理
支持PDF和DOCX格式的文档解析
"""

import re
from typing import List, Dict, Any, Optional
from pathlib import Path
import pdfplumber
from docx import Document as DocxDocument
import uuid

from app.config.settings import settings
from app.core.logging import winston_logger
from app.models.enums import FileType
from app.services.file_service import FileService


class TextProcessor:
    """
    文本处理服务类
    负责文档解析和文本预处理
    """
    
    def __init__(self):
        """初始化文本处理服务"""
        self.file_service = FileService()
    
    async def parse_pdf(self, file_path: Path) -> Dict[str, Any]:
        """
        解析PDF文档
        
        Args:
            file_path: PDF文件路径
            
        Returns:
            Dict[str, Any]: 解析结果，包含文本内容和页码信息
        """
        try:
            winston_logger.info(f"开始解析PDF文档: {file_path}")
            
            parsed_content = {
                "pages": [],
                "total_pages": 0,
                "total_text_length": 0
            }
            
            with pdfplumber.open(file_path) as pdf:
                parsed_content["total_pages"] = len(pdf.pages)
                
                for page_num, page in enumerate(pdf.pages, 1):
                    # 提取文本
                    text = page.extract_text()
                    
                    if text:
                        # 清理文本
                        cleaned_text = self._clean_text(text)
                        
                        page_content = {
                            "page_number": page_num,
                            "text": cleaned_text,
                            "text_length": len(cleaned_text),
                            "start_offset": parsed_content["total_text_length"]
                        }
                        
                        parsed_content["pages"].append(page_content)
                        parsed_content["total_text_length"] += len(cleaned_text)
                        
                        winston_logger.debug(
                            f"PDF页面解析完成: 第{page_num}页",
                            page_number=page_num,
                            text_length=len(cleaned_text)
                        )
            
            winston_logger.info(
                f"PDF文档解析完成: {file_path}",
                total_pages=parsed_content["total_pages"],
                total_text_length=parsed_content["total_text_length"]
            )
            
            return parsed_content
            
        except Exception as exc:
            winston_logger.error(
                f"PDF文档解析失败: {str(exc)}",
                file_path=str(file_path),
                exception_type=type(exc).__name__
            )
            raise exc
    
    async def parse_docx(self, file_path: Path) -> Dict[str, Any]:
        """
        解析DOCX文档
        
        Args:
            file_path: DOCX文件路径
            
        Returns:
            Dict[str, Any]: 解析结果，包含文本内容和段落信息
        """
        try:
            winston_logger.info(f"开始解析DOCX文档: {file_path}")
            
            parsed_content = {
                "pages": [],
                "total_pages": 0,
                "total_text_length": 0
            }
            
            doc = DocxDocument(file_path)
            
            # DOCX没有明确的页面概念，我们按段落分组
            current_page = 1
            current_text = ""
            paragraph_count = 0
            
            for paragraph in doc.paragraphs:
                text = paragraph.text.strip()
                
                if text:
                    # 清理文本
                    cleaned_text = self._clean_text(text)
                    current_text += cleaned_text + "\n"
                    paragraph_count += 1
                    
                    # 每10个段落或达到一定长度作为一个"页面"
                    if paragraph_count >= 10 or len(current_text) > 2000:
                        page_content = {
                            "page_number": current_page,
                            "text": current_text.strip(),
                            "text_length": len(current_text.strip()),
                            "start_offset": parsed_content["total_text_length"]
                        }
                        
                        parsed_content["pages"].append(page_content)
                        parsed_content["total_text_length"] += len(current_text.strip())
                        
                        winston_logger.debug(
                            f"DOCX页面解析完成: 第{current_page}页",
                            page_number=current_page,
                            text_length=len(current_text.strip()),
                            paragraph_count=paragraph_count
                        )
                        
                        # 重置当前页面内容
                        current_page += 1
                        current_text = ""
                        paragraph_count = 0
            
            # 处理剩余内容
            if current_text.strip():
                page_content = {
                    "page_number": current_page,
                    "text": current_text.strip(),
                    "text_length": len(current_text.strip()),
                    "start_offset": parsed_content["total_text_length"]
                }
                
                parsed_content["pages"].append(page_content)
                parsed_content["total_text_length"] += len(current_text.strip())
            
            parsed_content["total_pages"] = len(parsed_content["pages"])
            
            winston_logger.info(
                f"DOCX文档解析完成: {file_path}",
                total_pages=parsed_content["total_pages"],
                total_text_length=parsed_content["total_text_length"]
            )
            
            return parsed_content
            
        except Exception as exc:
            winston_logger.error(
                f"DOCX文档解析失败: {str(exc)}",
                file_path=str(file_path),
                exception_type=type(exc).__name__
            )
            raise exc
    
    async def chunk_text(self, parsed_content: Dict[str, Any], doc_id: str) -> List[Dict[str, Any]]:
        """
        将解析的文本进行分块处理
        
        Args:
            parsed_content: 解析的文档内容
            doc_id: 文档ID
            
        Returns:
            List[Dict[str, Any]]: 分块后的文本列表
        """
        try:
            winston_logger.info(
                f"开始文本分块处理",
                doc_id=doc_id,
                total_pages=parsed_content["total_pages"],
                total_text_length=parsed_content["total_text_length"]
            )
            
            chunks = []
            chunk_index = 0
            
            for page in parsed_content["pages"]:
                page_text = page["text"]
                page_number = page["page_number"]
                
                # 对页面文本进行分块
                page_chunks = self._split_text_into_chunks(
                    page_text, 
                    page_number, 
                    page["start_offset"],
                    doc_id,
                    chunk_index
                )
                
                chunks.extend(page_chunks)
                chunk_index += len(page_chunks)
            
            winston_logger.info(
                f"文本分块处理完成",
                doc_id=doc_id,
                total_chunks=len(chunks),
                average_chunk_size=sum(chunk["text_length"] for chunk in chunks) // len(chunks) if chunks else 0
            )
            
            return chunks
            
        except Exception as exc:
            winston_logger.error(
                f"文本分块处理失败: {str(exc)}",
                doc_id=doc_id,
                exception_type=type(exc).__name__
            )
            raise exc
    
    def _split_text_into_chunks(
        self, 
        text: str, 
        page_number: int, 
        start_offset: int,
        doc_id: str,
        start_chunk_index: int
    ) -> List[Dict[str, Any]]:
        """
        将文本分割成块
        
        Args:
            text: 要分割的文本
            page_number: 页码
            start_offset: 起始偏移
            doc_id: 文档ID
            start_chunk_index: 起始块索引
            
        Returns:
            List[Dict[str, Any]]: 分块结果
        """
        chunks = []
        current_offset = start_offset
        
        # 按句子分割
        sentences = self._split_into_sentences(text)
        
        current_chunk = ""
        chunk_index = start_chunk_index
        
        for sentence in sentences:
            # 如果添加当前句子会超过块大小限制
            if len(current_chunk) + len(sentence) > settings.chunk_size:
                # 保存当前块
                if current_chunk.strip():
                    chunk = {
                        "chunk_id": str(uuid.uuid4()),
                        "doc_id": doc_id,
                        "page": page_number,
                        "chunk_index": chunk_index,
                        "text": current_chunk.strip(),
                        "text_length": len(current_chunk.strip()),
                        "start_offset": current_offset,
                        "end_offset": current_offset + len(current_chunk.strip())
                    }
                    chunks.append(chunk)
                    current_offset += len(current_chunk.strip())
                    chunk_index += 1
                
                # 开始新块
                current_chunk = sentence
            else:
                current_chunk += sentence
        
        # 处理最后一个块
        if current_chunk.strip():
            chunk = {
                "chunk_id": str(uuid.uuid4()),
                "doc_id": doc_id,
                "page": page_number,
                "chunk_index": chunk_index,
                "text": current_chunk.strip(),
                "text_length": len(current_chunk.strip()),
                "start_offset": current_offset,
                "end_offset": current_offset + len(current_chunk.strip())
            }
            chunks.append(chunk)
        
        return chunks
    
    def _split_into_sentences(self, text: str) -> List[str]:
        """
        将文本分割成句子
        
        Args:
            text: 要分割的文本
            
        Returns:
            List[str]: 句子列表
        """
        # 中文句子分割规则
        sentence_endings = r'[。！？；]'
        sentences = re.split(sentence_endings, text)
        
        # 清理和过滤句子
        cleaned_sentences = []
        for sentence in sentences:
            sentence = sentence.strip()
            if sentence and len(sentence) > 10:  # 过滤太短的句子
                cleaned_sentences.append(sentence)
        
        return cleaned_sentences
    
    def _clean_text(self, text: str) -> str:
        """
        清理文本内容
        
        Args:
            text: 原始文本
            
        Returns:
            str: 清理后的文本
        """
        # 移除多余的空白字符
        text = re.sub(r'\s+', ' ', text)
        
        # 移除特殊字符
        text = re.sub(r'[^\w\s\u4e00-\u9fff。，！？；：""''（）【】《》]', '', text)
        
        # 移除多余的换行符
        text = re.sub(r'\n+', '\n', text)
        
        return text.strip()
