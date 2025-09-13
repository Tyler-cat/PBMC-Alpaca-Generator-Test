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
from .config import AppConfig, load_config
from .file_processor import FileProcessor
from .api_client import APIClientFactory
from .prompt_template import PromptManager
from .task_manager import TaskManager
from .question_validator import QuestionValidator
from .output_manager import OutputManager
from .logger_config import LoggerManager, LogConfig, initialize_logging, setup_monitoring, cleanup_monitoring


class PBMCQuestionGenerator:
    """PBMC问题生成器主类"""
    
    def __init__(self, config: AppConfig):
        self.config = config
        self.logger_manager: Optional[LoggerManager] = None
        self.file_processor: Optional[FileProcessor] = None
        self.api_client = None
        self.prompt_manager: Optional[PromptManager] = None
        self.task_manager: Optional[TaskManager] = None
        self.question_validator: Optional[QuestionValidator] = None
        self.output_manager: Optional[OutputManager] = None
        self._shutdown_requested = False
        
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
            logger.info(f"配置信息: {asdict(self.config)}")
            
            # 启动监控系统
            setup_monitoring()
            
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
            
            # 验证API提供商可用性
            logger.info(f"验证API提供商 '{self.config.default_provider}' 的可用性...")
            from .config import validate_api_provider_availability, get_fallback_provider_config
            
            is_available = validate_api_provider_availability(provider_config)
            if not is_available:
                logger.warning(f"默认提供商 '{self.config.default_provider}' 不可用，尝试寻找备选方案")
                
                # 尝试获取备选提供商
                fallback_config = get_fallback_provider_config(available_providers, self.config.default_provider)
                
                if fallback_config:
                    logger.info(f"使用备选提供商: {fallback_config.name}")
                    provider_config = fallback_config
                    # 更新当前使用的提供商
                    self.config.default_provider = fallback_config.name
                else:
                    raise ValueError(f"无可用的API提供商，请检查配置和网络连接")
            else:
                logger.info(f"API提供商 '{self.config.default_provider}' 验证成功")
            
            self.api_client = APIClientFactory.create_client(provider_config)
            # 初始化API客户端会话
            await self.api_client.initialize()
            
            # 初始化提示管理器
            self.prompt_manager = PromptManager(questions_per_paper=self.config.questions_per_paper)
            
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
                        max_filename_length=self.config.max_filename_length
                    )
                
                # 扫描输入目录
                logger.info(f"开始扫描目录: {input_directory}")
                papers = await self.file_processor.scan_papers()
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
                            "file": task_result.paper_file.original_filename,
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
            logger.debug(f"开始处理论文: {paper.original_filename}")
            
            # 读取文件内容
            read_success = await self.file_processor.read_paper_content(paper)
            if not read_success or not paper.content:
                logger.warning(f"读取文件内容失败或内容为空: {paper.original_filename}")
                return []
            
            # 验证内容相关性
            if not self.prompt_manager.is_content_relevant(paper.content):
                logger.warning(f"论文内容与PBMC/免疫细胞研究不相关: {paper.original_filename}")
                return []
            
            # 生成问题
            questions = await self._generate_questions_for_paper(paper.content, paper.original_filename)
            
            if not questions:
                logger.warning(f"未能生成任何问题: {paper.original_filename}")
                return []
            
            # 验证和去重 - questions现在是结构化对象
            validated_questions = await self.question_validator.validate_questions(questions, paper.original_filename)
            
            if not validated_questions:
                logger.warning(f"所有问题都被过滤掉了: {paper.original_filename}")
                return []
            
            # 保存结果
            await self.output_manager.save_paper_questions(paper, validated_questions)
            
            logger.info(f"成功处理论文 {paper.original_filename}, 生成 {len(validated_questions)} 个问题")
            
            # 返回结构化问题数据，与TaskResult.questions兼容
            formatted_questions = []
            for question_meta in validated_questions:
                # 从QuestionMeta提取结构化数据
                if hasattr(question_meta, 'structured_data') and question_meta.structured_data:
                    formatted_questions.append(question_meta.structured_data)
                else:
                    # 兼容性处理
                    formatted_questions.append({"question": question_meta.text})
            
            logger.debug(f"论文 {paper.original_filename} 返回格式化问题数: {len(formatted_questions)}")
            return formatted_questions
            
        except Exception as e:
            logger.error(f"处理论文 {paper.original_filename} 时发生错误: {e}")
            raise  # 让TaskManager处理异常和重试逻辑
    
    async def _generate_questions_for_paper(self, content: str, filename: str) -> List[Dict[str, Any]]:
        """为单篇论文生成结构化问题对象"""
        try:
            # 检查是否启用文本分块
            if not self.config.enable_chunking:
                # 不分块，整体处理
                logger.debug(f"文本分块已禁用，对 {filename} 进行整体处理")
                return await self._generate_questions_for_short_paper(content, filename)
            
            # 根据配置的分块大小决定生成策略
            content_length = len(content)
            chunk_size = self.config.chunk_size
            
            if content_length > chunk_size:  # 长论文，分段处理
                logger.debug(f"论文 {filename} 内容长度 {content_length} 超过分块大小 {chunk_size}，采用分段处理")
                return await self._generate_questions_for_long_paper(content, filename)
            else:  # 短论文，整体处理
                logger.debug(f"论文 {filename} 内容长度 {content_length} 在分块大小内，采用整体处理")
                return await self._generate_questions_for_short_paper(content, filename)
                
        except Exception as e:
            logger.error(f"为论文 {filename} 生成问题时发生错误: {e}")
            return []
    
    async def _generate_questions_for_short_paper(self, content: str, filename: str) -> List[Dict[str, Any]]:
        """为短论文生成结构化问题对象"""
        prompt = self.prompt_manager.create_question_generation_prompt(content)
        
        with self.logger_manager.create_timer(f"API调用-{filename}", log_result=False):
            response = await self.api_client.generate_questions(prompt)
            
        if response.success and response.questions:
            logger.debug(f"成功为 {filename} 生成 {len(response.questions)} 个结构化问题对象")
            return response.questions  # 现在返回的是List[Dict[str, Any]]
        else:
            logger.warning(f"API调用失败或未生成问题: {filename}")
            return []
    
    async def _generate_questions_for_long_paper(self, content: str, filename: str) -> List[Dict[str, Any]]:
        """为长论文生成结构化问题对象（分段处理）"""
        # 使用配置中的分块大小
        chunk_size = self.config.chunk_size
        chunks = [content[i:i + chunk_size] for i in range(0, len(content), chunk_size)]
        
        logger.info(f"将论文 {filename} 分成 {len(chunks)} 段，每段大小约 {chunk_size} 字符")
        
        all_questions = []
        
        for i, chunk in enumerate(chunks):
            logger.debug(f"处理 {filename} 的第 {i+1}/{len(chunks)} 段")
            
            chunk_questions = await self._generate_questions_for_short_paper(
                chunk, f"{filename}-chunk-{i+1}"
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
def main(
    input_dir: str,
    output_dir: str,
    config_file: Optional[str],
    api_provider: Optional[str],
    max_concurrent: int,
    log_level: str,
    dry_run: bool,
    verbose: bool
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
            
            if verbose:
                config.log_level = "DEBUG"
            
            # 创建输出目录
            Path(output_dir).mkdir(parents=True, exist_ok=True)
            
            # 初始化生成器
            generator = PBMCQuestionGenerator(config)
            await generator.initialize()
            
            if dry_run:
                # 干跑模式：只扫描不处理
                logger.info("干跑模式：扫描输入目录")
                # 创建针对特定目录的文件处理器用于扫描
                generator.file_processor = FileProcessor(
                    input_folder=input_dir,
                    max_filename_length=generator.config.max_filename_length
                )
                papers = await generator.file_processor.scan_papers()
                
                print(f"\n找到 {len(papers)} 个论文文件:")
                for paper in papers:
                    print(f"  - {paper.original_filename}")
                    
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