"""
文件处理模块
负责扫描输入文件夹、读取txt格式的医学论文文件
"""
import os
import re
import unicodedata
import asyncio
import aiofiles
from pathlib import Path
from typing import List, Generator, Optional, Tuple
from loguru import logger


class FileNameSanitizer:
    """文件名清理和标准化工具"""
    
    # 非法字符替换规则
    ILLEGAL_CHARS = r'[<>:"/\\|?*\x00-\x1f]'
    # 保留字符的处理
    RESERVED_NAMES = {
        'CON', 'PRN', 'AUX', 'NUL',
        'COM1', 'COM2', 'COM3', 'COM4', 'COM5', 'COM6', 'COM7', 'COM8', 'COM9',
        'LPT1', 'LPT2', 'LPT3', 'LPT4', 'LPT5', 'LPT6', 'LPT7', 'LPT8', 'LPT9'
    }
    
    @staticmethod
    def sanitize_filename(filename: str, max_length: int = 100) -> str:
        """
        清理并标准化文件名
        - 移除非法字符
        - 处理Unicode字符
        - 限制长度
        - 处理保留字符
        """
        # 移除文件扩展名
        name_without_ext = Path(filename).stem
        
        # Unicode标准化
        name_without_ext = unicodedata.normalize('NFKC', name_without_ext)
        
        # 替换非法字符为下划线
        clean_name = re.sub(FileNameSanitizer.ILLEGAL_CHARS, '_', name_without_ext)
        
        # 移除连续的下划线和空格
        clean_name = re.sub(r'[_\s]+', '_', clean_name)
        
        # 移除前后的下划线和点
        clean_name = clean_name.strip('_. ')
        
        # 检查保留字符
        if clean_name.upper() in FileNameSanitizer.RESERVED_NAMES:
            clean_name = f"{clean_name}_file"
        
        # 限制长度
        if len(clean_name) > max_length:
            # 尝试智能截断，保留重要部分
            clean_name = FileNameSanitizer._smart_truncate(clean_name, max_length)
        
        # 确保不以点开头（隐藏文件）
        if clean_name.startswith('.'):
            clean_name = 'file' + clean_name
            
        # 如果清理后为空，使用默认名称
        if not clean_name:
            clean_name = 'unnamed_file'
            
        return clean_name
    
    @staticmethod
    def _smart_truncate(text: str, max_length: int) -> str:
        """智能截断文本，尽量保留有意义的部分"""
        if len(text) <= max_length:
            return text
        
        # 尝试在单词边界截断
        truncated = text[:max_length]
        last_underscore = truncated.rfind('_')
        
        if last_underscore > max_length // 2:  # 如果下划线位置合理
            return text[:last_underscore]
        else:
            # 直接截断并添加省略标记
            return text[:max_length - 3] + "___"


class PaperFile:
    """论文文件数据类"""
    
    def __init__(self, file_path: Path, original_name: str):
        self.file_path = file_path
        self.original_name = original_name
        self.original_filename = original_name  # 添加别名以兼容main.py中的调用
        self.sanitized_name = FileNameSanitizer.sanitize_filename(original_name)
        self.content: Optional[str] = None
        self.size: int = file_path.stat().st_size if file_path.exists() else 0
    
    def __str__(self):
        return f"PaperFile(original='{self.original_name}', sanitized='{self.sanitized_name}', size={self.size})"


