"""
输出管理模块
负责JSONL文件的生成、保存和管理
"""
import json
import asyncio
import aiofiles
from pathlib import Path
from typing import List, Dict, Any, Optional
from dataclasses import dataclass, asdict
from datetime import datetime
import shutil
from loguru import logger

from .file_processor import PaperFile, FileNameSanitizer
from .question_validator import QuestionMeta


@dataclass
class OutputRecord:
    """输出记录数据类 - 支持结构化问题对象"""
    question: str
    source_paper: str
    paper_path: str
    quality_score: float
    relevance_score: float
    complexity_score: float
    medical_keywords_count: int
    word_count: int
    generation_timestamp: str
    metadata: Dict[str, Any]
    # 新增：结构化问题数据
    structured_question: Dict[str, Any]
    
    @classmethod
    def from_question_meta(cls, question_meta: QuestionMeta, paper_file: PaperFile) -> 'OutputRecord':
        """从QuestionMeta创建OutputRecord - 支持结构化数据"""
        # 构建完整的结构化问题对象
        structured_question = question_meta.structured_data.copy() if question_meta.structured_data else {}
        
        # 确保必要字段存在
        if 'question' not in structured_question:
            structured_question['question'] = question_meta.text
        
        # 添加质量评估信息到结构化数据中
        structured_question.update({
            'quality_metrics': {
                'quality_score': question_meta.quality_score,
                'relevance_score': question_meta.relevance_score,
                'complexity_score': question_meta.complexity_score,
                'medical_keywords_count': question_meta.medical_keywords_count,
                'word_count': question_meta.word_count,
                'uniqueness_score': question_meta.uniqueness_score
            },
            'validation_info': {
                'is_valid': question_meta.is_valid,
                'rejection_reasons': question_meta.rejection_reasons,
                'content_hash': question_meta.content_hash
            },
            'source_info': {
                'source_paper': question_meta.source_paper,
                'paper_path': str(paper_file.path),
                'generation_timestamp': question_meta.generation_timestamp.isoformat()
            }
        })
        
        return cls(
            question=question_meta.text,
            source_paper=question_meta.source_paper,
            paper_path=str(paper_file.path),
            quality_score=question_meta.quality_score,
            relevance_score=question_meta.relevance_score,
            complexity_score=question_meta.complexity_score,
            medical_keywords_count=question_meta.medical_keywords_count,
            word_count=question_meta.word_count,
            generation_timestamp=question_meta.generation_timestamp.isoformat(),
            metadata={
                'content_hash': question_meta.content_hash,
                'is_valid': question_meta.is_valid,
                'rejection_reasons': question_meta.rejection_reasons,
                'uniqueness_score': question_meta.uniqueness_score
            },
            structured_question=structured_question
        )


@dataclass
class OutputStats:
    """输出统计信息"""
    total_files_processed: int = 0
    successful_outputs: int = 0
    failed_outputs: int = 0
    total_questions_generated: int = 0
    total_output_size_bytes: int = 0
    processing_start_time: Optional[datetime] = None
    processing_end_time: Optional[datetime] = None
    
    @property
    def success_rate(self) -> float:
        """成功率"""
        total_processed = self.successful_outputs + self.failed_outputs
        if total_processed == 0:
            return 0.0
        return self.successful_outputs / total_processed
    
    @property
    def average_questions_per_file(self) -> float:
        """每个文件平均问题数"""
        if self.successful_outputs == 0:
            return 0.0
        return self.total_questions_generated / self.successful_outputs
    
    @property
    def total_processing_time(self) -> Optional[float]:
        """总处理时间（秒）"""
        if not self.processing_start_time or not self.processing_end_time:
            return None
        return (self.processing_end_time - self.processing_start_time).total_seconds()


