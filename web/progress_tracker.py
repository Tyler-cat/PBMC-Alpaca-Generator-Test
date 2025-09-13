#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Progress Tracker - 任务进度跟踪器
支持实时进度更新和状态管理
"""

import time
import json
from typing import Dict, List, Any, Optional
from datetime import datetime
from enum import Enum
import threading

class JobStatus(Enum):
    """任务状态枚举"""
    PENDING = "pending"
    UPLOADING = "uploading"
    UPLOADED = "uploaded"
    CONVERTING = "converting"
    PROCESSING = "processing"
    GENERATING = "generating"
    COMPLETING = "completing"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"

class ProgressStage(Enum):
    """处理阶段枚举"""
    UPLOAD = "upload"
    VALIDATION = "validation"
    CONVERSION = "conversion"
    EXTRACTION = "extraction"
    GENERATION = "generation"
    VALIDATION_POST = "validation_post"
    OUTPUT = "output"
    CLEANUP = "cleanup"

class JobProgress:
    """单个任务进度"""
    
    def __init__(self, job_id: str, total_files: int = 0):
        self.job_id = job_id
        self.total_files = total_files
        self.status = JobStatus.PENDING
        self.stage = ProgressStage.UPLOAD
        self.progress = 0.0  # 0-100
        self.current_file = 0
        self.message = ""
        self.error = None
        self.warnings = []
        self.start_time = time.time()
        self.end_time = None
        self.stage_start_time = time.time()
        self.details = {}
        self.lock = threading.RLock()
    
    def update(self, 
               status: Optional[JobStatus] = None,
               stage: Optional[ProgressStage] = None,
               progress: Optional[float] = None,
               current_file: Optional[int] = None,
               message: Optional[str] = None,
               details: Optional[Dict[str, Any]] = None):
        """更新进度信息"""
        with self.lock:
            if status is not None:
                self.status = status
            
            if stage is not None and stage != self.stage:
                self.stage = stage
                self.stage_start_time = time.time()
            
            if progress is not None:
                self.progress = max(0, min(100, progress))
            
            if current_file is not None:
                self.current_file = current_file
            
            if message is not None:
                self.message = message
            
            if details is not None:
                self.details.update(details)
            
            if status == JobStatus.COMPLETED:
                self.end_time = time.time()
                self.progress = 100.0
            elif status == JobStatus.FAILED:
                self.end_time = time.time()
    
    def set_error(self, error: str):
        """设置错误信息"""
        with self.lock:
            self.error = error
            self.status = JobStatus.FAILED
            self.end_time = time.time()
    
    def add_warning(self, warning: str):
        """添加警告信息"""
        with self.lock:
            self.warnings.append({
                'message': warning,
                'timestamp': time.time()
            })
    
    def get_elapsed_time(self) -> float:
        """获取已用时间（秒）"""
        end = self.end_time if self.end_time else time.time()
        return end - self.start_time
    
    def get_stage_elapsed_time(self) -> float:
        """获取当前阶段已用时间（秒）"""
        return time.time() - self.stage_start_time
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        with self.lock:
            return {
                'job_id': self.job_id,
                'status': self.status.value,
                'stage': self.stage.value,
                'progress': self.progress,
                'current_file': self.current_file,
                'total_files': self.total_files,
                'message': self.message,
                'error': self.error,
                'warnings': self.warnings,
                'elapsed_time': self.get_elapsed_time(),
                'stage_elapsed_time': self.get_stage_elapsed_time(),
                'start_time': self.start_time,
                'end_time': self.end_time,
                'details': self.details
            }

class ProgressTracker:
    """进度跟踪器"""
    
    def __init__(self):
        self.jobs: Dict[str, JobProgress] = {}
        self.lock = threading.RLock()
        self.callbacks = []
    
    def create_job(self, job_id: str, total_files: int = 0) -> JobProgress:
        """创建新任务"""
        with self.lock:
            job = JobProgress(job_id, total_files)
            self.jobs[job_id] = job
            self._notify_callbacks('job_created', job)
            return job
    
    def get_job(self, job_id: str) -> Optional[JobProgress]:
        """获取任务信息"""
        with self.lock:
            return self.jobs.get(job_id)
    
    def update_job(self, 
                   job_id: str,
                   status: Optional[JobStatus] = None,
                   stage: Optional[ProgressStage] = None,
                   progress: Optional[float] = None,
                   current_file: Optional[int] = None,
                   message: Optional[str] = None,
                   details: Optional[Dict[str, Any]] = None):
        """更新任务进度"""
        with self.lock:
            job = self.jobs.get(job_id)
            if job:
                job.update(status, stage, progress, current_file, message, details)
                self._notify_callbacks('job_updated', job)
                return True
            return False
    
    def set_job_error(self, job_id: str, error: str):
        """设置任务错误"""
        with self.lock:
            job = self.jobs.get(job_id)
            if job:
                job.set_error(error)
                self._notify_callbacks('job_error', job)
                return True
            return False
    
    def add_job_warning(self, job_id: str, warning: str):
        """添加任务警告"""
        with self.lock:
            job = self.jobs.get(job_id)
            if job:
                job.add_warning(warning)
                self._notify_callbacks('job_warning', job)
                return True
            return False
    
    def complete_job(self, job_id: str, message: str = "处理完成"):
        """完成任务"""
        return self.update_job(
            job_id,
            status=JobStatus.COMPLETED,
            progress=100.0,
            message=message
        )
    
    def cancel_job(self, job_id: str, message: str = "任务已取消"):
        """取消任务"""
        return self.update_job(
            job_id,
            status=JobStatus.CANCELLED,
            message=message
        )
    
    def remove_job(self, job_id: str) -> bool:
        """删除任务"""
        with self.lock:
            if job_id in self.jobs:
                job = self.jobs.pop(job_id)
                self._notify_callbacks('job_removed', job)
                return True
            return False
    
    def get_all_jobs(self) -> List[Dict[str, Any]]:
        """获取所有任务"""
        with self.lock:
            return [job.to_dict() for job in self.jobs.values()]
    
    def get_active_jobs(self) -> List[Dict[str, Any]]:
        """获取活跃任务"""
        with self.lock:
            active_statuses = {JobStatus.PENDING, JobStatus.UPLOADING, JobStatus.UPLOADED, 
                             JobStatus.CONVERTING, JobStatus.PROCESSING, JobStatus.GENERATING, 
                             JobStatus.COMPLETING}
            return [job.to_dict() for job in self.jobs.values() 
                   if job.status in active_statuses]
    
    def cleanup_old_jobs(self, max_age_seconds: int = 3600 * 24):  # 24小时
        """清理旧任务"""
        current_time = time.time()
        to_remove = []
        
        with self.lock:
            for job_id, job in self.jobs.items():
                if job.status in {JobStatus.COMPLETED, JobStatus.FAILED, JobStatus.CANCELLED}:
                    if current_time - job.start_time > max_age_seconds:
                        to_remove.append(job_id)
        
        for job_id in to_remove:
            self.remove_job(job_id)
        
        return len(to_remove)
    
    def add_callback(self, callback):
        """添加回调函数"""
        self.callbacks.append(callback)
    
    def remove_callback(self, callback):
        """移除回调函数"""
        if callback in self.callbacks:
            self.callbacks.remove(callback)
    
    def _notify_callbacks(self, event_type: str, job: JobProgress):
        """通知回调函数"""
        for callback in self.callbacks:
            try:
                callback(event_type, job.to_dict())
            except Exception as e:
                # 静默处理回调错误，避免影响主流程
                pass
    
    def get_statistics(self) -> Dict[str, Any]:
        """获取统计信息"""
        with self.lock:
            stats = {
                'total_jobs': len(self.jobs),
                'by_status': {},
                'by_stage': {},
                'average_processing_time': 0.0,
                'total_files_processed': 0
            }
            
            completed_times = []
            
            for job in self.jobs.values():
                # Status statistics
                status = job.status.value
                stats['by_status'][status] = stats['by_status'].get(status, 0) + 1
                
                # Stage statistics
                stage = job.stage.value
                stats['by_stage'][stage] = stats['by_stage'].get(stage, 0) + 1
                
                # Processing time for completed jobs
                if job.status == JobStatus.COMPLETED and job.end_time:
                    completed_times.append(job.get_elapsed_time())
                
                # Total files
                stats['total_files_processed'] += job.total_files
            
            # Average processing time
            if completed_times:
                stats['average_processing_time'] = sum(completed_times) / len(completed_times)
            
            return stats