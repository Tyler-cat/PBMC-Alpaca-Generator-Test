"""
任务管理模块
负责并发控制、任务队列管理和进度跟踪
"""
import asyncio
from asyncio import Queue, Semaphore
from typing import List, Optional, Callable, Any, Dict
from dataclasses import dataclass, field
from datetime import datetime, timedelta
import time
from enum import Enum
from loguru import logger

from .file_processor import PaperFile


class TaskStatus(Enum):
    """任务状态枚举"""
    PENDING = "pending"
    PROCESSING = "processing" 
    COMPLETED = "completed"
    FAILED = "failed"
    RETRYING = "retrying"


@dataclass
class TaskResult:
    """任务结果数据类"""
    paper_file: PaperFile
    status: TaskStatus
    questions: List[Dict[str, Any]] = field(default_factory=list)
    error_message: Optional[str] = None
    processing_time: Optional[float] = None
    retry_count: int = 0
    timestamp: datetime = field(default_factory=datetime.now)


@dataclass 
class TaskStats:
    """任务统计信息"""
    total_tasks: int = 0
    completed_tasks: int = 0
    failed_tasks: int = 0
    processing_tasks: int = 0
    pending_tasks: int = 0
    total_questions_generated: int = 0
    average_processing_time: float = 0.0
    start_time: Optional[datetime] = None
    estimated_completion_time: Optional[datetime] = None
    
    @property
    def completion_rate(self) -> float:
        """完成率"""
        if self.total_tasks == 0:
            return 0.0
        return self.completed_tasks / self.total_tasks
    
    @property
    def success_rate(self) -> float:
        """成功率"""
        completed_total = self.completed_tasks + self.failed_tasks
        if completed_total == 0:
            return 0.0
        return self.completed_tasks / completed_total
    
    def estimate_remaining_time(self) -> Optional[timedelta]:
        """估算剩余时间"""
        if self.average_processing_time == 0 or self.pending_tasks == 0:
            return None
        
        estimated_seconds = self.pending_tasks * self.average_processing_time
        return timedelta(seconds=estimated_seconds)


class ConcurrencyManager:
    """并发管理器"""
    
    def __init__(self, max_concurrent: int = 10):
        self.max_concurrent = max_concurrent
        self.semaphore = Semaphore(max_concurrent)
        self.active_tasks: Dict[str, asyncio.Task] = {}
        self._lock = asyncio.Lock()
    
    async def acquire(self, task_id: str) -> bool:
        """获取并发许可"""
        try:
            await self.semaphore.acquire()
            async with self._lock:
                return True
        except Exception as e:
            logger.error(f"获取并发许可失败: {e}")
            return False
    
    def release(self, task_id: str):
        """释放并发许可"""
        try:
            self.semaphore.release()
            if task_id in self.active_tasks:
                del self.active_tasks[task_id]
        except Exception as e:
            logger.error(f"释放并发许可失败: {e}")
    
    async def add_task(self, task_id: str, coro) -> asyncio.Task:
        """添加任务到活跃任务列表"""
        async with self._lock:
            task = asyncio.create_task(coro)
            self.active_tasks[task_id] = task
            return task
    
    async def cancel_all_tasks(self):
        """取消所有活跃任务"""
        async with self._lock:
            for task_id, task in self.active_tasks.items():
                if not task.done():
                    task.cancel()
                    logger.info(f"已取消任务: {task_id}")
            
            # 等待所有任务完成取消
            if self.active_tasks:
                await asyncio.gather(*self.active_tasks.values(), return_exceptions=True)
            
            self.active_tasks.clear()
    
    @property
    def active_count(self) -> int:
        """获取活跃任务数量"""
        return len(self.active_tasks)


class RetryManager:
    """重试管理器"""
    
    def __init__(self, max_retries: int = 3, base_delay: float = 1.0, max_delay: float = 600.0):
        self.max_retries = max_retries
        self.base_delay = base_delay
        self.max_delay = max_delay
    
    def calculate_delay(self, retry_count: int) -> float:
        """计算重试延迟（指数退避）"""
        delay = self.base_delay * (2 ** retry_count)
        return min(delay, self.max_delay)
    
    async def should_retry(self, result: TaskResult, exception: Optional[Exception] = None) -> bool:
        """判断是否应该重试"""
        if result.retry_count >= self.max_retries:
            return False
        
        # 根据异常类型决定是否重试
        if exception:
            # API速率限制 - 重试
            if "rate limit" in str(exception).lower() or "429" in str(exception):
                return True
            
            # 网络错误 - 重试
            if "network" in str(exception).lower() or "timeout" in str(exception).lower():
                return True
            
            # API key错误 - 不重试
            if "401" in str(exception) or "api key" in str(exception).lower():
                return False
            
            # 其他错误 - 重试
            return True
        
        return result.status == TaskStatus.FAILED and result.retry_count < self.max_retries


