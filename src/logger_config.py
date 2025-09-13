"""
日志配置和监控系统
负责统一的日志记录、性能监控和进度跟踪
"""
import sys
import time
import asyncio
from pathlib import Path
from typing import Dict, Any, Optional, List, Callable
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from contextlib import contextmanager
import psutil
import threading
from loguru import logger
from rich.console import Console
from rich.progress import (
    Progress, TaskID, SpinnerColumn, TextColumn,
    BarColumn, TimeRemainingColumn, MofNCompleteColumn
)
from rich.panel import Panel
from rich.table import Table
from rich.live import Live


@dataclass
class LogConfig:
    """日志配置"""
    log_level: str = "INFO"
    log_file: Optional[str] = None
    log_format: str = "<green>{time:HH:mm:ss.SSS}</green> | <level>{level: <7}</level> | <cyan>{extra[thread_name]: <12}</cyan> | <yellow>{name}:{function}</yellow> | {message}"
    file_format: str = "{time:YYYY-MM-DD HH:mm:ss.SSS} | {level: <7} | {extra[thread_name]: <12} | {name}:{function}:{line} | {message}"
    rotation_size: str = "50 MB"
    retention_days: int = 30
    compress_logs: bool = True
    enable_console_output: bool = True
    enable_json_logs: bool = False
    enable_real_time_monitoring: bool = True
    request_log_preview_length: int = 50  # 请求内容预览长度
    
    def __post_init__(self):
        if self.log_file is None:
            # 默认日志文件名包含时间戳
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            self.log_file = f"logs/pbmc_question_generator_{timestamp}.log"


@dataclass
class PerformanceMetrics:
    """性能指标"""
    cpu_usage_percent: float = 0.0
    memory_usage_mb: float = 0.0
    memory_usage_percent: float = 0.0
    disk_io_read_mb: float = 0.0
    disk_io_write_mb: float = 0.0
    network_sent_mb: float = 0.0
    network_received_mb: float = 0.0
    active_threads: int = 0
    async_tasks: int = 0
    timestamp: datetime = field(default_factory=datetime.now)
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            'cpu_usage_percent': self.cpu_usage_percent,
            'memory_usage_mb': self.memory_usage_mb,
            'memory_usage_percent': self.memory_usage_percent,
            'disk_io_read_mb': self.disk_io_read_mb,
            'disk_io_write_mb': self.disk_io_write_mb,
            'network_sent_mb': self.network_sent_mb,
            'network_received_mb': self.network_received_mb,
            'active_threads': self.active_threads,
            'async_tasks': self.async_tasks,
            'timestamp': self.timestamp.isoformat()
        }


