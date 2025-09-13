"""
PBMC问题生成器主应用
医学论文问题生成工具，专注于PBMC和免疫细胞研究
"""
import os
import sys
import signal
import asyncio
from pathlib import Path
from typing import Optional, List, Dict, Any
from dataclasses import asdict
import click
from loguru import logger

# 导入所有组件
from .config import AppConfig, load_config, validate_quantity_control_config
from .file_processor import FileProcessor, PaperFile
from .api_client import APIClientFactory
from .prompt_template import PromptManager
from .task_manager import TaskManager
from .question_validator import QuestionValidator
from .output_manager import OutputManager
from .enhanced_question_generator import EnhancedQuestionGenerator, BatchGenerationConfig
from .quantity_controller import StrictQuantityController
from .logger_config import LoggerManager, LogConfig, initialize_logging, setup_monitoring, cleanup_monitoring


class PBMCQuestionGenerator:
    """PBMC问题生成器主类"""
    
    def __init__(self, config: AppConfig, question_lang: str = 'en', think_lang: str = 'en', output_lang: str = 'en'):
        self.config = config
        # 语言代码标准化
        self.question_lang = self._normalize_lang(question_lang)
        self.think_lang = self._normalize_lang(think_lang)
        self.output_lang = self._normalize_lang(output_lang)
        self.logger_manager: Optional[LoggerManager] = None
        self.file_processor: Optional[FileProcessor] = None
        self.api_client = None
        self.prompt_manager: Optional[PromptManager] = None
        self.task_manager: Optional[TaskManager] = None
        self.question_validator: Optional[QuestionValidator] = None
        self.output_manager: Optional[OutputManager] = None
        self.enhanced_question_generator: Optional[EnhancedQuestionGenerator] = None
        self.quantity_controller: Optional[StrictQuantityController] = None
        self.generated_question_files: List[str] = []  # 新增：用于存储生成的问题文件路径
        self._shutdown_requested = False
    
    def _sanitize_config_for_logging(self) -> Dict[str, Any]:
        """脱敏配置用于日志输出，屏蔽所有可能的密钥字段"""
        cfg = asdict(self.config)

        def _mask(obj):
            if isinstance(obj, dict):
                masked = {}
                for k, v in obj.items():
                    key_lower = str(k).lower()
                    if key_lower in ("api_key", "authorization", "auth", "token", "access_token", "secret") and isinstance(v, str):
                        masked[k] = f"{v[:4]}***{v[-4:]}" if len(v) > 8 else "****"
                    else:
                        masked[k] = _mask(v)
                return masked
            if isinstance(obj, list):
                return [_mask(x) for x in obj]
            return obj

        return _mask(cfg)
    
    def _normalize_lang(self, lang: str) -> str:
        """标准化语言代码"""
        if not lang:
            return 'en'
        lang = lang.lower()
        if lang.startswith('zh'):
            return 'zh'
        elif lang.startswith('en'):
            return 'en'
        elif lang == 'bi' or lang == 'bilingual':
            return 'bi'
        else:
            return 'en'  # 默认英文
        
    async def initialize(self):
        """初始化所有组件"""
        try:
            # 初始化日志系统
            log_config = LogConfig(
                log_level=self.config.log_level,
                log_file=f"logs/pbmc_generator_{self.config.get_timestamp()}.log",
                enable_console_output=True,
                enable_json_logs=True
            )
            self.logger_manager = initialize_logging(log_config)
            
            logger.info("开始初始化PBMC问题生成器")
            # 仅输出脱敏后的配置信息，避免泄露API密钥
            logger.info(f"配置信息: {self._sanitize_config_for_logging()}")
            logger.info(f"[DEBUG] 语言参数设置: question_lang={self.question_lang}, think_lang={self.think_lang}, output_lang={self.output_lang}")
            
            # 启动监控系统
            setup_monitoring()
            
            # 验证数量控制配置
            validate_quantity_control_config(self.config)
            
            # 初始化文件处理器 (暂时使用占位符，将在process_papers中重新创建)
            self.file_processor = None
            
            # 初始化API客户端 - 根据默认提供商获取配置
            available_providers = {
                "openrouter": self.config.openrouter,
                "siliconflow": self.config.siliconflow,
                "gemini": self.config.gemini
            }
            
            provider_config = available_providers.get(self.config.default_provider)
            if not provider_config:
                raise ValueError(f"默认API提供商 '{self.config.default_provider}' 未配置")
            
            # 验证API提供商可用性（生产模式 - 跳过网络验证）
            logger.info(f"检查API提供商 '{self.config.default_provider}' 的配置...")
            
            # 生产模式：仅检查API密钥格式，跳过网络验证以确保快速启动
            if (provider_config.api_key and 
                len(provider_config.api_key.strip()) > 10 and 
                not provider_config.api_key.startswith('<') and 
                not provider_config.api_key.startswith('your-') and
                not provider_config.api_key.startswith('sk-xxx')):
                
                logger.info(f"✅ API提供商 '{self.config.default_provider}' 密钥格式有效，跳过网络验证")
                is_available = True
            else:
                logger.warning(f"⚠️ API提供商 '{self.config.default_provider}' 密钥格式无效，寻找备选方案")
                is_available = False
            
            if not is_available:
                logger.warning(f"寻找备选API提供商...")
                from .config import get_fallback_provider_config
                
                # 尝试获取备选提供商（也使用相同的宽松检查）
                available_providers = {
                    "openrouter": self.config.openrouter,
                    "siliconflow": self.config.siliconflow,
                    "gemini": self.config.gemini
                }
                
                fallback_found = False
                for provider_name, fallback_config in available_providers.items():
                    if (provider_name != self.config.default_provider and 
                        fallback_config and
                        fallback_config.api_key and 
                        len(fallback_config.api_key.strip()) > 10 and 
                        not fallback_config.api_key.startswith('<') and 
                        not fallback_config.api_key.startswith('your-')):
                        
                        logger.info(f"✅ 使用备选提供商: {provider_name}")
                        provider_config = fallback_config
                        self.config.default_provider = provider_name
                        fallback_found = True
                        break
                
                if not fallback_found:
                    logger.warning(f"⚠️ 未找到有效备选提供商，但将继续使用原始配置尝试")
            else:
                logger.info(f"✅ API提供商 '{self.config.default_provider}' 配置验证通过")
            
            self.api_client = APIClientFactory.create_client(provider_config)
            # 初始化API客户端会话
            await self.api_client.initialize()
            
            # 初始化提示管理器
            self.prompt_manager = PromptManager(
                questions_per_paper=self.config.questions_per_paper, 
                language=self.question_lang
            )
            
            # 初始化任务管理器
            self.task_manager = TaskManager(
                max_concurrent=self.config.max_concurrent_requests,
                max_retries=self.config.max_retries,
                report_interval=self.config.retry_delay
            )
            
            # 初始化问题验证器
            self.question_validator = QuestionValidator(
                api_client=self.api_client if self.config.enable_ai_quality_validation else None,
                enable_ai_validation=self.config.enable_ai_quality_validation
            )
            
            # 初始化输出管理器
            self.output_manager = OutputManager(
                output_dir=self.config.output_directory,
                validate_output=True
            )
            
            # 初始化严格数量控制器
            self.quantity_controller = StrictQuantityController(self.config)
            
            # 初始化增强问题生成器（传入配置以支持严格数量控制）
            self.enhanced_question_generator = EnhancedQuestionGenerator(
                api_client=self.api_client,
                validator=self.question_validator,
                app_config=self.config
            )
            
            logger.info("所有组件初始化完成")
            
        except Exception as e:
            logger.error(f"初始化失败: {e}")
            raise
    
    async def process_papers(self, input_directory: str) -> Dict[str, Any]:
        """处理所有论文文件"""
        results = {
            "total_papers": 0,
            "processed_papers": 0,
            "failed_papers": 0,
            "generated_questions": 0,
            "processing_time": 0.0,
            "failed_files": []
        }
        
        try:
            with self.logger_manager.create_timer("处理所有论文", log_result=True):
                # 创建针对特定目录的文件处理器
                if not self.file_processor or self.file_processor.input_folder != Path(input_directory):
                    self.file_processor = FileProcessor(
                        input_folder=input_directory,
                        max_name_length=self.config.max_filename_length,
                        think_lang=self.think_lang,
                        output_lang=self.output_lang
                    )
                
                # 扫描输入目录
                logger.info(f"开始扫描目录: {input_directory}")
                paths = self.file_processor.scan()
                papers = [
                    PaperFile(
                        path=p,
                        name=p.name,
                        original_name=p.name,
                        sanitized_name=self.file_processor.name_sanitizer.sanitize(p.name)
                    ) for p in paths
                ]
                results["total_papers"] = len(papers)
                
                if not papers:
                    logger.warning(f"在目录 {input_directory} 中未找到任何论文文件")
                    return results
                
                logger.info(f"找到 {len(papers)} 个论文文件")
                
                # 添加论文到任务队列
                await self.task_manager.add_papers(papers)
                
                # 使用TaskManager处理所有论文
                stats = await self.task_manager.process_tasks(self._process_single_paper)
                
                # 统计结果
                task_results = self.task_manager.get_results()
                
                results["processed_papers"] = stats.completed_tasks
                results["failed_papers"] = stats.failed_tasks
                
                # 计算生成的问题总数和失败文件列表
                for task_id, task_result in task_results.items():
                    if task_result.status.value == "completed":
                        question_count = len(task_result.questions)
                        results["generated_questions"] += question_count
                        logger.debug(f"统计任务 {task_id} - 状态: {task_result.status.value}, 问题数: {question_count}")
                    elif task_result.status.value == "failed":
                        results["failed_files"].append({
                            "file": task_result.paper_file.name,
                            "error": task_result.error_message or "unknown error"
                        })
                        logger.debug(f"统计任务 {task_id} - 状态: {task_result.status.value}, 失败原因: {task_result.error_message}")
                
                logger.info(f"最终统计 - 总任务数: {len(task_results)}, 生成问题总数: {results['generated_questions']}")
                
                logger.info(f"处理完成 - 成功: {results['processed_papers']}, 失败: {results['failed_papers']}")
                
        except Exception as e:
            logger.error(f"处理论文时发生错误: {e}")
            raise
        
        return results
    
    async def _process_single_paper(self, paper) -> List[Dict[str, Any]]:
        """处理单个论文文件，返回生成的问题列表"""
        try:
            logger.debug(f"开始处理论文: {paper.name}")
            
            # 读取文件内容
            try:
                content = paper.path.read_text(encoding="utf-8")
            except Exception as e:
                logger.warning(f"读取文件内容失败: {paper.name}, error: {e}")
                return []

            if not content:
                logger.warning(f"文件内容为空: {paper.name}")
                return []
            
            # 验证内容相关性
            if not self.prompt_manager.is_content_relevant(content):
                logger.warning(f"论文内容与PBMC/免疫细胞研究不相关: {paper.name}")
                return []
            
            # 生成问题
            questions = await self._generate_questions_for_paper(content, paper.name)
            
            if not questions:
                logger.warning(f"未能生成任何问题: {paper.name}")
                return []
            
            # 检查questions是否已经是QuestionMeta对象（来自增强管道）
            if questions and hasattr(questions[0], 'text') and hasattr(questions[0], 'quality_score'):
                # 已经是验证过的QuestionMeta对象，直接使用
                validated_questions = questions
                logger.info(f"使用增强管道预验证的问题: {len(validated_questions)} 个")
            else:
                # 传统的结构化字典对象，需要验证
                validated_questions = await self.question_validator.validate_questions(questions, paper.name)
            
            if not validated_questions:
                logger.warning(f"所有问题都被过滤掉了: {paper.name}")
                return []
            
            # 保存结果，并获取生成的文件路径
            generated_file_path = await self.output_manager.save_paper_questions(paper, validated_questions)

            if generated_file_path:
                self.generated_question_files.append(generated_file_path)
                logger.info(f"成功处理论文 {paper.name}, 生成 {len(validated_questions)} 个问题到 {generated_file_path}")
            else:
                logger.warning(f"未能为论文 {paper.name} 保存问题文件")

            logger.info(f"成功处理论文 {paper.name}, 生成 {len(validated_questions)} 个问题")
            
            # 返回结构化问题数据，与TaskResult.questions兼容
            formatted_questions = []
            for question in validated_questions:
                # 处理QuestionMeta对象（来自增强管道）
                if hasattr(question, 'text') and hasattr(question, 'structured_data'):
                    if question.structured_data:
                        formatted_questions.append(question.structured_data)
                    else:
                        # 兼容性处理：从QuestionMeta构造字典
                        formatted_questions.append({
                            "question": question.text,
                            "quality_score": getattr(question, 'quality_score', 0.0),
                            "relevance_score": getattr(question, 'relevance_score', 0.0)
                        })
                # 处理传统的结构化字典对象
                elif isinstance(question, dict):
                    formatted_questions.append(question)
                else:
                    # 最终兜底：QuestionMeta对象转换
                    formatted_questions.append({
                        "question": getattr(question, 'text', str(question)),
                        "quality_score": getattr(question, 'quality_score', 0.0),
                        "relevance_score": getattr(question, 'relevance_score', 0.0)
                    })
            
            logger.debug(f"论文 {paper.name} 返回格式化问题数: {len(formatted_questions)}")
            return formatted_questions
            
        except Exception as e:
            logger.error(f"处理论文 {paper.name} 时发生错误: {e}")
            raise  # 让TaskManager处理异常和重试逻辑
    
    async def _generate_questions_for_paper(self, content: str, filename: str) -> List[Dict[str, Any]]:
        """为单篇论文生成结构化问题对象（使用增强管道）"""
        try:
            # 创建批次生成配置
            batch_config = BatchGenerationConfig.from_app_config(
                self.config, 
                target_count=self.config.questions_per_paper
            )
            
            # 使用增强管道生成问题
            if self.enhanced_question_generator:
                logger.info(f"📝 使用增强管道处理论文: {filename}")
                final_questions, pipeline_stats = await self.enhanced_question_generator.generate_questions_with_enhanced_pipeline(
                    content, filename, batch_config
                )
                
                # 增强管道已完成验证，直接返回QuestionMeta对象，跳过重复验证
                logger.info(f"🎯 增强管道处理完成 - 论文: {filename}, 生成问题数: {len(final_questions)}")
                return final_questions  # 返回QuestionMeta对象列表
            
            # 备用：使用原有逻辑（如果增强生成器不可用）
            logger.warning(f"增强问题生成器不可用，使用备用逻辑处理: {filename}")
            return await self._fallback_generate_questions(content, filename)
            
        except Exception as e:
            logger.error(f"论文 {filename} 问题生成失败: {type(e).__name__}: {e}")
            # 尝试备用逻辑
            try:
                logger.info(f"尝试备用问题生成逻辑: {filename}")
                return await self._fallback_generate_questions(content, filename)
            except Exception as fallback_error:
                logger.error(f"备用逻辑也失败了: {fallback_error}")
                return []
    
    async def _fallback_generate_questions(self, content: str, filename: str) -> List[Dict[str, Any]]:
        """备用的问题生成逻辑（原有实现）"""
        # 检查是否启用文本分块
        if not self.config.enable_chunking:
            # 不分块，整体处理
            logger.debug(f"文本分块已禁用，对 {filename} 进行整体处理")
            return await self._generate_questions_for_short_paper(content, filename, self.think_lang, self.output_lang)
        
        # 根据配置的分块大小决定生成策略
        content_length = len(content)
        chunk_size = self.config.chunk_size
        
        if content_length > chunk_size:  # 长论文，分段处理
            logger.debug(f"论文 {filename} 内容长度 {content_length} 超过分块大小 {chunk_size}，采用分段处理")
            return await self._generate_questions_for_long_paper(content, filename, self.think_lang, self.output_lang)
        else:  # 短论文，整体处理
            logger.debug(f"论文 {filename} 内容长度 {content_length} 在分块大小内，采用整体处理")
            return await self._generate_questions_for_short_paper(content, filename, self.think_lang, self.output_lang)
    
    async def _generate_questions_for_short_paper(self, content: str, filename: str, think_lang: str, output_lang: str) -> List[Dict[str, Any]]:
        """为短论文生成结构化问题对象"""
        prompt = self.prompt_manager.create_question_generation_prompt(content)
        
        with self.logger_manager.create_timer(f"API调用-{filename}", log_result=False):
            response = await self.api_client.generate_questions(
                prompt,
                think_lang=think_lang,
                output_lang=output_lang
            )
            
        if response.success and response.questions:
            logger.debug(f"成功为 {filename} 生成 {len(response.questions)} 个结构化问题对象")
            return response.questions  # 现在返回的是List[Dict[str, Any]]
        else:
            logger.warning(f"API调用失败或未生成问题: {filename}")
            return []
    
    async def _generate_questions_for_long_paper(self, content: str, filename: str, think_lang: str, output_lang: str) -> List[Dict[str, Any]]:
        """为长论文生成结构化问题对象（分段处理）"""
        # 使用配置中的分块大小
        chunk_size = self.config.chunk_size
        chunks = [content[i:i + chunk_size] for i in range(0, len(content), chunk_size)]
        
        logger.info(f"将论文 {filename} 分成 {len(chunks)} 段，每段大小约 {chunk_size} 字符")
        
        all_questions = []
        
        for i, chunk in enumerate(chunks):
            logger.debug(f"处理 {filename} 的第 {i+1}/{len(chunks)} 段")
            
            chunk_questions = await self._generate_questions_for_short_paper(
                chunk, f"{filename}-chunk-{i+1}", think_lang, output_lang
            )
            
            if chunk_questions:
                logger.debug(f"第 {i+1} 段生成了 {len(chunk_questions)} 个问题")
                all_questions.extend(chunk_questions)
            else:
                logger.warning(f"第 {i+1} 段未生成任何问题")
        
        logger.info(f"论文 {filename} 分段处理完成，总共生成 {len(all_questions)} 个问题")
        return all_questions
    
    async def cleanup(self):
        """清理资源"""
        try:
            if self.logger_manager:
                cleanup_monitoring()
            
            if self.api_client:
                await self.api_client.cleanup()
            
            logger.info("资源清理完成")
        except Exception as e:
            logger.error(f"清理资源时发生错误: {e}")
    
    def print_summary(self, results: Dict[str, Any]):
        """打印处理摘要"""
        if self.logger_manager:
            performance_summary = self.logger_manager.get_performance_summary()
            
            print("\n" + "="*60)
            print("处理完成摘要")
            print("="*60)
            print(f"总论文数: {results['total_papers']}")
            print(f"成功处理: {results['processed_papers']}")
            print(f"失败数量: {results['failed_papers']}")
            print(f"生成问题总数: {results['generated_questions']}")
            
            if results['failed_files']:
                print("\n失败文件列表:")
                for failed in results['failed_files']:
                    print(f"  - {failed['file']}: {failed['error']}")
            
            if performance_summary.get('current_metrics'):
                metrics = performance_summary['current_metrics']
                print(f"\n性能统计:")
                print(f"  - 最大CPU使用率: {metrics['cpu_usage_percent']:.1f}%")
                print(f"  - 最大内存使用: {metrics['memory_usage_mb']:.1f}MB")
                print(f"  - 活跃线程数: {metrics['active_threads']}")
            
            print("="*60)