class FileProcessor:
    """文件处理器"""
    
    def __init__(self, input_folder: str, max_filename_length: int = 100):
        self.input_folder = Path(input_folder)
        self.max_filename_length = max_filename_length
        
    def scan_directory(self, input_directory: str) -> List[PaperFile]:
        """
        扫描输入文件夹中的txt文件
        返回论文文件列表
        """
        input_folder = Path(input_directory)
        
        if not input_folder.exists():
            raise FileNotFoundError(f"输入文件夹不存在: {input_folder}")
        
        if not input_folder.is_dir():
            raise NotADirectoryError(f"输入路径不是文件夹: {input_folder}")
        
        paper_files = []
        txt_files = list(input_folder.glob("*.txt"))
        
        logger.info(f"在 {input_folder} 中找到 {len(txt_files)} 个txt文件")
        
        for txt_file in txt_files:
            try:
                if txt_file.is_file() and txt_file.stat().st_size > 0:
                    paper_file = PaperFile(txt_file, txt_file.name)
                    paper_files.append(paper_file)
                    logger.debug(f"添加文件: {paper_file}")
                else:
                    logger.warning(f"跳过空文件或非文件: {txt_file}")
            except Exception as e:
                logger.error(f"处理文件 {txt_file} 时出错: {e}")
                continue
        
        logger.info(f"成功扫描到 {len(paper_files)} 个有效论文文件")
        return paper_files

    async def scan_papers(self) -> List[PaperFile]:
        """
        扫描输入文件夹中的txt文件 (异步版本)
        返回论文文件列表
        """
        if not self.input_folder.exists():
            raise FileNotFoundError(f"输入文件夹不存在: {self.input_folder}")
        
        if not self.input_folder.is_dir():
            raise NotADirectoryError(f"输入路径不是文件夹: {self.input_folder}")
        
        paper_files = []
        txt_files = list(self.input_folder.glob("*.txt"))
        
        logger.info(f"在 {self.input_folder} 中找到 {len(txt_files)} 个txt文件")
        
        for txt_file in txt_files:
            try:
                if txt_file.is_file() and txt_file.stat().st_size > 0:
                    paper_file = PaperFile(txt_file, txt_file.name)
                    paper_files.append(paper_file)
                    logger.debug(f"添加文件: {paper_file}")
                else:
                    logger.warning(f"跳过空文件或非文件: {txt_file}")
            except Exception as e:
                logger.error(f"处理文件 {txt_file} 时出错: {e}")
                continue
        
        logger.info(f"成功扫描到 {len(paper_files)} 个有效论文文件")
        return paper_files
    
    async def read_paper_content(self, paper_file: PaperFile) -> bool:
        """
        读取论文内容 (异步版本)
        返回是否读取成功
        """
        try:
            async with aiofiles.open(paper_file.file_path, 'r', encoding='utf-8') as f:
                content = await f.read()
                
                if not content.strip():
                    logger.warning(f"文件内容为空: {paper_file.original_name}")
                    return False
                
                paper_file.content = content.strip()
                logger.debug(f"成功读取文件内容: {paper_file.original_name} ({len(content)} 字符)")
                return True
                
        except UnicodeDecodeError:
            # 尝试其他编码
            try:
                async with aiofiles.open(paper_file.file_path, 'r', encoding='gbk') as f:
                    content = await f.read()
                    paper_file.content = content.strip()
                    logger.debug(f"使用GBK编码成功读取: {paper_file.original_name}")
                    return True
            except Exception as e:
                logger.error(f"使用GBK编码读取文件失败 {paper_file.original_name}: {e}")
        
        except Exception as e:
            logger.error(f"读取文件失败 {paper_file.original_name}: {e}")
            return False
        
        return False
    
    async def read_file_async(self, file_path: Path) -> Optional[str]:
        """
        读取文件内容 (异步版本)
        返回文件内容字符串，读取失败返回None
        """
        try:
            async with aiofiles.open(file_path, 'r', encoding='utf-8') as f:
                content = await f.read()
                
                if not content.strip():
                    logger.warning(f"文件内容为空: {file_path}")
                    return None
                
                logger.debug(f"成功读取文件内容: {file_path} ({len(content)} 字符)")
                return content.strip()
                
        except UnicodeDecodeError:
            # 尝试其他编码
            try:
                async with aiofiles.open(file_path, 'r', encoding='gbk') as f:
                    content = await f.read()
                    logger.debug(f"使用GBK编码成功读取: {file_path}")
                    return content.strip()
            except Exception as e:
                logger.error(f"使用GBK编码读取文件失败 {file_path}: {e}")
        
        except Exception as e:
            logger.error(f"读取文件失败 {file_path}: {e}")
            return None
        
        return None

    async def batch_read_papers(self, paper_files: List[PaperFile]) -> Tuple[List[PaperFile], List[PaperFile]]:
        """
        批量读取论文内容 (异步版本)
        返回 (成功列表, 失败列表)
        """
        successful_papers = []
        failed_papers = []
        
        # 并发读取文件以提高性能
        tasks = []
        for paper_file in paper_files:
            task = self.read_paper_content(paper_file)
            tasks.append((paper_file, task))
        
        # 等待所有读取任务完成
        for paper_file, task in tasks:
            success = await task
            if success:
                successful_papers.append(paper_file)
            else:
                failed_papers.append(paper_file)
        
        logger.info(f"批量读取完成: 成功 {len(successful_papers)} 个, 失败 {len(failed_papers)} 个")
        return successful_papers, failed_papers
    
    def validate_paper_content(self, paper_file: PaperFile) -> bool:
        """
        验证论文内容是否适合处理
        检查内容长度、格式等基本要求
        """
        if not paper_file.content:
            return False
        
        content = paper_file.content
        
        # 检查最小长度
        if len(content) < 100:  # 少于100个字符可能不是有效论文
            logger.warning(f"文件内容太短: {paper_file.original_name} ({len(content)} 字符)")
            return False
        
        # 检查是否包含基本的学术内容指标
        academic_indicators = [
            'abstract', 'introduction', 'method', 'result', 'conclusion',
            'discussion', 'reference', 'study', 'analysis', 'research',
            '摘要', '介绍', '方法', '结果', '结论', '讨论', '参考', '研究', '分析'
        ]
        
        content_lower = content.lower()
        has_academic_content = any(indicator in content_lower for indicator in academic_indicators)
        
        if not has_academic_content:
            logger.warning(f"文件可能不是学术论文: {paper_file.original_name}")
        
        return True  # 即使没有学术指标也继续处理，因为可能是其他格式的有效内容
    
    def generate_output_filename(self, paper_file: PaperFile) -> str:
        """
        为输出的JSONL文件生成文件名
        """
        base_name = paper_file.sanitized_name
        return f"{base_name}_questions.jsonl"