class PerformanceMonitor:
    """性能监控器"""
    
    def __init__(self, monitor_interval: float = 5.0):
        self.monitor_interval = monitor_interval
        self.is_monitoring = False
        self.metrics_history: List[PerformanceMetrics] = []
        self.max_history_size = 1000  # 保留最近1000条记录
        self._monitor_thread: Optional[threading.Thread] = None
        self._initial_io_stats = None
        self._initial_net_stats = None
        
    def start_monitoring(self):
        """开始性能监控"""
        if self.is_monitoring:
            return
        
        self.is_monitoring = True
        self._initial_io_stats = psutil.disk_io_counters()
        self._initial_net_stats = psutil.net_io_counters()
        
        self._monitor_thread = threading.Thread(target=self._monitoring_loop, daemon=True)
        self._monitor_thread.start()
        logger.info("性能监控已启动")
    
    def stop_monitoring(self):
        """停止性能监控"""
        self.is_monitoring = False
        
        if self._monitor_thread and self._monitor_thread.is_alive():
            # 等待线程结束，最多等待2倍监控间隔时间
            self._monitor_thread.join(timeout=self.monitor_interval * 2)
        
        logger.info("性能监控已停止")
    
    def _monitoring_loop(self):
        """监控循环"""
        logger.debug("🔸 性能监控循环启动")
        
        while self.is_monitoring:
            try:
                metrics = self._collect_metrics()
                self.metrics_history.append(metrics)
                
                # 限制历史记录大小
                if len(self.metrics_history) > self.max_history_size:
                    self.metrics_history.pop(0)
                
                # 记录高资源使用情况 - 优化阈值，避免误报
                if metrics.cpu_usage_percent > 90:  # 提高CPU阈值到90%
                    logger.warning(f"高CPU使用率: {metrics.cpu_usage_percent:.1f}%")
                
                # 使用进程级内存监控，阈值更合理
                if metrics.memory_usage_percent > 50:  # 进程内存使用超过50%（而非系统内存）
                    logger.warning(f"进程内存使用率较高: {metrics.memory_usage_percent:.1f}% ({metrics.memory_usage_mb:.1f}MB)")
                elif metrics.memory_usage_percent > 25:  # 进程内存超过25%时记录信息级日志
                    logger.info(f"进程内存使用: {metrics.memory_usage_percent:.1f}% ({metrics.memory_usage_mb:.1f}MB)")
                
                # 分段睡眠，以便更快响应中断
                for _ in range(int(self.monitor_interval)):
                    if not self.is_monitoring:
                        logger.debug("🔸 性能监控循环收到停止信号")
                        break
                    time.sleep(1)
                
            except KeyboardInterrupt:
                logger.warning("🔸 性能监控循环收到中断信号")
                break
            except Exception as e:
                logger.error(f"性能监控出错: {e}")
                # 分段睡眠，即使出错也要能响应中断
                for _ in range(int(self.monitor_interval)):
                    if not self.is_monitoring:
                        break
                    time.sleep(1)
        
        logger.debug("🔸 性能监控循环结束")
    
    def _collect_metrics(self) -> PerformanceMetrics:
        """收集性能指标（优化版本，修复内存监控问题）"""
        try:
            # CPU - 使用非阻塞方式
            cpu_percent = psutil.cpu_percent(interval=0)  # 非阻塞调用
            
            # 内存 - 修复内存计算问题
            memory_info = psutil.virtual_memory()
            process = psutil.Process()
            process_memory_info = process.memory_info()
            
            # 使用进程级内存而非系统级内存，避免虚假高使用率
            process_memory_mb = process_memory_info.rss / (1024 * 1024)
            process_memory_percent = (process_memory_info.rss / memory_info.total) * 100
            
            # 系统内存信息（用于参考，但不用于警报）
            system_memory_percent = memory_info.percent
            
            # 记录调试信息，帮助理解内存使用情况
            if process_memory_percent > 10:  # 只在进程内存使用超过10%时记录详细信息
                logger.debug(f"内存详情 - 进程RSS: {process_memory_mb:.1f}MB ({process_memory_percent:.1f}%), 系统总内存: {memory_info.total/(1024**3):.1f}GB, 系统可用: {memory_info.available/(1024**3):.1f}GB")
            
            # 磁盘IO
            current_io = psutil.disk_io_counters()
            disk_read_mb = 0.0
            disk_write_mb = 0.0
            
            if self._initial_io_stats and current_io:
                disk_read_mb = (current_io.read_bytes - self._initial_io_stats.read_bytes) / (1024 * 1024)
                disk_write_mb = (current_io.write_bytes - self._initial_io_stats.write_bytes) / (1024 * 1024)
            
            # 网络IO
            current_net = psutil.net_io_counters()
            net_sent_mb = 0.0
            net_received_mb = 0.0
            
            if self._initial_net_stats and current_net:
                net_sent_mb = (current_net.bytes_sent - self._initial_net_stats.bytes_sent) / (1024 * 1024)
                net_received_mb = (current_net.bytes_recv - self._initial_net_stats.bytes_recv) / (1024 * 1024)
            
            # 线程计数
            active_threads = threading.active_count()
            
            # 异步任务计数 - 支持异步架构，增强错误处理
            async_tasks_count = 0
            try:
                # 尝试获取当前事件循环中的任务数量
                loop = asyncio.get_running_loop()
                all_tasks = asyncio.all_tasks(loop)
                async_tasks_count = len([t for t in all_tasks if not t.done()])
            except RuntimeError:
                # 没有运行中的事件循环，表示在同步环境中
                async_tasks_count = 0
            except Exception as e:
                logger.debug(f"获取异步任务计数失败: {e}")
                async_tasks_count = 0
            
            return PerformanceMetrics(
                cpu_usage_percent=cpu_percent,
                memory_usage_mb=process_memory_mb,  # 使用进程内存
                memory_usage_percent=process_memory_percent,  # 使用进程内存百分比
                disk_io_read_mb=disk_read_mb,
                disk_io_write_mb=disk_write_mb,
                network_sent_mb=net_sent_mb,
                network_received_mb=net_received_mb,
                active_threads=active_threads,
                async_tasks=async_tasks_count
            )
            
        except Exception as e:
            logger.error(f"收集性能指标失败: {e}")
            return PerformanceMetrics()
    
    def get_current_metrics(self) -> Optional[PerformanceMetrics]:
        """获取当前性能指标"""
        if not self.metrics_history:
            return None
        return self.metrics_history[-1]
    
    def get_average_metrics(self, last_n_minutes: int = 5) -> Optional[PerformanceMetrics]:
        """获取最近N分钟的平均性能指标"""
        if not self.metrics_history:
            return None
        
        cutoff_time = datetime.now() - timedelta(minutes=last_n_minutes)
        recent_metrics = [m for m in self.metrics_history if m.timestamp >= cutoff_time]
        
        if not recent_metrics:
            return None
        
        # 计算平均值
        avg_cpu = sum(m.cpu_usage_percent for m in recent_metrics) / len(recent_metrics)
        avg_memory_mb = sum(m.memory_usage_mb for m in recent_metrics) / len(recent_metrics)
        avg_memory_percent = sum(m.memory_usage_percent for m in recent_metrics) / len(recent_metrics)
        
        return PerformanceMetrics(
            cpu_usage_percent=avg_cpu,
            memory_usage_mb=avg_memory_mb,
            memory_usage_percent=avg_memory_percent,
            timestamp=datetime.now()
        )