class TaskQueue:
    """任务队列管理器"""
    
    def __init__(self, max_size: int = 1000):
        self.queue: Queue = Queue(maxsize=max_size)
        self.results: Dict[str, TaskResult] = {}
        self.stats = TaskStats()
        self._lock = asyncio.Lock()
    
    async def put(self, paper_file: PaperFile) -> bool:
        """添加任务到队列"""
        try:
            task_id = self._generate_task_id(paper_file)
            await self.queue.put((task_id, paper_file))
            
            async with self._lock:
                self.stats.total_tasks += 1
                self.stats.pending_tasks += 1
                
                if not self.stats.start_time:
                    self.stats.start_time = datetime.now()
            
            logger.debug(f"任务已添加到队列: {task_id}")
            return True
        except Exception as e:
            logger.error(f"添加任务到队列失败: {e}")
            return False
    
    async def get(self) -> Optional[tuple]:
        """从队列获取任务"""
        try:
            task_id, paper_file = await self.queue.get()
            
            async with self._lock:
                self.stats.pending_tasks -= 1
                self.stats.processing_tasks += 1
            
            return task_id, paper_file
        except Exception as e:
            logger.error(f"从队列获取任务失败: {e}")
            return None
    
    async def mark_completed(self, task_id: str, result: TaskResult):
        """标记任务完成"""
        async with self._lock:
            self.results[task_id] = result
            
            if result.status == TaskStatus.COMPLETED:
                question_count = len(result.questions)
                self.stats.completed_tasks += 1
                self.stats.total_questions_generated += question_count
                logger.debug(f"任务 {task_id} 完成 - 状态: {result.status.value}, 问题数: {question_count}, 总问题数: {self.stats.total_questions_generated}")
            elif result.status == TaskStatus.FAILED:
                self.stats.failed_tasks += 1
                logger.debug(f"任务 {task_id} 失败 - 状态: {result.status.value}, 错误: {result.error_message}")
            
            if self.stats.processing_tasks > 0:
                self.stats.processing_tasks -= 1
            
            # 更新平均处理时间
            if result.processing_time:
                completed_count = self.stats.completed_tasks + self.stats.failed_tasks
                if completed_count > 1:
                    self.stats.average_processing_time = (
                        self.stats.average_processing_time * (completed_count - 1) + result.processing_time
                    ) / completed_count
                else:
                    self.stats.average_processing_time = result.processing_time
            
            # 更新预计完成时间
            if self.stats.pending_tasks > 0 and self.stats.average_processing_time > 0:
                estimated_seconds = self.stats.pending_tasks * self.stats.average_processing_time
                self.stats.estimated_completion_time = datetime.now() + timedelta(seconds=estimated_seconds)
    
    def task_done(self):
        """标记队列中的任务已完成"""
        self.queue.task_done()
    
    async def wait_for_completion(self):
        """等待所有任务完成"""
        await self.queue.join()
    
    def _generate_task_id(self, paper_file: PaperFile) -> str:
        """生成任务ID"""
        return f"task_{paper_file.sanitized_name}_{int(time.time())}"
    
    @property
    def is_empty(self) -> bool:
        """队列是否为空"""
        return self.queue.empty()
    
    @property
    def size(self) -> int:
        """队列大小"""
        return self.queue.qsize()


