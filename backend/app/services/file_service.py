"""
文件服务模块
处理文件上传、存储和管理
支持PDF和DOCX格式的文件操作
"""

import os
import shutil
from pathlib import Path
from typing import Optional
from fastapi import UploadFile
import uuid

from app.config.settings import settings
from app.core.logging import winston_logger
from app.models.enums import FileType, ErrorCode


class FileService:
    """
    文件服务类
    负责文件的存储、读取和管理
    """
    
    def __init__(self):
        """初始化文件服务"""
        self.upload_dir = Path(settings.upload_dir)
        self.upload_dir.mkdir(parents=True, exist_ok=True)
    
    async def save_uploaded_file(self, file: UploadFile, doc_id: str) -> Path:
        """
        保存上传的文件
        
        Args:
            file: 上传的文件对象
            doc_id: 文档ID
            
        Returns:
            Path: 保存的文件路径
            
        Raises:
            Exception: 文件保存失败
        """
        try:
            # 确定文件扩展名
            file_extension = self._get_file_extension(file.filename)
            
            # 生成文件名
            filename = f"{doc_id}.{file_extension}"
            file_path = self.upload_dir / filename
            
            # 记录文件保存开始
            winston_logger.info(
                f"开始保存文件: {file.filename}",
                doc_id=doc_id,
                filename=filename,
                file_path=str(file_path)
            )
            
            # 保存文件
            with open(file_path, "wb") as buffer:
                shutil.copyfileobj(file.file, buffer)
            
            # 记录文件保存成功
            winston_logger.info(
                f"文件保存成功: {file.filename}",
                doc_id=doc_id,
                file_path=str(file_path),
                size=file_path.stat().st_size
            )
            
            return file_path
            
        except Exception as exc:
            winston_logger.error(
                f"文件保存失败: {str(exc)}",
                doc_id=doc_id,
                filename=file.filename,
                exception_type=type(exc).__name__
            )
            raise exc
    
    def get_file_path(self, doc_id: str, file_type: FileType) -> Path:
        """
        获取文件路径
        
        Args:
            doc_id: 文档ID
            file_type: 文件类型
            
        Returns:
            Path: 文件路径
        """
        filename = f"{doc_id}.{file_type.value}"
        return self.upload_dir / filename
    
    def file_exists(self, doc_id: str, file_type: FileType) -> bool:
        """
        检查文件是否存在
        
        Args:
            doc_id: 文档ID
            file_type: 文件类型
            
        Returns:
            bool: 文件是否存在
        """
        file_path = self.get_file_path(doc_id, file_type)
        return file_path.exists()
    
    def delete_file(self, doc_id: str, file_type: FileType) -> bool:
        """
        删除文件
        
        Args:
            doc_id: 文档ID
            file_type: 文件类型
            
        Returns:
            bool: 是否删除成功
        """
        try:
            file_path = self.get_file_path(doc_id, file_type)
            
            if file_path.exists():
                file_path.unlink()
                winston_logger.info(
                    f"文件删除成功: {file_path}",
                    doc_id=doc_id,
                    file_type=file_type.value
                )
                return True
            else:
                winston_logger.warn(
                    f"文件不存在: {file_path}",
                    doc_id=doc_id,
                    file_type=file_type.value
                )
                return False
                
        except Exception as exc:
            winston_logger.error(
                f"文件删除失败: {str(exc)}",
                doc_id=doc_id,
                file_type=file_type.value,
                exception_type=type(exc).__name__
            )
            return False
    
    def get_file_size(self, doc_id: str, file_type: FileType) -> Optional[int]:
        """
        获取文件大小
        
        Args:
            doc_id: 文档ID
            file_type: 文件类型
            
        Returns:
            Optional[int]: 文件大小（字节），文件不存在时返回None
        """
        file_path = self.get_file_path(doc_id, file_type)
        
        if file_path.exists():
            return file_path.stat().st_size
        else:
            return None
    
    def _get_file_extension(self, filename: str) -> str:
        """
        获取文件扩展名
        
        Args:
            filename: 文件名
            
        Returns:
            str: 文件扩展名
        """
        if not filename:
            raise ValueError("文件名不能为空")
        
        extension = filename.split('.')[-1].lower()
        
        if extension not in [ft.value for ft in FileType]:
            raise ValueError(f"不支持的文件扩展名: {extension}")
        
        return extension
    
    def validate_file_type(self, filename: str) -> bool:
        """
        验证文件类型
        
        Args:
            filename: 文件名
            
        Returns:
            bool: 是否为支持的文件类型
        """
        try:
            extension = self._get_file_extension(filename)
            return extension in [ft.value for ft in FileType]
        except ValueError:
            return False
    
    def get_supported_extensions(self) -> list:
        """
        获取支持的文件扩展名列表
        
        Returns:
            list: 支持的扩展名列表
        """
        return [ft.value for ft in FileType]
