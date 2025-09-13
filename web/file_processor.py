#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Web File Processor - 支持多种文件格式的处理器
支持 PDF, DOCX, TXT, RTF 等格式的文本提取
"""

import os
import sys
import tempfile
import mimetypes
from pathlib import Path
from typing import Optional, List, Dict, Any
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class WebFileProcessor:
    """Web文件处理器，支持多种格式"""
    
    SUPPORTED_EXTENSIONS = {
        '.txt': 'text/plain',
        '.pdf': 'application/pdf', 
        '.docx': 'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
        '.doc': 'application/msword',
        '.rtf': 'application/rtf',
        '.md': 'text/markdown',
        '.html': 'text/html',
        '.htm': 'text/html'
    }
    
    def __init__(self):
        """初始化文件处理器"""
        self.setup_dependencies()
    
    def setup_dependencies(self):
        """设置依赖项"""
        self.has_pypdf2 = False
        self.has_docx = False
        self.has_pandoc = False
        
        try:
            import PyPDF2
            self.has_pypdf2 = True
            logger.info("PyPDF2 available for PDF processing")
        except ImportError:
            logger.warning("PyPDF2 not available - PDF processing disabled")
        
        try:
            import docx
            self.has_docx = True
            logger.info("python-docx available for DOCX processing")
        except ImportError:
            logger.warning("python-docx not available - DOCX processing disabled")
        
        try:
            import pypandoc
            self.has_pandoc = True
            logger.info("pypandoc available for additional format support")
        except ImportError:
            logger.warning("pypandoc not available - some formats may not be supported")
    
    def is_supported_format(self, filename: str) -> bool:
        """检查文件格式是否支持"""
        ext = Path(filename).suffix.lower()
        return ext in self.SUPPORTED_EXTENSIONS
    
    def get_file_info(self, file_path: Path) -> Dict[str, Any]:
        """获取文件信息"""
        if not file_path.exists():
            raise FileNotFoundError(f"File not found: {file_path}")
        
        stat = file_path.stat()
        ext = file_path.suffix.lower()
        
        return {
            'filename': file_path.name,
            'size': stat.st_size,
            'size_mb': round(stat.st_size / (1024 * 1024), 2),
            'extension': ext,
            'mime_type': self.SUPPORTED_EXTENSIONS.get(ext, 'unknown'),
            'supported': self.is_supported_format(file_path.name),
            'modified_time': stat.st_mtime
        }
    
    def extract_text(self, file_path: Path) -> str:
        """从文件中提取文本"""
        if not file_path.exists():
            raise FileNotFoundError(f"File not found: {file_path}")
        
        ext = file_path.suffix.lower()
        
        try:
            if ext == '.txt':
                return self._extract_from_txt(file_path)
            elif ext == '.pdf':
                return self._extract_from_pdf(file_path)
            elif ext in ['.docx', '.doc']:
                return self._extract_from_docx(file_path)
            elif ext == '.rtf':
                return self._extract_from_rtf(file_path)
            elif ext == '.md':
                return self._extract_from_markdown(file_path)
            elif ext in ['.html', '.htm']:
                return self._extract_from_html(file_path)
            else:
                raise ValueError(f"Unsupported file format: {ext}")
                
        except Exception as e:
            logger.error(f"Error extracting text from {file_path}: {str(e)}")
            # Fallback to plain text reading
            try:
                return self._extract_from_txt(file_path)
            except:
                raise ValueError(f"Failed to extract text from {file_path}: {str(e)}")
    
    def _extract_from_txt(self, file_path: Path) -> str:
        """从TXT文件提取文本"""
        encodings = ['utf-8', 'gbk', 'gb2312', 'latin-1']
        
        for encoding in encodings:
            try:
                with open(file_path, 'r', encoding=encoding) as f:
                    content = f.read()
                logger.info(f"Successfully read {file_path} with {encoding} encoding")
                return content
            except UnicodeDecodeError:
                continue
        
        # Final fallback - read as binary and decode with errors='ignore'
        with open(file_path, 'rb') as f:
            content = f.read()
        return content.decode('utf-8', errors='ignore')
    
    def _extract_from_pdf(self, file_path: Path) -> str:
        """从PDF文件提取文本"""
        if not self.has_pypdf2:
            raise ValueError("PyPDF2 not available for PDF processing")
        
        import PyPDF2
        
        text_content = []
        
        try:
            with open(file_path, 'rb') as f:
                pdf_reader = PyPDF2.PdfReader(f)
                
                for page_num, page in enumerate(pdf_reader.pages):
                    try:
                        page_text = page.extract_text()
                        if page_text.strip():
                            text_content.append(f"\\n--- Page {page_num + 1} ---\\n")
                            text_content.append(page_text)
                    except Exception as e:
                        logger.warning(f"Error extracting page {page_num + 1}: {str(e)}")
                        continue
            
            if not text_content:
                raise ValueError("No text could be extracted from PDF")
            
            return '\\n'.join(text_content)
            
        except Exception as e:
            logger.error(f"PDF extraction error: {str(e)}")
            raise ValueError(f"Failed to extract text from PDF: {str(e)}")
    
    def _extract_from_docx(self, file_path: Path) -> str:
        """从DOCX文件提取文本"""
        if not self.has_docx:
            raise ValueError("python-docx not available for DOCX processing")
        
        import docx
        
        try:
            doc = docx.Document(file_path)
            text_content = []
            
            # Extract paragraphs
            for paragraph in doc.paragraphs:
                if paragraph.text.strip():
                    text_content.append(paragraph.text)
            
            # Extract tables
            for table in doc.tables:
                for row in table.rows:
                    row_text = []
                    for cell in row.cells:
                        if cell.text.strip():
                            row_text.append(cell.text.strip())
                    if row_text:
                        text_content.append('\\t'.join(row_text))
            
            if not text_content:
                raise ValueError("No text found in document")
            
            return '\\n'.join(text_content)
            
        except Exception as e:
            logger.error(f"DOCX extraction error: {str(e)}")
            raise ValueError(f"Failed to extract text from DOCX: {str(e)}")
    
    def _extract_from_rtf(self, file_path: Path) -> str:
        """从RTF文件提取文本"""
        if self.has_pandoc:
            return self._extract_with_pandoc(file_path, 'rtf')
        else:
            # Basic RTF parsing (simplified)
            try:
                with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                    content = f.read()
                
                # Very basic RTF cleaning - remove RTF codes
                import re
                # Remove RTF control words
                content = re.sub(r'\\[a-z]+\\d*\\s*', '', content)
                # Remove braces
                content = re.sub(r'[{}]', '', content)
                # Clean up whitespace
                content = re.sub(r'\\s+', ' ', content)
                
                return content.strip()
                
            except Exception as e:
                raise ValueError(f"Failed to extract text from RTF: {str(e)}")
    
    def _extract_from_markdown(self, file_path: Path) -> str:
        """从Markdown文件提取文本"""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # Option 1: Return raw markdown (preserve structure)
            # return content
            
            # Option 2: Convert to plain text (remove markdown syntax)
            import re
            
            # Remove markdown syntax
            # Headers
            content = re.sub(r'^#{1,6}\\s*', '', content, flags=re.MULTILINE)
            # Bold/Italic
            content = re.sub(r'\\*{1,2}(.*?)\\*{1,2}', r'\\1', content)
            content = re.sub(r'_{1,2}(.*?)_{1,2}', r'\\1', content)
            # Links
            content = re.sub(r'\\[([^\\]]+)\\]\\([^\\)]+\\)', r'\\1', content)
            # Code blocks
            content = re.sub(r'```[^`]*```', '', content, flags=re.DOTALL)
            content = re.sub(r'`([^`]+)`', r'\\1', content)
            
            return content
            
        except Exception as e:
            raise ValueError(f"Failed to extract text from Markdown: {str(e)}")
    
    def _extract_from_html(self, file_path: Path) -> str:
        """从HTML文件提取文本"""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # Basic HTML tag removal
            import re
            
            # Remove script and style tags completely
            content = re.sub(r'<script[^>]*>.*?</script>', '', content, flags=re.DOTALL | re.IGNORECASE)
            content = re.sub(r'<style[^>]*>.*?</style>', '', content, flags=re.DOTALL | re.IGNORECASE)
            
            # Remove HTML tags
            content = re.sub(r'<[^>]+>', '', content)
            
            # Decode HTML entities
            import html
            content = html.unescape(content)
            
            # Clean up whitespace
            content = re.sub(r'\\s+', ' ', content)
            
            return content.strip()
            
        except Exception as e:
            raise ValueError(f"Failed to extract text from HTML: {str(e)}")
    
    def _extract_with_pandoc(self, file_path: Path, format_from: str) -> str:
        """使用pandoc提取文本"""
        if not self.has_pandoc:
            raise ValueError("pypandoc not available")
        
        import pypandoc
        
        try:
            # Convert to plain text using pandoc
            output = pypandoc.convert_file(str(file_path), 'plain', format=format_from)
            return output
        except Exception as e:
            logger.error(f"Pandoc conversion error: {str(e)}")
            raise ValueError(f"Failed to convert with pandoc: {str(e)}")
    
    def validate_file(self, file_path: Path, max_size_mb: int = 100) -> Dict[str, Any]:
        """验证文件"""
        info = self.get_file_info(file_path)
        
        validation = {
            'valid': True,
            'errors': [],
            'warnings': []
        }
        
        # Check file size
        if info['size_mb'] > max_size_mb:
            validation['valid'] = False
            validation['errors'].append(f"File too large: {info['size_mb']:.2f}MB > {max_size_mb}MB")
        
        # Check if supported
        if not info['supported']:
            validation['valid'] = False
            validation['errors'].append(f"Unsupported file format: {info['extension']}")
        
        # Check if file is readable
        try:
            with open(file_path, 'rb') as f:
                f.read(1024)  # Try to read first 1KB
        except Exception as e:
            validation['valid'] = False
            validation['errors'].append(f"File not readable: {str(e)}")
        
        # Add warnings for large files
        if info['size_mb'] > 50:
            validation['warnings'].append(f"Large file ({info['size_mb']:.2f}MB) may take longer to process")
        
        return validation