class JSONLWriter:
    """JSONL文件写入器"""
    
    def __init__(self, output_dir: Path):
        self.output_dir = Path(output_dir)
        self.file_name_sanitizer = FileNameSanitizer()
        
        # 创建输出目录
        self.output_dir.mkdir(parents=True, exist_ok=True)
    
    async def write_questions(self, paper_file: PaperFile, questions: List[QuestionMeta]) -> Dict[str, Any]:
        """为单个论文写入问题到JSONL文件"""
        if not questions:
            logger.warning(f"论文 {paper_file.name} 没有有效问题，跳过输出")
            return {
                'success': False,
                'file_path': None,
                'question_count': 0,
                'file_size': 0,
                'error': 'No valid questions'
            }
        
        try:
            # 生成输出文件名
            output_filename = self._generate_output_filename(paper_file)
            output_path = self.output_dir / output_filename
            
            # 创建输出记录
            records = [
                OutputRecord.from_question_meta(question, paper_file)
                for question in questions
            ]
            
            # 异步写入JSONL文件 - 使用微调优化格式
            async with aiofiles.open(output_path, 'w', encoding='utf-8') as f:
                for record in records:
                    # 为模型微调优化的输出格式
                    finetune_record = self._create_finetune_record(record)
                    json_line = json.dumps(finetune_record, ensure_ascii=False, separators=(',', ':'))
                    await f.write(json_line + '\n')
            
            # 获取文件大小
            file_size = output_path.stat().st_size
            
            logger.info(f"成功为论文 {paper_file.name} 生成 {len(questions)} 个问题到 {output_filename}")
            
            return {
                'success': True,
                'file_path': str(output_path),
                'question_count': len(questions),
                'file_size': file_size,
                'error': None
            }
            
        except Exception as e:
            logger.error(f"为论文 {paper_file.name} 写入输出文件失败: {e}")
            return {
                'success': False,
                'file_path': None,
                'question_count': len(questions),
                'file_size': 0,
                'error': str(e)
            }
    
    def _generate_output_filename(self, paper_file: PaperFile) -> str:
        """生成输出文件名"""
        # 使用已清理的文件名，添加时间戳避免冲突
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        base_name = paper_file.sanitized_name
        
        # 确保文件名不会过长
        max_base_length = 200 - len(timestamp) - len("_questions.jsonl") - 1
        if len(base_name) > max_base_length:
            base_name = base_name[:max_base_length]
        
        return f"{base_name}_{timestamp}_questions.jsonl"
    
    def _create_finetune_record(self, record: OutputRecord) -> Dict[str, Any]:
        """创建适合模型微调的记录格式；向下游 generate_alpaca.py 透出 id/doc_name"""
        # 提取结构化问题数据
        structured_data = record.structured_question
        
        # 优先从 structured_data 获取 id/doc_name；兼容从 source_info 推断 doc_name
        _sid = structured_data.get('id')
        _doc = structured_data.get('doc_name') or (
            structured_data.get('source_info', {}).get('source_paper')
        )
        
        # 构建微调格式记录
        finetune_record = {
            # 下游兼容字段（最小必需）
            'id': _sid,
            'doc_name': _doc,
            
            # 核心问题数据
            'question': structured_data.get('question', record.question),
            'key_concepts': structured_data.get('key_concepts', []),
            'analysis_type': structured_data.get('analysis_type', 'general'),
            'importance': structured_data.get('importance', 'medium'),
            'source_context': structured_data.get('source_context', ''),
            
            # 质量和来源信息
            'quality_metrics': structured_data.get('quality_metrics', {}),
            'source_info': structured_data.get('source_info', {}),
            
            # 验证信息（可选，用于调试）
            'validation_info': structured_data.get('validation_info', {}),
            
            # 元数据
            'metadata': {
                'format_version': '2.0',
                'optimized_for': 'model_finetuning',
                'generation_method': 'llm_structured_extraction'
            }
        }
        
        return finetune_record
    
    async def write_batch_summary(self, output_stats: OutputStats, validation_stats: Dict[str, Any]) -> str:
        """写入批处理摘要"""
        summary_filename = f"batch_summary_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        summary_path = self.output_dir / summary_filename
        
        summary_data = {
            'processing_summary': {
                'start_time': output_stats.processing_start_time.isoformat() if output_stats.processing_start_time else None,
                'end_time': output_stats.processing_end_time.isoformat() if output_stats.processing_end_time else None,
                'total_processing_time_seconds': output_stats.total_processing_time,
                'files_processed': output_stats.total_files_processed,
                'successful_outputs': output_stats.successful_outputs,
                'failed_outputs': output_stats.failed_outputs,
                'success_rate': output_stats.success_rate,
                'total_questions_generated': output_stats.total_questions_generated,
                'average_questions_per_file': output_stats.average_questions_per_file,
                'total_output_size_mb': output_stats.total_output_size_bytes / (1024 * 1024)
            },
            'validation_summary': validation_stats,
            'generation_metadata': {
                'output_directory': str(self.output_dir),
                'summary_generation_time': datetime.now().isoformat(),
                'file_naming_convention': 'paper_name_timestamp_questions.jsonl'
            }
        }
        
        try:
            async with aiofiles.open(summary_path, 'w', encoding='utf-8') as f:
                json_content = json.dumps(summary_data, ensure_ascii=False, indent=2)
                await f.write(json_content)
            
            logger.info(f"批处理摘要已保存到: {summary_path}")
            return str(summary_path)
            
        except Exception as e:
            logger.error(f"写入批处理摘要失败: {e}")
            return ""