@dataclass
class ProcessingStats:
    """处理统计信息"""
    total_tasks: int = 0
    completed_tasks: int = 0
    failed_tasks: int = 0
    current_task: str = ""
    start_time: Optional[datetime] = None
    estimated_completion: Optional[datetime] = None
    throughput_per_minute: float = 0.0
    
    @property
    def completion_rate(self) -> float:
        """完成率"""
        if self.total_tasks == 0:
            return 0.0
        return self.completed_tasks / self.total_tasks
    
    @property
    def remaining_tasks(self) -> int:
        """剩余任务数"""
        return max(0, self.total_tasks - self.completed_tasks - self.failed_tasks)


class RichProgressDisplay:
    """Rich库进度显示器"""
    
    def __init__(self):
        self.console = Console()
        self.progress = None
        self.live = None
        self.task_ids: Dict[str, TaskID] = {}
        self.stats_table = None
        self.performance_monitor: Optional[PerformanceMonitor] = None
        
    def start(self, performance_monitor: Optional[PerformanceMonitor] = None):
        """启动进度显示"""
        self.performance_monitor = performance_monitor
        
        self.progress = Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            BarColumn(),
            MofNCompleteColumn(),
            TimeRemainingColumn(),
            console=self.console,
            transient=False
        )
        
        # 创建统计表格
        self.stats_table = Table.grid()
        
        # 启动实时显示
        self.live = Live(self._create_display_group(), console=self.console, refresh_per_second=1)
        self.live.start()
    
    def stop(self):
        """停止进度显示"""
        if self.live:
            self.live.stop()
        if self.progress:
            self.progress.stop()
    
    def add_task(self, task_name: str, description: str, total: int) -> TaskID:
        """添加任务"""
        if not self.progress:
            raise RuntimeError("Progress display not started")
        
        task_id = self.progress.add_task(description, total=total)
        self.task_ids[task_name] = task_id
        return task_id
    
    def update_task(self, task_name: str, advance: int = 1, description: Optional[str] = None):
        """更新任务进度"""
        if task_name not in self.task_ids or not self.progress:
            return
        
        task_id = self.task_ids[task_name]
        self.progress.update(task_id, advance=advance, description=description)
    
    def complete_task(self, task_name: str):
        """完成任务"""
        if task_name in self.task_ids and self.progress:
            task_id = self.task_ids[task_name]
            task = self.progress.tasks[task_id]
            self.progress.update(task_id, completed=task.total)
    
    def _create_display_group(self):
        """创建显示组 - 优化Windows终端显示兼容性"""
        display_parts = []
        
        # 添加进度条信息（使用简单文本格式避免Panel序列化问题）
        if self.progress:
            display_parts.append("=== 处理进度 ===")
            # 这里可以添加简化的进度信息
        
        # 添加性能监控信息（使用简单文本格式）
        if self.performance_monitor:
            metrics = self.performance_monitor.get_current_metrics()
            if metrics:
                display_parts.append("=== 性能监控 ===")
                display_parts.append(f"CPU使用率: {metrics.cpu_usage_percent:.1f}%")
                display_parts.append(f"内存使用: {metrics.memory_usage_mb:.1f}MB ({metrics.memory_usage_percent:.1f}%)")
                display_parts.append(f"活跃线程: {metrics.active_threads}")
                display_parts.append(f"异步任务: {metrics.async_tasks}")
        
        # 返回简单的字符串内容，避免Panel对象序列化问题
        if display_parts:
            return "\n".join(display_parts)
        else:
            return "准备中..."