class ProgressReporter:
    """进度报告器"""
    
    def __init__(self, report_interval: float = 10.0):
        self.report_interval = report_interval
        self.last_report_time = 0.0
        self.report_callback: Optional[Callable] = None
    
    def set_callback(self, callback: Callable[[TaskStats], None]):
        """设置进度报告回调函数"""
        self.report_callback = callback
    
    async def maybe_report(self, stats: TaskStats, force: bool = False):
        """可能触发进度报告"""
        current_time = time.time()
        
        if force or (current_time - self.last_report_time) >= self.report_interval:
            await self.report_progress(stats)
            self.last_report_time = current_time
    
    async def report_progress(self, stats: TaskStats):
        """报告进度"""
        try:
            completion_rate = stats.completion_rate * 100
            success_rate = stats.success_rate * 100
            
            message = (
                f"处理进度: {completion_rate:.1f}% "
                f"({stats.completed_tasks}/{stats.total_tasks}), "
                f"成功率: {success_rate:.1f}%, "
                f"生成问题数: {stats.total_questions_generated}"
            )
            
            if stats.average_processing_time > 0:
                message += f", 平均处理时间: {stats.average_processing_time:.1f}秒"
            
            remaining_time = stats.estimate_remaining_time()
            if remaining_time:
                message += f", 预计剩余时间: {remaining_time}"
            
            logger.info(message)
            
            # 调用回调函数
            if self.report_callback:
                try:
                    if asyncio.iscoroutinefunction(self.report_callback):
                        await self.report_callback(stats)
                    else:
                        self.report_callback(stats)
                except Exception as e:
                    logger.error(f"进度报告回调函数执行失败: {e}")
                    
        except Exception as e:
            logger.error(f"进度报告失败: {e}")