class OutputValidator:
    """输出文件验证器"""
    
    @staticmethod
    async def validate_jsonl_file(file_path: Path) -> Dict[str, Any]:
        """验证JSONL文件格式和内容"""
        validation_result = {
            'is_valid': True,
            'line_count': 0,
            'valid_lines': 0,
            'invalid_lines': 0,
            'errors': [],
            'file_size': 0
        }
        
        try:
            # 检查文件是否存在
            if not file_path.exists():
                validation_result['is_valid'] = False
                validation_result['errors'].append('File does not exist')
                return validation_result
            
            # 获取文件大小
            validation_result['file_size'] = file_path.stat().st_size
            
            # 异步逐行验证JSONL内容
            async with aiofiles.open(file_path, 'r', encoding='utf-8') as f:
                line_num = 0
                async for line in f:
                    line_num += 1
                    validation_result['line_count'] += 1
                    
                    try:
                        # 解析JSON
                        data = json.loads(line.strip())
                        
                        # 验证必需字段 - 更新为结构化格式
                        required_fields = ['question', 'quality_metrics', 'source_info']
                        missing_fields = [field for field in required_fields if field not in data]
                        
                        # 验证嵌套字段
                        if 'quality_metrics' in data:
                            quality_required = ['quality_score', 'relevance_score']
                            quality_missing = [f for f in quality_required if f not in data['quality_metrics']]
                            if quality_missing:
                                missing_fields.extend([f'quality_metrics.{f}' for f in quality_missing])
                        
                        if 'source_info' in data:
                            source_required = ['source_paper']
                            source_missing = [f for f in source_required if f not in data['source_info']]
                            if source_missing:
                                missing_fields.extend([f'source_info.{f}' for f in source_missing])
                        
                        if missing_fields:
                            validation_result['invalid_lines'] += 1
                            validation_result['errors'].append(f'Line {line_num}: Missing fields {missing_fields}')
                        else:
                            validation_result['valid_lines'] += 1
                            
                    except json.JSONDecodeError as e:
                        validation_result['invalid_lines'] += 1
                        validation_result['errors'].append(f'Line {line_num}: Invalid JSON - {str(e)}')
                    except Exception as e:
                        validation_result['invalid_lines'] += 1
                        validation_result['errors'].append(f'Line {line_num}: Validation error - {str(e)}')
            
            # 判断整体有效性
            if validation_result['invalid_lines'] > 0:
                validation_result['is_valid'] = False
            
        except Exception as e:
            validation_result['is_valid'] = False
            validation_result['errors'].append(f'File validation error: {str(e)}')
        
        return validation_result