class TimerContext:
    """计时器上下文管理器"""
    
    def __init__(self, operation_name: str, log_result: bool = True):
        self.operation_name = operation_name
        self.log_result = log_result
        self.start_time = None
        self.end_time = None
    
    def __enter__(self):
        self.start_time = time.time()
        logger.debug(f"开始操作: {self.operation_name}")
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        self.end_time = time.time()
        duration = self.end_time - self.start_time
        
        if exc_type is None:
            if self.log_result:
                logger.info(f"操作完成: {self.operation_name} (耗时: {duration:.2f}秒)")
        else:
            logger.error(f"操作失败: {self.operation_name} (耗时: {duration:.2f}秒): {exc_val}")
    
    @property
    def duration(self) -> Optional[float]:
        """获取持续时间"""
        if self.start_time and self.end_time:
            return self.end_time - self.start_time
        return None


class LoggerManager:
    """日志管理器"""
    
    def __init__(self, config: LogConfig):
        self.config = config
        self.performance_monitor = PerformanceMonitor()
        self.progress_display = RichProgressDisplay()
        self._is_initialized = False
        
    def initialize(self):
        """初始化日志系统"""
        if self._is_initialized:
            return
        
        import threading
        
        # 清除默认logger配置
        logger.remove()
        
        # 添加默认的extra字段以避免KeyError - 更安全的实现
        def add_thread_info(record):
            # 确保extra字段存在且是字典
            if "extra" not in record or not isinstance(record["extra"], dict):
                record["extra"] = {}
            
            # 添加线程信息，使用默认值避免KeyError
            if "thread_name" not in record["extra"]:
                record["extra"]["thread_name"] = threading.current_thread().name or "Unknown"
            if "thread_id" not in record["extra"]:
                record["extra"]["thread_id"] = threading.get_ident()
            
            # 确保关键字段不为空
            if not record["extra"]["thread_name"]:
                record["extra"]["thread_name"] = "Unknown"
                
            return record
        
        # 配置控制台输出 - 彩色格式
        if self.config.enable_console_output:
            logger.add(
                sys.stderr,
                level=self.config.log_level,
                format=self.config.log_format,
                colorize=True,
                backtrace=True,
                diagnose=True,
                filter=add_thread_info,
                enqueue=True  # 线程安全
            )
        
        # 配置文件输出 - 无彩色格式
        if self.config.log_file:
            # 创建日志目录
            log_path = Path(self.config.log_file)
            log_path.parent.mkdir(parents=True, exist_ok=True)
            
            logger.add(
                self.config.log_file,
                level=self.config.log_level,
                format=self.config.file_format,  # 使用文件专用格式
                rotation=self.config.rotation_size,
                retention=f"{self.config.retention_days} days",
                compression="gz" if self.config.compress_logs else None,
                backtrace=True,
                diagnose=True,
                filter=add_thread_info,
                enqueue=True  # 线程安全
            )
        
        # JSON格式日志（用于结构化分析）
        if self.config.enable_json_logs and self.config.log_file:
            json_log_file = self.config.log_file.replace('.log', '_structured.json')
            logger.add(
                json_log_file,
                level=self.config.log_level,
                format="{time} {level} {name} {function} {line} {message}",
                serialize=True,
                rotation=self.config.rotation_size,
                retention=f"{self.config.retention_days} days",
                filter=add_thread_info,
                enqueue=True  # 线程安全
            )
        
        # 实时监控增强 - 修复格式字符串错误
        if self.config.enable_real_time_monitoring:
            # 添加特殊的实时监控日志处理器
            def real_time_filter(record):
                # 首先添加线程信息
                record = add_thread_info(record)
                
                # 确保监控分类字段存在
                if "monitoring_category" not in record["extra"]:
                    # 为API调用相关的日志添加特殊标记
                    if record.get("extra", {}).get("event_type") in ["api_call_start", "api_call_success", "api_call_failure"]:
                        record["extra"]["monitoring_category"] = "api_performance"
                    else:
                        record["extra"]["monitoring_category"] = "general"
                
                return record
                
            # 可以添加额外的实时监控日志输出
            if self.config.log_file:
                real_time_log = self.config.log_file.replace('.log', '_realtime.log')
                logger.add(
                    real_time_log,
                    level="INFO",
                    format="{time:HH:mm:ss.SSS} | {extra[thread_name]:>12} | {extra[monitoring_category]:>15} | {message}",
                    rotation="1 hour",  # 实时日志每小时轮转
                    retention="1 day",  # 只保留1天
                    filter=real_time_filter,
                    enqueue=True  # 线程安全
                )
        
        self._is_initialized = True
        logger.success("🚀 日志系统初始化完成", extra={
            "thread_name": threading.current_thread().name or "Unknown",
            "monitoring_category": "system"
        })
    
    def start_monitoring(self):
        """启动监控系统"""
        self.performance_monitor.start_monitoring()
        self.progress_display.start(self.performance_monitor)
        logger.success("📊 监控系统已启动")
    
    def stop_monitoring(self):
        """停止监控系统"""
        self.performance_monitor.stop_monitoring()
        self.progress_display.stop()
        logger.info("📊 监控系统已停止")
    
    def create_timer(self, operation_name: str, log_result: bool = True) -> TimerContext:
        """创建计时器"""
        return TimerContext(operation_name, log_result)
    
    def get_performance_summary(self) -> Dict[str, Any]:
        """获取性能摘要"""
        current_metrics = self.performance_monitor.get_current_metrics()
        avg_metrics = self.performance_monitor.get_average_metrics()
        
        return {
            'current_metrics': current_metrics.to_dict() if current_metrics else None,
            'average_metrics_5min': avg_metrics.to_dict() if avg_metrics else None,
            'monitoring_active': self.performance_monitor.is_monitoring,
            'metrics_history_count': len(self.performance_monitor.metrics_history)
        }
    
    def log_structured_event(self, event_type: str, event_data: Dict[str, Any]):
        """记录结构化事件 - 增强错误处理"""
        import threading
        
        try:
            # 增强事件数据
            enhanced_data = {
                **event_data,
                "timestamp": datetime.now().isoformat(),
                "thread_name": threading.current_thread().name or "Unknown",
                "thread_id": threading.get_ident()
            }
            
            logger.info(f"📋 EVENT: {event_type}", extra={
                "event_data": enhanced_data,
                "thread_name": threading.current_thread().name or "Unknown",
                "monitoring_category": "structured_event"
            })
        except Exception as e:
            logger.error(f"Failed to log structured event {event_type}: {e}")
    
    def log_api_request_pattern(self, provider: str, operation: str, status: str, duration: float, **kwargs):
        """记录API请求模式（用于实时监控和性能分析） - 增强显示"""
        import threading
        
        try:
            thread_name = threading.current_thread().name or "Unknown"
            
            pattern_data = {
                "provider": provider,
                "operation": operation,
                "status": status,
                "duration": duration,
                "thread_name": thread_name,
                "thread_id": threading.get_ident(),
                "timestamp": datetime.now().isoformat(),
                **kwargs
            }
            
            # 判断请求是否有问题并选择合适的图标
            alert_level = "INFO"
            status_icon = "✅"
            if status == "failure":
                alert_level = "ERROR"
                status_icon = "❌"
            elif status == "truncated" or duration > 30.0:
                alert_level = "WARNING" 
                status_icon = "⚠️"
            elif status == "success":
                status_icon = "✅"
            else:
                status_icon = "🔄"
            
            # 格式化持续时间显示
            duration_str = f"{duration:.2f}s"
            if duration > 60:
                duration_str = f"{duration/60:.1f}m"
            
            logger.log(
                alert_level,
                f"{status_icon} API: {provider.upper()} | {operation} | {status.upper()} | {duration_str}",
                extra={
                    "monitoring_category": "api_pattern",
                    "thread_name": thread_name,
                    "pattern_data": pattern_data
                }
            )
        except Exception as e:
            logger.error(f"Failed to log API request pattern: {e}")
    
    @contextmanager
    def progress_context(self, task_name: str, description: str, total: int):
        """进度跟踪上下文管理器"""
        task_id = self.progress_display.add_task(task_name, description, total)
        try:
            yield lambda advance=1, desc=None: self.progress_display.update_task(task_name, advance, desc)
        finally:
            self.progress_display.complete_task(task_name)


# 全局日志管理器实例
_global_logger_manager: Optional[LoggerManager] = None


def initialize_logging(config: Optional[LogConfig] = None) -> LoggerManager:
    """初始化全局日志系统"""
    global _global_logger_manager
    
    if config is None:
        config = LogConfig()
    
    _global_logger_manager = LoggerManager(config)
    _global_logger_manager.initialize()
    
    return _global_logger_manager


def get_logger_manager() -> Optional[LoggerManager]:
    """获取全局日志管理器"""
    return _global_logger_manager


def setup_monitoring():
    """设置监控系统"""
    if _global_logger_manager:
        _global_logger_manager.start_monitoring()


def cleanup_monitoring():
    """清理监控系统"""
    if _global_logger_manager:
        _global_logger_manager.stop_monitoring()