class TaskManager:
    """任务管理器 - 统一管理并发、队列、重试等功能"""
    
    def __init__(self, max_concurrent: int = 10, max_retries: int = 3, report_interval: float = 10.0):
        self.concurrency_manager = ConcurrencyManager(max_concurrent)
        self.retry_manager = RetryManager(max_retries)
        self.task_queue = TaskQueue()
        self.progress_reporter = ProgressReporter(report_interval)
        self._shutdown = False
        self._workers: List[asyncio.Task] = []
        self._progress_task: Optional[asyncio.Task] = None
    
    async def add_papers(self, paper_files: List[PaperFile]) -> int:
        """批量添加论文处理任务"""
        added_count = 0
        
        for paper_file in paper_files:
            success = await self.task_queue.put(paper_file)
            if success:
                added_count += 1
            else:
                logger.error(f"添加任务失败: {paper_file.original_name}")
        
        logger.info(f"成功添加 {added_count}/{len(paper_files)} 个任务到队列")
        return added_count
    
    async def process_tasks(self, task_processor: Callable) -> TaskStats:
        """处理所有任务"""
        logger.info("🔸 开始处理任务队列")
        
        try:
            # 创建工作协程
            self._workers = []
            for i in range(self.concurrency_manager.max_concurrent):
                worker = asyncio.create_task(self._worker(f"worker-{i}", task_processor))
                self._workers.append(worker)
            
            # 创建进度报告协程
            self._progress_task = asyncio.create_task(self._progress_reporter())
            
            # 等待所有任务完成或中断
            await self.task_queue.wait_for_completion()
            
            # 停止工作协程
            logger.info("🔸 任务完成，停止工作协程")
            self._shutdown = True
            await asyncio.gather(*self._workers, return_exceptions=True)
            
            # 停止进度报告
            if self._progress_task and not self._progress_task.done():
                self._progress_task.cancel()
                try:
                    await self._progress_task
                except asyncio.CancelledError:
                    pass
            
            # 最终进度报告
            await self.progress_reporter.report_progress(self.task_queue.stats)
            
            logger.info("所有任务处理完成")
            return self.task_queue.stats
            
        except KeyboardInterrupt:
            logger.warning("🔸 TaskManager收到中断信号")
            await self.shutdown()
            raise
        except Exception as e:
            logger.error(f"任务处理过程中出错: {e}")
            await self.shutdown()
            raise
    
    async def _worker(self, worker_id: str, task_processor: Callable):
        """工作协程"""
        logger.debug(f"🔸 工作协程 {worker_id} 启动")
        
        while not self._shutdown:
            try:
                # 检查中断标志
                if self._shutdown:
                    logger.debug(f"🔸 工作协程 {worker_id} 收到停止信号")
                    break
                
                # 获取任务
                task_data = await asyncio.wait_for(self.task_queue.get(), timeout=1.0)
                if not task_data:
                    continue
                
                task_id, paper_file = task_data
                
                # 再次检查中断标志
                if self._shutdown:
                    logger.debug(f"🔸 工作协程 {worker_id} 在处理任务前收到停止信号")
                    self.task_queue.task_done()
                    break
                
                # 获取并发许可
                if not await self.concurrency_manager.acquire(task_id):
                    logger.error(f"获取并发许可失败: {task_id}")
                    self.task_queue.task_done()
                    continue
                
                try:
                    # 处理任务
                    result = await self._process_single_task(task_id, paper_file, task_processor)
                    
                    # 标记完成
                    await self.task_queue.mark_completed(task_id, result)
                    
                finally:
                    # 释放并发许可
                    self.concurrency_manager.release(task_id)
                    self.task_queue.task_done()
                    
            except asyncio.TimeoutError:
                # 超时是正常的，继续循环检查中断标志
                continue
            except asyncio.CancelledError:
                logger.debug(f"🔸 工作协程 {worker_id} 被取消")
                break
            except KeyboardInterrupt:
                logger.warning(f"🔸 工作协程 {worker_id} 收到中断信号")
                break
            except Exception as e:
                logger.error(f"工作协程 {worker_id} 出错: {e}")
                continue
        
        logger.debug(f"🔸 工作协程 {worker_id} 结束")
    
    async def _process_single_task(self, task_id: str, paper_file: PaperFile, task_processor: Callable) -> TaskResult:
        """处理单个任务（包含重试逻辑）"""
        result = TaskResult(paper_file=paper_file, status=TaskStatus.PROCESSING)
        
        while True:
            start_time = time.time()
            
            try:
                logger.debug(f"开始处理任务: {task_id} (尝试 {result.retry_count + 1})")
                
                # 执行实际的处理逻辑
                questions = await task_processor(paper_file)
                
                # 成功
                result.status = TaskStatus.COMPLETED
                result.questions = questions or []
                result.processing_time = time.time() - start_time
                
                logger.info(f"任务处理成功: {task_id}, 生成 {len(result.questions)} 个问题")
                break
                
            except Exception as e:
                result.retry_count += 1
                result.error_message = str(e)
                result.processing_time = time.time() - start_time
                
                logger.error(f"任务处理失败: {task_id}, 错误: {e}")
                
                # 检查是否需要重试
                if await self.retry_manager.should_retry(result, e):
                    result.status = TaskStatus.RETRYING
                    delay = self.retry_manager.calculate_delay(result.retry_count)
                    
                    logger.info(f"任务将在 {delay:.1f} 秒后重试: {task_id}")
                    await asyncio.sleep(delay)
                    continue
                else:
                    result.status = TaskStatus.FAILED
                    logger.error(f"任务最终失败: {task_id}")
                    break
        
        return result
    
    async def _progress_reporter(self):
        """进度报告协程"""
        logger.debug("🔸 进度报告协程启动")
        
        while not self._shutdown:
            try:
                await self.progress_reporter.maybe_report(self.task_queue.stats)
                
                # 分段睡眠，以便更快响应中断
                for _ in range(int(self.progress_reporter.report_interval)):
                    if self._shutdown:
                        break
                    await asyncio.sleep(1)
                    
            except asyncio.CancelledError:
                logger.debug("🔸 进度报告协程被取消")
                break
            except KeyboardInterrupt:
                logger.warning("🔸 进度报告协程收到中断信号")
                break
            except Exception as e:
                logger.error(f"进度报告出错: {e}")
        
        logger.debug("🔸 进度报告协程结束")
    
    async def shutdown(self):
        """关闭任务管理器"""
        logger.info("🔸 正在关闭任务管理器...")
        self._shutdown = True
        
        # 取消所有工作协程
        if self._workers:
            logger.info(f"🔸 取消 {len(self._workers)} 个工作协程")
            for worker in self._workers:
                if not worker.done():
                    worker.cancel()
            
            # 等待工作协程完成取消
            try:
                await asyncio.gather(*self._workers, return_exceptions=True)
                logger.info("🔸 所有工作协程已取消")
            except Exception as e:
                logger.error(f"🔸 取消工作协程时出错: {e}")
        
        # 取消进度报告协程
        if self._progress_task and not self._progress_task.done():
            logger.info("🔸 取消进度报告协程")
            self._progress_task.cancel()
            try:
                await self._progress_task
            except asyncio.CancelledError:
                pass
        
        # 取消并发管理器中的任务
        await self.concurrency_manager.cancel_all_tasks()
        
        logger.info("🔸 任务管理器已关闭")
    
    def get_results(self) -> Dict[str, TaskResult]:
        """获取所有任务结果"""
        return self.task_queue.results.copy()
    
    def get_stats(self) -> TaskStats:
        """获取任务统计信息"""
        return self.task_queue.stats