class OutputManager:
    """输出管理器 - 统一管理输出相关功能"""
    
    def __init__(self, output_dir: str = "output", validate_output: bool = True):
        self.output_dir = Path(output_dir)
        self.validate_output = validate_output
        self.jsonl_writer = JSONLWriter(self.output_dir)
        self.output_validator = OutputValidator()
        self.stats = OutputStats()
        
        # 创建输出目录
        self.output_dir.mkdir(parents=True, exist_ok=True)
        
        logger.info(f"输出管理器初始化完成，输出目录: {self.output_dir}")
    
    async def save_paper_questions(self, paper_file: PaperFile, questions: List[QuestionMeta]) -> Optional[str]:
        """
        保存单个论文的问题。
        成功则返回文件路径，失败则返回 None。
        """
        self.stats.total_files_processed += 1
        
        try:
            write_result = await self.jsonl_writer.write_questions(paper_file, questions)
            
            if write_result['success'] and write_result['file_path']:
                self.stats.successful_outputs += 1
                self.stats.total_questions_generated += write_result['question_count']
                self.stats.total_output_size_bytes += write_result['file_size']
                
                if self.validate_output:
                    validation_result = await self.output_validator.validate_jsonl_file(Path(write_result['file_path']))
                    if not validation_result['is_valid']:
                        logger.warning(f"输出文件验证失败: {write_result['file_path']}")
                        for error in validation_result['errors'][:5]:
                            logger.warning(f"  - {error}")
                
                return write_result['file_path']
            else:
                self.stats.failed_outputs += 1
                return None
                
        except Exception as e:
            logger.error(f"保存论文 '{paper_file.name}' 的问题时发生异常: {e}")
            self.stats.failed_outputs += 1
            return None
    
    async def finalize_output(self, validation_stats: Dict[str, Any]) -> str:
        """完成输出处理，生成摘要"""
        self.stats.processing_end_time = datetime.now()
        
        # 异步生成批处理摘要
        summary_path = await self.jsonl_writer.write_batch_summary(self.stats, validation_stats)
        
        # 记录最终统计
        logger.info("=" * 60)
        logger.info("输出处理完成统计:")
        logger.info(f"处理文件总数: {self.stats.total_files_processed}")
        logger.info(f"成功输出: {self.stats.successful_outputs}")
        logger.info(f"失败输出: {self.stats.failed_outputs}")
        logger.info(f"成功率: {self.stats.success_rate:.2%}")
        logger.info(f"生成问题总数: {self.stats.total_questions_generated}")
        logger.info(f"平均每文件问题数: {self.stats.average_questions_per_file:.1f}")
        logger.info(f"输出文件总大小: {self.stats.total_output_size_bytes / (1024 * 1024):.2f} MB")
        
        if self.stats.total_processing_time:
            logger.info(f"总处理时间: {self.stats.total_processing_time:.1f} 秒")
        
        logger.info(f"输出目录: {self.output_dir}")
        if summary_path:
            logger.info(f"处理摘要: {summary_path}")
        logger.info("=" * 60)
        
        return summary_path
    
    def start_processing(self):
        """开始处理计时"""
        self.stats.processing_start_time = datetime.now()
        logger.info("开始输出处理")
    
    def get_stats(self) -> OutputStats:
        """获取输出统计信息"""
        return self.stats
    
    def get_output_directory(self) -> Path:
        """获取输出目录路径"""
        return self.output_dir
    
    async def cleanup_failed_outputs(self):
        """清理失败的输出文件"""
        try:
            # 查找可能的部分写入文件
            pattern = "*.jsonl"
            jsonl_files = list(self.output_dir.glob(pattern))
            
            cleaned_count = 0
            for file_path in jsonl_files:
                try:
                    # 异步验证文件完整性
                    validation_result = await self.output_validator.validate_jsonl_file(file_path)
                    
                    # 如果文件无效且大小很小，可能是部分写入
                    if not validation_result['is_valid'] and validation_result['file_size'] < 1024:
                        file_path.unlink()  # 删除文件
                        cleaned_count += 1
                        logger.info(f"清理了无效输出文件: {file_path}")
                        
                except Exception as e:
                    logger.error(f"清理文件 {file_path} 时出错: {e}")
            
            if cleaned_count > 0:
                logger.info(f"清理了 {cleaned_count} 个无效输出文件")
            
        except Exception as e:
            logger.error(f"清理失败输出文件时出错: {e}")
    
    def create_backup(self, backup_dir: Optional[str] = None) -> str:
        """创建输出目录备份"""
        if backup_dir is None:
            backup_dir = f"{self.output_dir}_backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        
        backup_path = Path(backup_dir)
        
        try:
            # 复制整个输出目录
            shutil.copytree(self.output_dir, backup_path)
            logger.info(f"输出目录备份完成: {backup_path}")
            return str(backup_path)
            
        except Exception as e:
            logger.error(f"创建备份失败: {e}")
            return ""