@click.command()
@click.option(
    "--input-dir", "-i",
    required=True,
    type=click.Path(exists=True, file_okay=False, dir_okay=True),
    help="包含txt格式论文的输入目录"
)
@click.option(
    "--output-dir", "-o",
    default="output",
    type=click.Path(file_okay=False, dir_okay=True),
    help="输出目录 (默认: output)"
)
@click.option(
    "--config-file", "-c",
    type=click.Path(exists=True, file_okay=True, dir_okay=False),
    help="配置文件路径 (.env文件)"
)
@click.option(
    "--api-provider",
    type=click.Choice(["openrouter", "siliconflow", "gemini"], case_sensitive=False),
    help="指定API提供商 (覆盖配置文件设置)"
)
@click.option(
    "--max-concurrent", "-j",
    default=10,
    type=click.IntRange(1, 50),
    help="最大并发请求数 (默认: 10)"
)
@click.option(
    "--log-level",
    type=click.Choice(["DEBUG", "INFO", "WARNING", "ERROR"], case_sensitive=False),
    default="INFO",
    help="日志级别 (默认: INFO)"
)
@click.option(
    "--dry-run",
    is_flag=True,
    help="干跑模式，只扫描文件不执行处理"
)
@click.option(
    "--verbose", "-v",
    is_flag=True,
    help="详细输出模式"
)
@click.option(
    "--think-lang",
    type=click.Choice(["en", "zh", "bi"], case_sensitive=False),
    default="en",
    help="思考过程语言 (默认: en)"
)
@click.option(
    "--output-lang",
    type=click.Choice(["en", "zh", "bi"], case_sensitive=False),
    default="en",
    help="输出答案语言 (默认: en)"
)
@click.option(
    "--questions-per-paper", "-q",
    type=click.IntRange(1, 100),
    help="每篇论文生成的问题数量 (默认: 从配置文件读取)"
)
@click.option(
    "--overgeneration-ratio",
    type=click.FloatRange(1.0, 5.0),
    help="超量生成比例，用于质量筛选 (默认: 2.0)"
)
@click.option(
    "--batch-size",
    type=click.IntRange(5, 100),
    help="每批次生成问题数 (默认: 20)"
)
@click.option(
    "--enable-full-text", 
    is_flag=True,
    help="启用全文输入模式 (而非分块模式)"
)
@click.option(
    "--disable-adaptive-quality",
    is_flag=True,
    help="禁用自适应质量阈值"
)
def main(
    input_dir: str,
    output_dir: str,
    config_file: Optional[str],
    api_provider: Optional[str],
    max_concurrent: int,
    log_level: str,
    dry_run: bool,
    verbose: bool,
    think_lang: str,
    output_lang: str,
    questions_per_paper: Optional[int],
    overgeneration_ratio: Optional[float],
    batch_size: Optional[int],
    enable_full_text: bool,
    disable_adaptive_quality: bool
):
    """
    PBMC问题生成器 - 从医学论文生成训练问题
    
    这个工具处理txt格式的医学论文文件，专注于PBMC和免疫细胞研究，
    生成高质量的问题用于训练医学语言模型。
    
    示例:
        python -m src.main -i ./papers -o ./questions
        python -m src.main -i ./papers --api-provider openrouter -j 5
        python -m src.main -i ./papers --config-file .env.local --verbose
    """
    
    async def async_main():
        generator = None
        try:
            # 加载配置
            config = load_config(config_file)
            
            # 应用命令行覆盖设置
            if api_provider:
                config.default_provider = api_provider.lower()
            
            config.output_directory = output_dir
            # 只有用户显式指定时才覆盖配置文件中的值
            if max_concurrent != 10:  # 10是命令行参数的默认值
                config.max_concurrent_requests = max_concurrent
            config.log_level = log_level.upper()
            
            # 应用新的增强配置参数
            if questions_per_paper is not None:
                config.questions_per_paper = questions_per_paper
            if overgeneration_ratio is not None:
                config.overgeneration_ratio = overgeneration_ratio  
            if batch_size is not None:
                config.batch_size = batch_size
            if enable_full_text:
                config.use_full_text_input = True
            if disable_adaptive_quality:
                config.enable_adaptive_threshold = False
            
            if verbose:
                config.log_level = "DEBUG"
                logger.info(f"🔧 增强配置应用:")
                logger.info(f"   - 问题数/论文: {config.questions_per_paper}")
                logger.info(f"   - 超量生成比例: {config.overgeneration_ratio}")
                logger.info(f"   - 批次大小: {config.batch_size}")
                logger.info(f"   - 全文输入: {config.use_full_text_input}")
                logger.info(f"   - 自适应阈值: {config.enable_adaptive_threshold}")
            
            # 创建输出目录
            Path(output_dir).mkdir(parents=True, exist_ok=True)
            
            # 初始化生成器
            generator = PBMCQuestionGenerator(config, think_lang=think_lang, output_lang=output_lang)
            await generator.initialize()
            
            if dry_run:
                # 干跑模式：只扫描不处理
                logger.info("干跑模式：扫描输入目录")
                # 创建针对特定目录的文件处理器用于扫描
                generator.file_processor = FileProcessor(
                    input_folder=input_dir,
                    max_name_length=generator.config.max_filename_length,
                    think_lang=think_lang,
                    output_lang=output_lang
                )
                paths = generator.file_processor.scan()
                papers = [PaperFile(path=p, name=p.name) for p in paths]
                
                print(f"\n找到 {len(papers)} 个论文文件:")
                for paper in papers:
                    print(f"  - {paper.name}")
                    
                logger.info("干跑模式完成")
                return
            
            # 正常处理模式
            logger.info("开始处理论文文件")
            results = await generator.process_papers(input_dir)
            
            # 打印摘要
            generator.print_summary(results)
            
            # 如果有失败的文件，返回非零退出码
            if results["failed_papers"] > 0:
                sys.exit(1)
                
        except KeyboardInterrupt:
            logger.warning("🔸 检测到Ctrl+C中断信号")
            logger.warning("🔸 开始优雅关闭应用程序...")
            if generator:
                generator._shutdown_requested = True
                try:
                    logger.warning("🔸 等待任务管理器关闭...")
                    if generator.task_manager:
                        generator.task_manager.shutdown()
                    logger.warning("🔸 任务管理器已关闭")
                except Exception as e:
                    logger.error(f"🔸 关闭任务管理器时出错: {e}")
            sys.exit(130)
        except Exception as e:
            logger.error(f"处理过程中发生错误: {e}")
            sys.exit(1)
        finally:
            if generator:
                await generator.cleanup()
    
    # 运行异步主函数
    asyncio.run(async_main())


if __name__ == "__main__":
    main()
