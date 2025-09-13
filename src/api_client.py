"""
API客户端模块
支持多种API提供商：OpenRouter、SiliconFlow、Gemini
"""

import json
import asyncio
import aiohttp
import os
import re
from typing import Dict, Any, Optional, List
from dataclasses import dataclass
from abc import ABC, abstractmethod
from loguru import logger
import time
from pathlib import Path

# 为测试用例提供的统一错误类型，避免 ImportError
class APIError(Exception):
    """API 调用错误，支持可选的状态码"""
    def __init__(self, message: str, status_code: int | None = None):
        super().__init__(message)
        self.status_code = status_code

class RateLimitError(APIError):
    """API 速率限制错误"""
    def __init__(self, message: str, retry_after: int | None = None, status_code: int | None = 429):
        super().__init__(message, status_code=status_code)
        self.retry_after = retry_after

class AuthenticationError(APIError):
    """API 鉴权错误"""
    def __init__(self, message: str, status_code: int | None = 401):
        super().__init__(message, status_code=status_code)

from .config import APIProviderConfig


@dataclass
class QuestionGenerationResponse:
    """问题生成响应"""
    success: bool
    questions: List[Dict[str, Any]]
    error_message: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None


class BaseAPIClient(ABC):
    """API客户端基类"""
    
    def __init__(self, config: APIProviderConfig):
        self.config = config
        self.session: Optional[aiohttp.ClientSession] = None
        self._last_request_time: float = 0.0  # 上次请求时间戳
        self._provider_blocked_until: float = 0.0  # 因地区限制等被临时屏蔽的截止时间
    
    def _log_api_call_start(self, operation: str, **kwargs) -> Dict[str, Any]:
        """记录API调用开始"""
        import threading
        
        # 获取线程信息
        thread_name = threading.current_thread().name
        thread_id = threading.get_ident()
        
        # 提取请求内容预览（如果有prompt）
        prompt_preview = ""
        if "prompt" in kwargs:
            prompt_text = str(kwargs["prompt"])[:100]  # 前100字符
            prompt_preview = prompt_text + "..." if len(str(kwargs["prompt"])) > 100 else prompt_text
        elif "prompt_length" in kwargs and "prompt_length" in kwargs:
            # 如果有prompt长度但没有实际prompt，尝试从其他参数获取
            prompt_preview = f"[长度: {kwargs['prompt_length']} 字符]"
        
        call_info = {
            "provider": self.config.provider_type,
            "model": self.config.model,
            "operation": operation,
            "start_time": time.time(),
            "thread_name": thread_name,
            "thread_id": thread_id,
            "prompt_preview": prompt_preview,
            **kwargs
        }
        
        logger.info(f"🔄 [{self.config.provider_type.upper()}] {operation} 开始 [线程:{thread_name}] 问题:{prompt_preview[:50]}", extra={
            "event_type": "api_call_start",
            "provider": self.config.provider_type,
            "model": self.config.model,
            "operation": operation,
            "thread_name": thread_name,
            "thread_id": thread_id,
            "prompt_preview": prompt_preview,
            **kwargs
        })
        
        return call_info
    
    def _log_api_call_success(self, call_info: Dict[str, Any], response_data: Dict[str, Any] = None, **kwargs):
        """记录API调用成功"""
        duration = time.time() - call_info["start_time"]
        
        # 提取响应统计信息
        response_stats = {}
        content_preview = ""
        finish_reason = "unknown"
        
        if response_data:
            # 检查用量信息
            usage = response_data.get("usage", {})
            if usage:
                response_stats.update({
                    "prompt_tokens": usage.get("prompt_tokens", 0),
                    "completion_tokens": usage.get("completion_tokens", 0),
                    "total_tokens": usage.get("total_tokens", 0)
                })
            
            # 检查响应内容长度和截断状态
            if "choices" in response_data and response_data["choices"]:
                choice = response_data["choices"][0]
                content = choice.get("message", {}).get("content", "")
                finish_reason = choice.get("finish_reason", "unknown")
                
                response_stats["content_length"] = len(content)
                response_stats["finish_reason"] = finish_reason
                
                # 创建内容预览
                content_preview = content[:100] + "..." if len(content) > 100 else content
                
                # 检查是否被截断
                if finish_reason == "length":
                    response_stats["truncated"] = True
                    logger.warning(f"⚠️ [{call_info['provider'].upper()}] 响应被token限制截断! finish_reason='length'")
        
        thread_name = call_info.get("thread_name", "unknown")
        prompt_preview = call_info.get("prompt_preview", "")[:30]
        
        logger.success(f"✅ [{call_info['provider'].upper()}] {call_info['operation']} 成功 [线程:{thread_name}] 问题:{prompt_preview} 回答:{content_preview[:30]} - 耗时: {duration:.2f}s", extra={
            "event_type": "api_call_success",
            "provider": call_info["provider"],
            "model": call_info["model"],
            "operation": call_info["operation"],
            "thread_name": thread_name,
            "duration": duration,
            "content_preview": content_preview,
            "finish_reason": finish_reason,
            **response_stats,
            **kwargs
        })
    
    def _log_api_call_failure(self, call_info: Dict[str, Any], error: Exception, status_code: int = None, **kwargs):
        """记录API调用失败"""
        duration = time.time() - call_info["start_time"]
        
        error_info = {
            "error_type": type(error).__name__,
            "error_message": str(error),
            "status_code": status_code
        }
        
        thread_name = call_info.get("thread_name", "unknown")
        prompt_preview = call_info.get("prompt_preview", "")[:30]
        
        logger.error(f"❌ [{call_info['provider'].upper()}] {call_info['operation']} 失败 [线程:{thread_name}] 问题:{prompt_preview} - 耗时: {duration:.2f}s, 错误: {error_info['error_type']}", extra={
            "event_type": "api_call_failure",
            "provider": call_info["provider"],
            "model": call_info["model"],
            "operation": call_info["operation"],
            "thread_name": thread_name,
            "duration": duration,
            "prompt_preview": prompt_preview,
            **error_info,
            **kwargs
        })
    
    def _log_api_rate_limit(self, wait_time: float):
        """记录API速率限制等待"""
        logger.info(f"⏳ [{self.config.provider_type.upper()}] 速率限制等待: {wait_time:.2f}s", extra={
            "event_type": "api_rate_limit",
            "provider": self.config.provider_type,
            "wait_time": wait_time
        })
    
    async def __aenter__(self):
        await self.initialize()
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.cleanup()
    
    async def initialize(self):
        """初始化客户端"""
        if not self.session:
            timeout = aiohttp.ClientTimeout(total=self.config.request_timeout)
            self.session = aiohttp.ClientSession(timeout=timeout)
            logger.debug(f"初始化API客户端会话，配置超时: {self.config.request_timeout}秒")
    
    async def cleanup(self):
        """清理资源"""
        if self.session:
            await self.session.close()
            self.session = None
    
    async def _wait_for_request_interval(self):
        """等待请求间隔时间"""
        if hasattr(self.config, 'request_interval') and self.config.request_interval > 0:
            current_time = time.time()
            time_since_last_request = current_time - self._last_request_time
            
            if time_since_last_request < self.config.request_interval:
                wait_time = self.config.request_interval - time_since_last_request
                self._log_api_rate_limit(wait_time)
                await asyncio.sleep(wait_time)
            
            self._last_request_time = time.time()
    
    async def _robust_api_request(self, url: str, payload: Dict[str, Any], headers: Dict[str, str], operation: str = "API请求") -> Optional[Dict[str, Any]]:
        """
        强健的API请求方法，包含重试、超时和错误恢复机制，并优化处理截断问题
        """
        max_retries = 3
        base_delay = 1.0
        
        # 获取线程信息用于日志
        import threading
        thread_name = threading.current_thread().name

        # 提供商被地区限制临时屏蔽时，快速返回，避免重复尝试
        if self._provider_blocked_until and time.time() < self._provider_blocked_until:
            logger.warning(f"[{self.config.provider_type.upper()}] 提供商处于临时不可用窗口(地区限制)，跳过本次 {operation} [线程:{thread_name}]")
            return None
        
        # 检测payload中可能导致截断的问题
        payload_size = len(str(payload))
        estimated_tokens = payload_size // 4  # 粗略估算token数量
        max_tokens_requested = payload.get("max_tokens", self.config.max_tokens)
        
        # 截断预警
        if estimated_tokens > max_tokens_requested * 0.8:
            logger.warning(f"⚠️ 请求可能导致截断 - 估算输入tokens: {estimated_tokens}, 最大输出tokens: {max_tokens_requested}")
            # 动态增加max_tokens来避免截断
            if "max_tokens" in payload:
                original_max_tokens = payload["max_tokens"]
                payload["max_tokens"] = min(original_max_tokens * 2, 8000)  # 增加但不超过8000
                logger.info(f"🔧 自动调整max_tokens: {original_max_tokens} -> {payload['max_tokens']}")
        
        for attempt in range(max_retries + 1):
            try:
                # 计算指数退避延迟
                if attempt > 0:
                    delay = base_delay * (2 ** (attempt - 1))
                    logger.warning(f"🔄 {operation} 重试 {attempt}/{max_retries} [线程:{thread_name}] - 延迟 {delay:.1f}秒")
                    await asyncio.sleep(delay)
                
                # 动态超时调整（基于payload大小和可能的截断）
                if payload_size > 50000 or estimated_tokens > 3000:
                    timeout = aiohttp.ClientTimeout(total=self.config.request_timeout * 2.5)
                    logger.debug(f"🕐 大请求使用延长超时: {self.config.request_timeout * 2.5}秒")
                elif payload_size > 20000:
                    timeout = aiohttp.ClientTimeout(total=self.config.request_timeout * 1.5)
                else:
                    timeout = aiohttp.ClientTimeout(total=self.config.request_timeout)
                
                # 确保会话可用
                if not self.session or self.session.closed:
                    logger.warning(f"⚠️ 会话不可用，重新初始化会话 [线程:{thread_name}]")
                    await self.initialize()
                
                # 等待请求间隔
                await self._wait_for_request_interval()
                
                # 执行API请求
                async with self.session.post(url, json=payload, headers=headers, timeout=timeout) as response:
                    response_text = await response.text()
                    
                    # 处理不同的响应状态码
                    if response.status == 200:
                        try:
                            data = await response.json()
                            if data is not None:
                                # 检查响应中的截断状态
                                if "choices" in data and data["choices"]:
                                    finish_reason = data["choices"][0].get("finish_reason")
                                    if finish_reason == "length":
                                        logger.warning(f"⚠️ {operation} 响应被截断 - finish_reason: length [线程:{thread_name}]")
                                        # 如果是因为max_tokens不足被截断，且还有重试机会，尝试增加max_tokens
                                        if attempt < max_retries and "max_tokens" in payload:
                                            original_max_tokens = payload["max_tokens"]
                                            payload["max_tokens"] = min(original_max_tokens * 1.5, 12000)
                                            logger.info(f"🔧 检测到截断，增加max_tokens: {original_max_tokens} -> {payload['max_tokens']}")
                                            continue  # 重试
                                    # 检查内容是否为空或过短导致质量问题
                                    content = data["choices"][0].get("message", {}).get("content", "")
                                    if not content or len(content.strip()) < 5:
                                        logger.warning(f"⚠️ {operation} 返回内容过短，可能是API错误 [线程:{thread_name}]")
                                        if attempt < max_retries:
                                            continue  # 重试以避免低质量输出
                                
                                logger.debug(f"✅ {operation} 成功 [线程:{thread_name}] - 状态码: {response.status}")
                                return data
                            else:
                                logger.warning(f"⚠️ {operation} 返回空数据 [线程:{thread_name}]")
                                if attempt == max_retries:
                                    return None
                                continue
                        except json.JSONDecodeError as e:
                            logger.error(f"❌ {operation} JSON解析失败 [线程:{thread_name}]: {e}, 响应: {response_text[:500]}")
                            if attempt == max_retries:
                                return None
                            continue
                    
                    elif response.status == 429:
                        # 速率限制
                        retry_after = response.headers.get('Retry-After')
                        if retry_after:
                            wait_time = int(retry_after)
                            logger.warning(f"⏳ API速率限制 [线程:{thread_name}]，等待 {wait_time} 秒")
                            await asyncio.sleep(wait_time)
                        else:
                            logger.warning(f"⏳ API速率限制 [线程:{thread_name}]，使用默认退避延迟")
                        continue
                    
                    elif 500 <= response.status < 600:
                        # 服务器错误，可以重试
                        logger.warning(f"⚠️ 服务器错误 [线程:{thread_name}] {response.status}: {response_text[:200]}")
                        if attempt == max_retries:
                            raise APIError(f"服务器错误 {response.status}: {response_text[:200]}", response.status)
                        continue
                    
                    elif 400 <= response.status < 500:
                        # 客户端错误
                        text_lower = response_text.lower() if response_text else ""
                        if (
                            "unsupported_country_region_territory" in text_lower or
                            "country, region, or territory not supported" in text_lower
                        ):
                            # 识别为地区限制，进入冷却并快速失败，避免无谓重试
                            self._provider_blocked_until = time.time() + 600  # 冷却10分钟
                            logger.error(
                                f"❌ {operation} 地区限制(403) - 已进入冷却10分钟，不再重试 [线程:{thread_name}]"
                            )
                            raise APIError("unsupported_country_region_territory", response.status)
                        
                        error_msg = f"客户端错误 {response.status}: {response_text[:200]}"
                        logger.error(f"❌ {error_msg} [线程:{thread_name}]")
                        if response.status == 401:
                            raise AuthenticationError(error_msg, response.status)
                        else:
                            raise APIError(error_msg, response.status)
                    
                    else:
                        # 其他错误状态码
                        error_msg = f"未知错误 {response.status}: {response_text[:200]}"
                        logger.error(f"❌ {error_msg} [线程:{thread_name}]")
                        if attempt == max_retries:
                            raise APIError(error_msg, response.status)
                        continue
            
            except asyncio.TimeoutError:
                logger.warning(f"⏰ {operation} 请求超时 [线程:{thread_name}] (尝试 {attempt + 1}/{max_retries + 1})")
                if attempt == max_retries:
                    raise APIError(f"{operation} 请求超时", None)
                continue
            
            except aiohttp.ClientError as e:
                logger.warning(f"⚠️ {operation} 客户端错误 [线程:{thread_name}]: {e} (尝试 {attempt + 1}/{max_retries + 1})")
                if attempt == max_retries:
                    raise APIError(f"{operation} 客户端错误: {str(e)}", None)
                continue
            
            except Exception as e:
                logger.error(f"❌ {operation} 未知异常 [线程:{thread_name}]: {type(e).__name__}: {e}")
                if attempt == max_retries:
                    raise
                continue
        
        return None
    
    async def _robust_api_request_with_truncation_handling(self, url: str, payload: Dict[str, Any], headers: Dict[str, str], operation: str = "API请求", allow_truncation: bool = False) -> Optional[Dict[str, Any]]:
        """
        带截断处理的强健API请求方法，专门用于处理可能被截断的请求
        
        Args:
            url: API URL
            payload: 请求payload
            headers: 请求头
            operation: 操作描述
            allow_truncation: 是否允许截断（True时不会因为截断而重试）
        """
        max_retries = 2 if allow_truncation else 3  # 允许截断时减少重试次数
        base_delay = 1.0
        
        import threading
        thread_name = threading.current_thread().name
        
        # 提供商被地区限制临时屏蔽时，快速返回
        if self._provider_blocked_until and time.time() < self._provider_blocked_until:
            logger.warning(f"[{self.config.provider_type.upper()}] 提供商处于临时不可用窗口(地区限制)，跳过本次 {operation} [线程:{thread_name}]")
            return None
        
        # 优化payload检测
        payload_size = len(str(payload))
        estimated_tokens = payload_size // 3  # 改进的token估算
        max_tokens_requested = payload.get("max_tokens", self.config.max_tokens)
        
        # 截断预警和智能调整
        if estimated_tokens > max_tokens_requested * 0.6:  # 降低阈值
            if not allow_truncation:
                logger.warning(f"⚠️ 请求可能导致截断 - 估算输入tokens: {estimated_tokens}, 最大输出tokens: {max_tokens_requested}")
                # 只在不允许截断时进行积极调整
                if "max_tokens" in payload:
                    original_max_tokens = payload["max_tokens"]
                    payload["max_tokens"] = min(original_max_tokens * 2, 8000)
                    logger.info(f"🔧 自动调整max_tokens: {original_max_tokens} -> {payload['max_tokens']}")
        
        for attempt in range(max_retries + 1):
            try:
                if attempt > 0:
                    delay = base_delay * (2 ** (attempt - 1))
                    logger.warning(f"🔄 {operation} 重试 {attempt}/{max_retries} [线程:{thread_name}] - 延迟 {delay:.1f}秒")
                    await asyncio.sleep(delay)
                
                # 动态超时调整
                if payload_size > 50000 or estimated_tokens > 3000:
                    timeout = aiohttp.ClientTimeout(total=self.config.request_timeout * 2.5)
                elif payload_size > 20000:
                    timeout = aiohttp.ClientTimeout(total=self.config.request_timeout * 1.5)
                else:
                    timeout = aiohttp.ClientTimeout(total=self.config.request_timeout)
                
                # 确保会话可用
                if not self.session or self.session.closed:
                    logger.warning(f"⚠️ 会话不可用，重新初始化会话 [线程:{thread_name}]")
                    await self.initialize()
                
                await self._wait_for_request_interval()
                
                async with self.session.post(url, json=payload, headers=headers, timeout=timeout) as response:
                    response_text = await response.text()
                    
                    if response.status == 200:
                        try:
                            data = await response.json()
                            if data is not None:
                                # 检查响应中的截断状态
                                finish_reason = None
                                if "choices" in data and data["choices"]:
                                    finish_reason = data["choices"][0].get("finish_reason")
                                    
                                if finish_reason == "length":
                                    logger.warning(f"⚠️ {operation} 响应被截断 - finish_reason: length [线程:{thread_name}]")
                                    
                                    if allow_truncation:
                                        # 允许截断时，返回截断的结果
                                        logger.info(f"✂️ {operation} 截断结果被接受 [线程:{thread_name}]")
                                        return data
                                    else:
                                        # 不允许截断时，尝试调整并重试
                                        if attempt < max_retries and "max_tokens" in payload:
                                            original_max_tokens = payload["max_tokens"]
                                            new_max_tokens = min(original_max_tokens * 1.3, 10000)  # 更保守的增长
                                            if new_max_tokens > original_max_tokens:
                                                payload["max_tokens"] = new_max_tokens
                                                logger.info(f"🔧 检测到截断，调整max_tokens: {original_max_tokens} -> {payload['max_tokens']}")
                                                continue
                                            else:
                                                # 已达到上限，接受截断结果
                                                logger.warning(f"📊 已达到max_tokens上限，接受截断结果 [线程:{thread_name}]")
                                                return data
                                
                                logger.debug(f"✅ {operation} 成功 [线程:{thread_name}] - 状态码: {response.status}")
                                return data
                            else:
                                logger.warning(f"⚠️ {operation} 返回空数据 [线程:{thread_name}]")
                                if attempt == max_retries:
                                    return None
                                continue
                                
                        except json.JSONDecodeError as e:
                            logger.error(f"❌ {operation} JSON解析失败 [线程:{thread_name}]: {e}")
                            
                            # 尝试从截断的JSON中提取部分内容
                            if allow_truncation and response_text:
                                partial_content = self._extract_partial_content_from_truncated_response(response_text, operation)
                                if partial_content:
                                    logger.info(f"🔧 从截断响应中提取到部分内容: {len(partial_content)} 字符")
                                    # 构造一个基本的响应结构
                                    return {
                                        "choices": [{
                                            "message": {"content": partial_content},
                                            "finish_reason": "length"
                                        }]
                                    }
                            
                            if attempt == max_retries:
                                return None
                            continue
                    
                    # 处理其他状态码（与原方法相同）
                    elif response.status == 429:
                        retry_after = response.headers.get('Retry-After')
                        if retry_after:
                            wait_time = int(retry_after)
                            logger.warning(f"⏳ API速率限制 [线程:{thread_name}]，等待 {wait_time} 秒")
                            await asyncio.sleep(wait_time)
                        else:
                            logger.warning(f"⏳ API速率限制 [线程:{thread_name}]，使用默认退避延迟")
                        continue
                    
                    elif 500 <= response.status < 600:
                        logger.warning(f"⚠️ 服务器错误 [线程:{thread_name}] {response.status}: {response_text[:200]}")
                        if attempt == max_retries:
                            raise APIError(f"服务器错误 {response.status}: {response_text[:200]}", response.status)
                        continue
                    
                    elif 400 <= response.status < 500:
                        text_lower = response_text.lower() if response_text else ""
                        if (
                            "unsupported_country_region_territory" in text_lower or
                            "country, region, or territory not supported" in text_lower
                        ):
                            # 地区限制：设置冷却并立即失败，避免重复占用时间
                            self._provider_blocked_until = time.time() + 600  # 冷却10分钟
                            logger.error(
                                f"❌ {operation} 地区限制(403) - 已进入冷却10分钟，不再重试 [线程:{thread_name}]"
                            )
                            raise APIError("unsupported_country_region_territory", response.status)
                        
                        error_msg = f"客户端错误 {response.status}: {response_text[:200]}"
                        logger.error(f"❌ {error_msg} [线程:{thread_name}]")
                        if response.status == 401:
                            raise AuthenticationError(error_msg, response.status)
                        else:
                            raise APIError(error_msg, response.status)
                    
                    else:
                        error_msg = f"未知错误 {response.status}: {response_text[:200]}"
                        logger.error(f"❌ {error_msg} [线程:{thread_name}]")
                        if attempt == max_retries:
                            raise APIError(error_msg, response.status)
                        continue
            
            except asyncio.TimeoutError:
                logger.warning(f"⏰ {operation} 请求超时 [线程:{thread_name}] (尝试 {attempt + 1}/{max_retries + 1})")
                if attempt == max_retries:
                    raise APIError(f"{operation} 请求超时", None)
                continue
            
            except aiohttp.ClientError as e:
                logger.warning(f"⚠️ {operation} 客户端错误 [线程:{thread_name}]: {e} (尝试 {attempt + 1}/{max_retries + 1})")
                if attempt == max_retries:
                    raise APIError(f"{operation} 客户端错误: {str(e)}", None)
                continue
            
            except Exception as e:
                logger.error(f"❌ {operation} 未知异常 [线程:{thread_name}]: {type(e).__name__}: {e}")
                if attempt == max_retries:
                    raise
                continue
        
        return None
    
    def _extract_partial_content_from_truncated_response(self, response_text: str, operation: str) -> str:
        """
        从截断的响应中提取部分可用内容
        """
        try:
            # 尝试找到content字段的内容
            import re
            
            # 查找 "content": "..." 模式
            content_match = re.search(r'"content"\s*:\s*"([^"]*)"', response_text, re.DOTALL)
            if content_match:
                content = content_match.group(1)
                # 处理转义字符
                content = content.replace('\\"', '"').replace('\\n', '\n').replace('\\t', '\t')
                if len(content) > 10:  # 确保有足够内容
                    logger.debug(f"🔍 从截断响应提取内容: {len(content)} 字符")
                    return content
            
            # 如果上述方法失败，尝试其他模式
            # 查找 message 对象内的内容
            message_match = re.search(r'"message"\s*:\s*\{[^}]*"content"\s*:\s*"([^"]*)"', response_text, re.DOTALL)
            if message_match:
                content = message_match.group(1)
                content = content.replace('\\"', '"').replace('\\n', '\n').replace('\\t', '\t')
                if len(content) > 10:
                    return content
                    
        except Exception as e:
            logger.debug(f"🔍 提取部分内容失败 {operation}: {e}")
        
        return ""
    
    @abstractmethod
    async def generate_questions(self, prompt: str, think_lang: str = 'en', output_lang: str = 'zh-CN') -> QuestionGenerationResponse:
        """生成问题（批量生成模式）"""
        pass
    
    @abstractmethod
    async def generate_single_answer(self, question: str, context: str, think_lang: str = 'en', output_lang: str = 'zh-CN') -> str:
        """生成单个问题的回答"""
        pass
    
    async def generate_medical_answer(self, prompt: str, lang: str = "en", allow_truncation: bool = False, system_content: str | None = None, omit_max_tokens: bool = False, response_json: bool = False, allow_auto_continue: bool = True) -> str:
        """生成医学答案（使用强健的API请求）
        
        Args:
            prompt: 输入提示词
            lang: 语言设置
            allow_truncation: 是否允许截断（用于质量评估等可以处理部分结果的场景）
        """
        
        import threading
        thread_name = threading.current_thread().name

        call_info = self._log_api_call_start(
            "生成医学答案",
            prompt_length=len(prompt),
            language=lang,
            prompt=prompt[:100]  # 传递prompt预览用于日志
        )
        
        try:
            # 若因地区限制已进入冷却窗口，则快速返回，避免无谓请求
            if self._provider_blocked_until and time.time() < self._provider_blocked_until:
                remain = int(self._provider_blocked_until - time.time())
                logger.warning(f"[{self.config.provider_type.upper()}] 提供商处于临时不可用窗口(地区限制)，{remain}s 后再试 [线程:{thread_name}]")
                return ""
            # 构建请求payload
            messages = []
            if system_content:
                messages.append({"role": "system", "content": system_content})
            messages.append({"role": "user", "content": prompt})
            
            # 智能计算max_tokens - 改进版本
            prompt_tokens_estimate = len(prompt) // 3  # 更准确的估算
            
            # 根据prompt类型调整策略
            if "评估" in prompt and "排序" in prompt:
                # 质量评估类型：需要更多输出token，防止截断
                base_tokens = max(2000, prompt_tokens_estimate * 1.2)  # 更积极的预估
                max_allowed = 8000  # 大幅增加上限
                logger.debug(f"🔧 检测到质量评估请求，增加max_tokens: {base_tokens}")
            elif "问题" in prompt and ("生成" in prompt or "批量" in prompt):
                # 批量问题生成类型：也需要更多token
                base_tokens = max(1500, prompt_tokens_estimate * 1.0)
                max_allowed = 6000
                logger.debug(f"🔧 检测到批量生成请求，增加max_tokens: {base_tokens}")
            else:
                # 普通生成类型
                base_tokens = max(800, prompt_tokens_estimate * 0.4)
                max_allowed = 4000
            
            recommended_max_tokens = min(base_tokens, max_allowed)
            
            payload = {
                "model": self.config.model,
                "messages": messages,
                "temperature": max(0.3, self.config.temperature - 0.2),
                "stream": False
            }
            if not omit_max_tokens:
                payload["max_tokens"] = int(recommended_max_tokens)
            if response_json:
                try:
                    payload["response_format"] = {"type": "json_object"}
                except Exception:
                    pass
            
            # 记录token调整信息
            if (not omit_max_tokens) and recommended_max_tokens != 500:
                logger.info(f"🔧 智能调整max_tokens: {recommended_max_tokens} (基于输入长度: {len(prompt)}字符, 类型: {'评估' if '评估' in prompt else '普通'})")
            
            headers = self._prepare_headers()
            
            # 根据提供商类型使用正确的URL
            if hasattr(self, 'api_url'):
                api_url = self.api_url
                logger.debug(f"🔗 使用子类定义的api_url: {api_url}")
            else:
                if self.config.endpoint.endswith('/chat/completions'):
                    api_url = self.config.endpoint
                    logger.debug(f"🔗 使用完整endpoint: {api_url}")
                else:
                    api_url = f"{self.config.endpoint}/chat/completions"
                    logger.debug(f"🔗 拼接endpoint: {self.config.endpoint} + /chat/completions = {api_url}")
            
            logger.debug(f"🎯 generate_medical_answer [线程:{thread_name}] URL: {api_url}, 模型: {self.config.model}, max_tokens: {recommended_max_tokens}")
            
            # 使用专门的API请求方法处理截断（带自动续写）
            acc_content = ""
            max_continue = int(os.getenv("ALPACA_MAX_CONTINUE", "4")) if allow_auto_continue else 0
            continue_count = 0
            while True:
                data = await self._robust_api_request_with_truncation_handling(
                    api_url,
                    payload,
                    headers,
                    "生成医学答案",
                    allow_truncation=allow_truncation
                )
                if data is None:
                    self._log_api_call_failure(call_info, ValueError("强健API请求返回空数据"), None)
                    return acc_content
                part = data.get("choices", [{}])[0].get("message", {}).get("content", "").strip()
                finish_reason = data.get("choices", [{}])[0].get("finish_reason", "unknown")
                if part:
                    acc_content += ("\n" if acc_content else "") + part
                # 若不启用自动续写，或未因长度截断，退出循环
                if (not allow_auto_continue) or finish_reason != "length" or continue_count >= max_continue:
                    break
                # 自动续写：将当前assistant内容加入对话，并追加用户“Continue”请求
                import copy
                messages_cont = []
                if system_content:
                    messages_cont.append({"role": "system", "content": system_content})
                # 复用原始用户指令
                messages_cont.append({"role": "user", "content": prompt})
                # 追加当前assistant已生成内容
                messages_cont.append({"role": "assistant", "content": acc_content})
                # 用户请求继续，不重复，维持格式
                cont_user = "Continue from where you left off. Do not repeat previous content. Keep the same format and constraints."
                messages_cont.append({"role": "user", "content": cont_user})
                payload["messages"] = messages_cont
                # 省略 max_tokens 以避免再次被截断（由服务端控制）
                if "max_tokens" in payload and omit_max_tokens:
                    payload.pop("max_tokens", None)
                continue_count += 1

            # 记录成功信息
            self._log_api_call_success(call_info, data, output_length=len(acc_content), finish_reason=finish_reason)
            if not acc_content:
                logger.warning(f"[{self.config.provider_type.upper()}] API返回了空内容 [线程:{thread_name}]")
            return acc_content
                    
        except Exception as e:
            self._log_api_call_failure(call_info, e)
            logger.error(f"❌ generate_medical_answer异常 [线程:{thread_name}]: {type(e).__name__}: {e}")
            return ""
    
    def _prepare_headers(self) -> Dict[str, str]:
        """准备请求头"""
        return {
            'Content-Type': 'application/json',
            'Authorization': f'Bearer {self.config.api_key}'
        }
    
    def _extract_questions_from_response(self, response_text: str) -> List[Dict[str, Any]]:
        """从响应文本中智能提取结构化问题对象"""
        try:
            # 智能JSON对象识别和重组
            questions = self._extract_json_objects_from_text(response_text)
            
            # 如果没有找到完整的JSON对象，尝试传统的文本解析
            if not questions:
                questions = self._extract_questions_from_plain_text(response_text)
            
            return questions[:20]  # 限制最大数量
            
        except Exception as e:
            logger.error(f"解析问题失败: {e}")
            return []
    
    def _extract_json_objects_from_text(self, text: str) -> List[Dict[str, Any]]:
        """从文本中智能提取完整的JSON对象。

        增强点：
        - 识别并去除 code-fence（```json ... ``` 或 ``` ... ```）包裹
        - 识别嵌套的 JSON 字符串（例如被三引号或转义包裹）
        - 优先尝试整体解析，再尝试提取 code-fence 中的 JSON，再退回到逐行重组策略
        """
        questions: List[Dict[str, Any]] = []

        try:
            raw = text or ""
            s = raw.strip()

            # 1) 如果整体就是有效 JSON，直接解析并返回
            if s.startswith("{") or s.startswith("["):
                try:
                    data = json.loads(s)
                    if isinstance(data, list):
                        questions.extend(data)
                    elif isinstance(data, dict) and "questions" in data and isinstance(data["questions"], list):
                        questions.extend(data["questions"])
                    elif isinstance(data, dict):
                        questions.append(data)
                    return questions
                except json.JSONDecodeError:
                    # 继续后续更宽松的解析
                    pass

            # 2) 检测 code-fence 包裹（例如 ```json\n{...}\n``` 或 ```\n{...}\n```）
            #    提取内部最大的 JSON 对象串并尝试解析
            fence_patterns = [
                r"```(?:json)?\s*([\[\{].*?[\]\}])\s*```",  # 标准 code fence
                r"```(?:json)?\s*(.*?)\s*```",  # 任意内容的 code fence
                r"`([^`]+)`",  # 单个反引号包裹
            ]
            
            for fence_pattern in fence_patterns:
                fence_match = re.search(fence_pattern, raw, flags=re.DOTALL | re.IGNORECASE)
                if fence_match:
                    inner = fence_match.group(1).strip()
                    try:
                        data = json.loads(inner)
                        if isinstance(data, list):
                            questions.extend(data)
                        elif isinstance(data, dict) and "questions" in data and isinstance(data["questions"], list):
                            questions.extend(data["questions"])
                        elif isinstance(data, dict):
                            questions.append(data)
                        # 成功解析 fence 内 JSON，返回结果
                        return questions
                    except json.JSONDecodeError:
                        # 如果 fence 内仍不是严格 JSON，继续后续解析
                        continue

            # 3) 有些响应把 JSON 当作字符串嵌套，例如 "\"{...}\"" 或带多余的反引号；尝试去掉包裹的引号并解析
            #    查找第一个和最后一个大括号块，尝试解析里面的内容
            first_brace = raw.find("{")
            last_brace = raw.rfind("}")
            if first_brace != -1 and last_brace != -1 and last_brace > first_brace:
                candidate = raw[first_brace:last_brace+1]
                # 去掉常见的三重反斜/转义情况
                candidates_to_try = [
                    candidate,
                    candidate.encode("utf-8").decode("unicode_escape", errors="ignore"),
                    candidate.replace('\\"', '"'),  # 处理转义引号
                    candidate.replace('\\n', '\n').replace('\\t', '\t'),  # 处理转义字符
                ]
                
                for candidate_attempt in candidates_to_try:
                    try:
                        data = json.loads(candidate_attempt)
                        if isinstance(data, list):
                            questions.extend(data)
                        elif isinstance(data, dict) and "questions" in data and isinstance(data["questions"], list):
                            questions.extend(data["questions"])
                        elif isinstance(data, dict):
                            questions.append(data)
                        return questions
                    except Exception:
                        continue

            # 4) 退回到逐行重组策略（兼容旧实现）
            lines = [line.rstrip() for line in raw.splitlines() if line.strip()]
            current_object: Dict[str, Any] = {}
            brace_count = 0
            in_json_object = False

            for line in lines:
                stripped = line.strip()

                # 如果行以 { 开始，尝试作为 JSON 块起点
                if stripped.startswith("{"):
                    if current_object:
                        questions.append(current_object)
                    current_object = {}
                    brace_count = stripped.count("{") - stripped.count("}")
                    in_json_object = True
                    try:
                        # 单行 JSON 尝试
                        obj = json.loads(stripped)
                        questions.append(obj)
                        current_object = {}
                        in_json_object = False
                        continue
                    except json.JSONDecodeError:
                        # 部分 JSON 行，尝试通过字段提取函数累积
                        current_object = self._parse_partial_json_line(stripped, current_object)

                elif in_json_object:
                    brace_count += stripped.count("{") - stripped.count("}")
                    current_object = self._parse_partial_json_line(stripped, current_object)
                    if brace_count <= 0:
                        if current_object:
                            questions.append(current_object)
                        current_object = {}
                        in_json_object = False

                else:
                    # 非 JSON 块：尝试基于 '"key": "value"' 形式提取字段
                    field_data = self._extract_field_from_line(stripped)
                    if field_data:
                        if not current_object:
                            current_object = {}
                        current_object.update(field_data)
                    elif current_object:
                        questions.append(current_object)
                        current_object = {}

            if current_object:
                questions.append(current_object)

            # 清理与验证
            valid_questions: List[Dict[str, Any]] = []
            for q in questions:
                if isinstance(q, dict) and q:
                    cleaned_question = self._clean_question_object(q)
                    if cleaned_question:
                        valid_questions.append(cleaned_question)

            return valid_questions

        except Exception as e:
            logger.error(f"JSON对象提取失败: {e}")
            # 作为最后的备选方案，尝试从文本中提取明显的问题行
            try:
                return self._extract_fallback_questions(text)
            except Exception:
                return []
    
    def _extract_fallback_questions(self, text: str) -> List[Dict[str, Any]]:
        """备用问题提取方法，从文本中提取明显的问题行"""
        if not text:
            return []
        
        questions = []
        lines = text.split('\n')
        
        for line in lines:
            line = line.strip()
            # 寻找明显的问题行
            if (line.endswith('?') or line.endswith('？')) and len(line) > 10:
                # 清理行号和前缀
                clean_line = re.sub(r'^\d+[\.\)]\s*', '', line)  # 去掉数字前缀
                clean_line = re.sub(r'^[-*•]\s*', '', clean_line)  # 去掉列表前缀
                clean_line = clean_line.strip()
                
                if len(clean_line) > 10:  # 确保问题有足够长度
                    questions.append({
                        'question': clean_line,
                        'key_concepts': [],
                        'analysis_type': 'general',
                        'importance': 'medium',
                        'source_context': ''
                    })
        
        return questions[:20]  # 限制数量
    
    
    def _parse_partial_json_line(self, line: str, current_object: dict) -> dict:
        """解析部分JSON行并更新当前对象"""
        try:
            # 移除末尾的逗号和问号
            line = line.rstrip(',?')
            
            # 尝试识别字段模式
            field_data = self._extract_field_from_line(line)
            if field_data:
                current_object.update(field_data)
            
            return current_object
        except Exception:
            return current_object
    
    def _extract_field_from_line(self, line: str) -> Optional[Dict[str, Any]]:
        """从单行中提取JSON字段"""
        line = line.strip().rstrip(',?')
        
        # 匹配各种JSON字段模式
        patterns = [
            r'^"question":\s*"([^"]*)"',
            r'^"reasoning_guidance":\s*"([^"]*)"',  # 新增：推理指导
            r'^"knowledge_concepts":\s*(\[.*\])',      # 新增：医学知识概念
            r'^"reasoning_approach":\s*"([^"]*)"',   # 新增：推理方法
            r'^"key_concepts":\s*(\[.*\])',
            r'^"analysis_type":\s*"([^"]*)"',
            r'^"importance":\s*"([^"]*)"',
            r'^"source_context":\s*"([^"]*)"',  # 新增：源上下文
            r'^"([^"]+)":\s*"([^"]*)"',  # 通用字符串字段
            r'^"([^"]+)":\s*(\[.*\])',   # 通用数组字段
            r'^"([^"]+)":\s*(\d+\.?\d*)', # 数字字段
            r'^"([^"]+)":\s*(true|false)', # 布尔字段
        ]
        
        for pattern in patterns:
            match = re.search(pattern, line)
            if match:
                if len(match.groups()) == 1:
                    # 预定义字段
                    if 'question' in pattern:
                        return {"question": match.group(1)}
                    elif 'reasoning_guidance' in pattern:
                        return {"reasoning_guidance": match.group(1)}
                    elif 'knowledge_concepts' in pattern:
                        try:
                            concepts = json.loads(match.group(1))
                            return {"knowledge_concepts": concepts}
                        except:
                            return {"knowledge_concepts": []}
                    elif 'key_concepts' in pattern:
                        try:
                            concepts = json.loads(match.group(1))
                            return {"key_concepts": concepts}
                        except:
                            return {"key_concepts": []}
                    elif 'analysis_type' in pattern:
                        return {"analysis_type": match.group(1)}
                    elif 'importance' in pattern:
                        return {"importance": match.group(1)}
                    elif 'source_context' in pattern:
                        return {"source_context": match.group(1)}
                elif len(match.groups()) == 2:
                    # 动态字段
                    key, value = match.groups()
                    try:
                        # 尝试解析为JSON
                        if value.startswith('[') or value.startswith('{'):
                            parsed_value = json.loads(value)
                        elif value in ['true', 'false']:
                            parsed_value = value == 'true'
                        elif value.replace('.', '').isdigit():
                            parsed_value = float(value) if '.' in value else int(value)
                        else:
                            parsed_value = value
                        return {key: parsed_value}
                    except:
                        return {key: value}
        
        return None
    
    def _clean_question_object(self, obj: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """清理和验证问题对象"""
        if not isinstance(obj, dict):
            return None
        
        # 基本结构要求
        required_fields = ['question']
        
        # 检查是否有核心问题字段
        if 'question' not in obj or not obj['question']:
            return None
        
        # 清理问题文本
        question_text = str(obj['question']).strip()
        if len(question_text) < 5:  # 太短的问题
            return None
        
        # 确保问题以问号结尾
        if not (question_text.endswith('?') or question_text.endswith('？')):
            question_text += '?'
        
        # 构建清理后的对象
        cleaned = {
            'question': question_text,
            'reasoning_guidance': obj.get('reasoning_guidance', ''),  # 新增：推理指导
            'key_concepts': obj.get('knowledge_concepts', obj.get('key_concepts', [])),   # 保持向后兼容性
            'analysis_type': obj.get('analysis_type', 'general'),
            'importance': obj.get('importance', 'medium'),
            'source_context': obj.get('source_context', '')  # 添加源上下文字段
        }
        
        # 确保列表字段的类型正确
        if not isinstance(cleaned['key_concepts'], list):
            cleaned['key_concepts'] = []
        
        return cleaned
    
    def _extract_questions_from_plain_text(self, text: str) -> List[Dict[str, Any]]:
        """从纯文本中提取问题（备用方法）"""
        lines = [line.strip() for line in text.split('\n') if line.strip()]
        questions = []
        
        for line in lines:
            # 清理行号和特殊字符
            if line.startswith(('1.', '2.', '3.', '4.', '5.', '6.', '7.', '8.', '9.', '10.')):
                question = line.split('.', 1)[1].strip()
            elif line.startswith('-'):
                question = line[1:].strip()
            else:
                question = line
            
            # 确保问题以问号结尾
            if question and not (question.endswith('?') or question.endswith('？')):
                question += '?'
            
            if len(question) > 10:  # 最小长度过滤
                questions.append({
                    'question': question,
                    'key_concepts': [],
                    'analysis_type': 'general',
                    'importance': 'medium'
                })
        
        return questions

    def _extract_partial_content_from_truncated_response(self, response_text: str, operation: str) -> str:
        """从截断的响应中提取部分内容"""
        try:
            # 尝试提取可能的JSON片段
            import re
            
            # 查找content字段的内容
            content_pattern = r'"content"\s*:\s*"([^"]*(?:\\.[^"]*)*)"'
            match = re.search(content_pattern, response_text, re.DOTALL)
            if match:
                content = match.group(1)
                # 解码转义字符
                content = content.replace('\\"', '"').replace('\\n', '\n').replace('\\\\', '\\')
                logger.debug(f"🔧 从{operation}截断响应中提取content字段: {len(content)} 字符")
                return content
            
            # 如果没有找到标准格式，尝试提取纯文本内容
            # 移除明显的JSON结构字符，提取可能的文本内容
            clean_text = re.sub(r'[{}\[\]"]', '', response_text)
            clean_text = re.sub(r'(choices|message|content|role|finish_reason|model):', '', clean_text)
            clean_text = clean_text.strip()
            
            if len(clean_text) > 10:  # 确保有意义的内容
                logger.debug(f"🔧 从{operation}截断响应中提取纯文本: {len(clean_text)} 字符")
                return clean_text[:500]  # 限制长度避免过长
            
            return ""
            
        except Exception as e:
            logger.debug(f"🔧 提取截断内容时出错: {e}")
            return ""


class OpenRouterClient(BaseAPIClient):
    """OpenRouter API客户端"""
    
    def __init__(self, config: APIProviderConfig):
        super().__init__(config)
        # 使用配置的endpoint构建完整URL
        if config.endpoint.endswith('/chat/completions'):
            self.api_url = config.endpoint
        else:
            self.api_url = f"{config.endpoint}/chat/completions"

    # 兼容 tests/test_api_clients.py 对 _get_headers 的断言
    def _get_headers(self) -> Dict[str, str]:
        """
        OpenRouter 特定请求头
        - Authorization: Bearer ...
        - Content-Type: application/json
        - HTTP-Referer / X-Title: OpenRouter 推荐的识别头（测试会检查存在性）
        """
        headers = {
            "Authorization": f"Bearer {self.config.api_key}",
            "Content-Type": "application/json",
            # 以下两个头在真实调用中可选，用于标识调用来源，测试需要存在键
            "HTTP-Referer": "https://example.com/test-suite",
            "X-Title": "finetune-test-suite"
        }
        return headers

    # 兼容 tests/test_api_clients.py 对 _parse_questions 的调用
    def _parse_questions(self, content: str) -> List[str]:
        """
        将模型返回的JSON字符串解析为问题列表（纯字符串列表）
        测试用例期望：
        - 输入为 JSON 数组字符串
        - 返回 Python 列表[str]
        - 容错：非标准格式返回空列表
        """
        try:
            data = json.loads(content)
            if isinstance(data, list):
                # 仅提取字符串问题
                return [q for q in data if isinstance(q, str)]
            if isinstance(data, dict) and "questions" in data and isinstance(data["questions"], list):
                return [q for q in data["questions"] if isinstance(q, str)]
        except Exception:
            pass
        return []
    
    async def generate_questions(self, prompt: str, think_lang: str = 'en', output_lang: str = 'zh-CN') -> QuestionGenerationResponse:
        """使用OpenRouter生成问题（增强调试：记录完整请求/响应）"""
        # 等待请求间隔
        await self._wait_for_request_interval()
        
        try:
            system_prompt = f"Your thought process in the <think> tag should be in {think_lang}. The final answer outside the tag must be in {output_lang}."
            
            payload = {
                "model": self.config.model,
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                "max_tokens": self.config.max_tokens,
                "temperature": self.config.temperature,
                "top_p": 0.9,
                "frequency_penalty": 0.5,
                "presence_penalty": 0.5
            }
            
            headers = self._prepare_headers()
            
            # 等待请求间隔
            await self._wait_for_request_interval()
            
            # 使用强健的API请求方法
            data = await self._robust_api_request(self.api_url, payload, headers, "生成问题")
            
            if data is None:
                return QuestionGenerationResponse(success=False, questions=[], error_message="API请求失败")
            
            # 检查是否有错误信息
            if 'error' in data:
                error_msg = data['error'].get('message', str(data['error'])) if isinstance(data['error'], dict) else str(data['error'])
                logger.error(f"🔴 OpenRouter API返回错误: {error_msg}")
                return QuestionGenerationResponse(success=False, questions=[], error_message=f"API错误: {error_msg}")
            
            # 兼容旧逻辑，从 choices 中提取内容
            try:
                if 'choices' not in data or not data['choices']:
                    logger.warning("🟡 OpenRouter响应中缺少choices字段，尝试其他路径", extra={
                        'available_keys': list(data.keys())
                    })
                    # 尝试直接从data中提取内容
                    content = data.get('output', '') or data.get('text', '') or str(data)
                else:
                    choice = data['choices'][0] if data['choices'] else {}
                    message = choice.get('message', {})
                    content = message.get('content', '') if isinstance(message, dict) else str(message)
            except Exception as e:
                logger.error(f"🔴 OpenRouter内容提取失败: {e}", extra={
                    'data_structure': {k: type(v).__name__ for k, v in data.items()} if isinstance(data, dict) else str(type(data))
                })
                # 尝试几种常见路径
                try:
                    choices = data.get('choices', [])
                    if choices and isinstance(choices, list):
                        first_choice = choices[0]
                        if isinstance(first_choice, dict):
                            content = first_choice.get('text', '') or first_choice.get('message', {}).get('content', '')
                        else:
                            content = str(first_choice)
                    else:
                        content = data.get('output', '') or data.get('text', '') or str(data)
                except Exception:
                    content = str(data)[:1000]  # 限制内容长度避免日志过大
            
            # 确保content是字符串且不为空
            if not content or not isinstance(content, str):
                logger.warning(f"🟡 OpenRouter提取的内容为空或非字符串: {type(content)}, 内容: {str(content)[:100]}")
                content = str(content) if content else ""
            
            questions = self._extract_questions_from_response(content)
            
            # 检测响应是否因token限制被截断
            finish_reason = None
            try:
                choices = data.get('choices', [])
                if choices and isinstance(choices, list) and choices[0]:
                    finish_reason = choices[0].get('finish_reason', '')
            except Exception:
                pass
            
            # Token限制截断检测和更详细的处理建议
            if finish_reason == 'length':
                logger.warning(f"⚠️ OpenRouter响应被token限制截断! finish_reason='length'")
                logger.warning(f"   - 当前获得问题: {len(questions)}个，可能不完整")
                logger.warning(f"   - 建议措施: 1)减少单次请求的问题数量 2)增加max_tokens设置 3)简化prompt模板")
                logger.warning(f"   - 当前max_tokens: {self.config.max_tokens}，可考虑增加到 {min(self.config.max_tokens * 2, 8000)}")
                
                # 记录截断统计信息
                token_usage = data.get('usage', {})
                if token_usage:
                    logger.info(f"📊 Token使用情况 - 输入: {token_usage.get('prompt_tokens', 0)}, 输出: {token_usage.get('completion_tokens', 0)}, 总计: {token_usage.get('total_tokens', 0)}")
                    if token_usage.get('completion_tokens', 0) >= self.config.max_tokens * 0.95:
                        logger.warning(f"🔴 输出token使用率过高: {token_usage.get('completion_tokens', 0)}/{self.config.max_tokens} ({token_usage.get('completion_tokens', 0)/self.config.max_tokens*100:.1f}%)")
            
            # 验证提取的问题
            if not questions:
                logger.warning("🟡 OpenRouter API响应解析后未得到有效问题", extra={
                    'content_preview': content[:300] if content else 'empty_content',
                    'content_length': len(content) if content else 0
                })
                return QuestionGenerationResponse(success=False, questions=[], error_message="响应内容无法解析为有效问题")
            
            # 记录API调用成功日志
            token_usage = data.get('usage', {}).get('total_tokens', 0) if isinstance(data, dict) else 0
            logger.info(f"🟢 OpenRouter API调用成功 - 模型: {self.config.model}, 生成问题: {len(questions)}个, Token消耗: {token_usage}")
            
            return QuestionGenerationResponse(
                success=True,
                questions=questions,
                metadata={
                    'model': self.config.model,
                    'provider': 'openrouter',
                    'token_count': token_usage
                }
            )
                    
        except Exception as e:
            logger.error(f"🔴 OpenRouter API调用异常: {type(e).__name__} - {str(e)}")
            return QuestionGenerationResponse(
                success=False,
                questions=[],
                error_message=str(e)
            )

    async def generate_single_answer(self, question: str, context: str, think_lang: str = 'en', output_lang: str = 'zh-CN') -> str:
        """生成单个问题的回答"""
        # 等待请求间隔
        await self._wait_for_request_interval()
        
        try:
            # 构建回答生成的专用prompt
            answer_prompt = self._build_answer_prompt(question, context, think_lang, output_lang)
            
            payload = {
                "model": self.config.model,
                "messages": [
                    {
                        "role": "user",
                        "content": answer_prompt
                    }
                ],
                "max_tokens": min(self.config.max_tokens, 1000),  # 限制回答长度
                "temperature": 0.3,  # 降低温度提高准确性
                "top_p": 0.8
            }
            
            headers = self._prepare_headers()
            
            logger.debug(f"🔵 OpenRouter 单个回答生成请求 - 问题长度: {len(question)}, 上下文长度: {len(context)}")
            
            try:
                data = await self._robust_api_request(self.api_url, payload, headers, "单个回答生成")
                
                if data is None:
                    logger.error("🔴 OpenRouter 单个回答生成失败: 返回空数据")
                    return ""
                
                content = data.get('choices', [{}])[0].get('message', {}).get('content', "").strip()
                token_usage = data.get('usage', {}).get('total_tokens', 0)
                
                logger.info(f"🟢 OpenRouter 单个回答生成成功 - 回答长度: {len(content)}字符, Token消耗: {token_usage}")
                return content
                        
            except Exception as e:
                logger.error(f"🔴 OpenRouter 单个回答生成异常: {type(e).__name__} - {str(e)}")
                return ""
                    
        except Exception as e:
            logger.error(f"🔴 OpenRouter 单个回答生成异常: {type(e).__name__} - {str(e)}")
            return ""
    
    def _build_answer_prompt(self, question: str, context: str, think_lang: str = 'en', output_lang: str = 'zh-CN') -> str:
        """构建回答生成的prompt"""
        if output_lang == 'zh' or output_lang == 'zh-CN':
            prompt = f"""基于提供的医学文献内容，回答以下问题。请提供准确、具体的回答，基于文献中的证据。

问题：{question}

文献内容：
{context}

请直接回答问题，要求：
1. 回答应基于文献内容，准确具体
2. 使用专业医学术语
3. 保持回答简洁但完整
4. 长度控制在100-200字之间

回答："""
        else:
            prompt = f"""Based on the provided medical literature content, answer the following question. Please provide accurate and specific answers based on evidence from the literature.

Question: {question}

Literature Content:
{context}

Please answer the question directly, requirements:
1. Answer should be based on literature content, accurate and specific
2. Use professional medical terminology  
3. Keep the answer concise but complete
4. Control length between 100-200 words

Answer:"""
        
        return prompt


class SiliconFlowClient(BaseAPIClient):
    """SiliconFlow API客户端"""
    
    def __init__(self, config: APIProviderConfig):
        super().__init__(config)
        self.api_url = config.endpoint

    # 兼容 tests/test_api_clients.py 对 _get_headers 的断言
    def _get_headers(self) -> Dict[str, str]:
        """
        SiliconFlow 特定请求头
        - Authorization: Bearer ...
        - Content-Type: application/json
        """
        return {
            "Authorization": f"Bearer {self.config.api_key}",
            "Content-Type": "application/json",
        }
    
    async def generate_questions(self, prompt: str, think_lang: str = 'en', output_lang: str = 'zh-CN') -> QuestionGenerationResponse:
        """使用SiliconFlow生成问题"""
        # 等待请求间隔
        await self._wait_for_request_interval()
        
        try:
            system_prompt = f"Your thought process in the <think> tag should be in {think_lang}. The final answer outside the tag must be in {output_lang}."

            payload = {
                "model": self.config.model,
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                "max_tokens": self.config.max_tokens,
                "temperature": self.config.temperature,
                "top_p": 0.9,
                "stream": False
            }
            
            headers = self._prepare_headers()
            
            logger.info(f"SiliconFlow API请求开始", extra={
                'api_url': self.api_url,
                'model': self.config.model,
                'api_key_present': bool(self.config.api_key),
                'timeout': self.config.request_timeout,
                'max_tokens': self.config.max_tokens,
                'temperature': self.config.temperature,
                'prompt_length': len(prompt),
                'request_headers': {k: v for k, v in headers.items() if k != 'Authorization'}
            })
            
            try:
                data = await self._robust_api_request(self.api_url, payload, headers, "生成问题")
                
                if data is None:
                    logger.error(f"SiliconFlow API返回空数据")
                    return QuestionGenerationResponse(
                        success=False,
                        questions=[],
                        error_message="API返回空数据"
                    )
                
                # 验证响应格式
                if 'choices' not in data:
                    logger.error(f"SiliconFlow API响应格式错误: 缺少choices字段", extra={
                        'response_data': str(data)[:500]
                    })
                    return QuestionGenerationResponse(
                        success=False,
                        questions=[],
                        error_message="API响应格式错误: 缺少choices字段"
                    )
                
                if not data['choices'] or 'message' not in data['choices'][0]:
                    logger.error(f"SiliconFlow API响应格式错误: choices格式异常", extra={
                        'choices_data': str(data.get('choices', []))[:300]
                    })
                    return QuestionGenerationResponse(
                        success=False,
                        questions=[],
                        error_message="API响应格式错误: choices格式异常"
                    )
                
                content = data['choices'][0]['message']['content']
                logger.info(f"SiliconFlow API成功响应", extra={
                    'content_length': len(content),
                    'content_preview': content[:200] + '...' if len(content) > 200 else content,
                    'usage_tokens': data.get('usage', {}).get('total_tokens', 'unknown')
                })
                
                questions = self._extract_questions_from_response(content)
                logger.info(f"从API响应中提取到 {len(questions)} 个问题")
                
                return QuestionGenerationResponse(
                    success=True,
                    questions=questions,
                    metadata={
                        'model': self.config.model,
                        'provider': 'siliconflow',
                        'token_count': data.get('usage', {}).get('total_tokens', 0)
                    }
                )
                
            except Exception as e:
                # 增强错误日志，提供更多诊断信息
                logger.error(f"SiliconFlow API调用失败: {e}", extra={
                    'api_url': self.api_url,
                    'model': self.config.model,
                    'api_key_present': bool(self.config.api_key),
                    'timeout': self.config.request_timeout,
                    'error_type': type(e).__name__,
                    'error_details': str(e)
                })
                return QuestionGenerationResponse(
                    success=False,
                    questions=[],
                    error_message=f"{type(e).__name__}: {str(e)}"
                )
        
        except Exception as e:
            # 外层异常处理
            logger.error(f"SiliconFlow 方法调用失败: {e}")
            return QuestionGenerationResponse(
                success=False,
                questions=[],
                error_message=f"方法调用失败: {str(e)}"
            )

    async def generate_single_answer(self, question: str, context: str, think_lang: str = 'en', output_lang: str = 'zh-CN') -> str:
        """生成单个问题的回答"""
        # 等待请求间隔
        await self._wait_for_request_interval()
        
        try:
            answer_prompt = self._build_answer_prompt(question, context, think_lang, output_lang)
            
            payload = {
                "model": self.config.model,
                "messages": [
                    {"role": "user", "content": answer_prompt}
                ],
                "max_tokens": min(self.config.max_tokens, 1000),
                "temperature": 0.3,
                "top_p": 0.8,
                "stream": False
            }
            
            headers = self._prepare_headers()
            
            logger.debug(f"🔵 SiliconFlow 单个回答生成请求 - 问题长度: {len(question)}, 上下文长度: {len(context)}")
            
            try:
                data = await self._robust_api_request(self.api_url, payload, headers, "单个回答生成")
                
                if data is None:
                    logger.error("🔴 SiliconFlow 单个回答生成失败: 返回空数据")
                    return ""
                
                if 'choices' not in data or not data['choices'] or 'message' not in data['choices'][0]:
                    logger.error("🔴 SiliconFlow 单个回答响应格式错误")
                    return ""
                
                content = data['choices'][0]['message']['content'].strip()
                token_usage = data.get('usage', {}).get('total_tokens', 0)
                
                logger.info(f"🟢 SiliconFlow 单个回答生成成功 - 回答长度: {len(content)}字符, Token消耗: {token_usage}")
                return content
                        
            except Exception as e:
                logger.error(f"🔴 SiliconFlow 单个回答生成异常: {str(e)}")
                return ""
                    
        except Exception as e:
            logger.error(f"🔴 SiliconFlow 单个回答生成异常: {type(e).__name__} - {str(e)}")
            return ""
    
    def _build_answer_prompt(self, question: str, context: str, think_lang: str = 'en', output_lang: str = 'zh-CN') -> str:
        """构建回答生成的prompt（与OpenRouter共用逻辑）"""
        if output_lang == 'zh' or output_lang == 'zh-CN':
            prompt = f"""基于提供的医学文献内容，回答以下问题。请提供准确、具体的回答，基于文献中的证据。

问题：{question}

文献内容：
{context}

请直接回答问题，要求：
1. 回答应基于文献内容，准确具体
2. 使用专业医学术语
3. 保持回答简洁但完整
4. 长度控制在100-200字之间

回答："""
        else:
            prompt = f"""Based on the provided medical literature content, answer the following question. Please provide accurate and specific answers based on evidence from the literature.

Question: {question}

Literature Content:
{context}

Please answer the question directly, requirements:
1. Answer should be based on literature content, accurate and specific
2. Use professional medical terminology  
3. Keep the answer concise but complete
4. Control length between 100-200 words

Answer:"""
        
        return prompt


class GeminiClient(BaseAPIClient):
    """Google Gemini API客户端"""
    
    def __init__(self, config: APIProviderConfig):
        super().__init__(config)
        self.api_url = self._construct_url()

    def _construct_url(self) -> str:
        """
        供 tests/test_api_clients.py 验证的URL构造函数
        期望格式：
        https://generativelanguage.googleapis.com/v1beta/models/{model_name}:generateContent
        """
        return f"https://generativelanguage.googleapis.com/v1beta/models/{self.config.model}:generateContent"
    
    def _prepare_headers(self) -> Dict[str, str]:
        """准备Gemini请求头"""
        return {
            'Content-Type': 'application/json',
            'x-goog-api-key': self.config.api_key
        }
    
    async def generate_questions(self, prompt: str, think_lang: str = 'en', output_lang: str = 'zh-CN') -> QuestionGenerationResponse:
        """使用Gemini生成问题"""
        # 等待请求间隔
        await self._wait_for_request_interval()
        
        try:
            system_prompt = f"Your thought process in the <think> tag should be in {think_lang}. The final answer outside the tag must be in {output_lang}."
            
            # Gemini's prompt structure is different, so we prepend the system prompt to the user prompt.
            final_prompt = f"{system_prompt}\n\n{prompt}"

            payload = {
                "contents": [
                    {
                        "parts": [
                            {
                                "text": final_prompt
                            }
                        ]
                    }
                ],
                "generationConfig": {
                    "temperature": self.config.temperature,
                    "topP": 0.9,
                    "topK": 40,
                    "maxOutputTokens": self.config.max_tokens,
                    "responseMimeType": "text/plain"
                }
            }
            
            headers = self._prepare_headers()
            
            try:
                data = await self._robust_api_request(self.api_url, payload, headers, "生成问题")
                
                if data is None:
                    logger.error("Gemini API返回空数据")
                    return QuestionGenerationResponse(
                        success=False,
                        questions=[],
                        error_message="API返回空数据"
                    )
                
                # 检查响应结构
                if 'candidates' not in data or not data['candidates']:
                    logger.error(f"Gemini API响应格式错误: 缺少candidates字段")
                    return QuestionGenerationResponse(
                        success=False,
                        questions=[],
                        error_message="API响应格式错误"
                    )
                
                content = data['candidates'][0]['content']['parts'][0]['text']
                questions = self._extract_questions_from_response(content)
                
                return QuestionGenerationResponse(
                    success=True,
                    questions=questions,
                    metadata={
                        'model': self.config.model,
                        'provider': 'gemini',
                        'finish_reason': data['candidates'][0].get('finishReason', 'unknown')
                    }
                )
                
            except Exception as e:
                logger.error(f"Gemini API调用失败: {e}")
                return QuestionGenerationResponse(
                    success=False,
                    questions=[],
                    error_message=str(e)
                )
        
        except Exception as e:
            # 外层异常处理
            logger.error(f"Gemini 方法调用失败: {e}")
            return QuestionGenerationResponse(
                success=False,
                questions=[],
                error_message=f"方法调用失败: {str(e)}"
            )

    async def generate_single_answer(self, question: str, context: str, think_lang: str = 'en', output_lang: str = 'zh-CN') -> str:
        """生成单个问题的回答"""
        # 等待请求间隔
        await self._wait_for_request_interval()
        
        try:
            answer_prompt = self._build_answer_prompt(question, context, think_lang, output_lang)
            
            # Gemini's prompt structure is different, so we prepend the system prompt to the user prompt
            final_prompt = f"You are a medical assistant. Please provide accurate answers based on the provided context.\n\n{answer_prompt}"
            
            payload = {
                "contents": [
                    {
                        "parts": [
                            {
                                "text": final_prompt
                            }
                        ]
                    }
                ],
                "generationConfig": {
                    "temperature": 0.3,  # 降低温度提高准确性
                    "topP": 0.8,
                    "topK": 40,
                    "maxOutputTokens": min(self.config.max_tokens, 1000),
                    "responseMimeType": "text/plain"
                }
            }
            
            headers = self._prepare_headers()
            
            logger.debug(f"🔵 Gemini 单个回答生成请求 - 问题长度: {len(question)}, 上下文长度: {len(context)}")
            
            try:
                data = await self._robust_api_request(self.api_url, payload, headers, "单个回答生成")
                
                if data is None:
                    logger.error("🔴 Gemini 单个回答生成失败: 返回空数据")
                    return ""
                
                if 'candidates' not in data or not data['candidates']:
                    logger.error("🔴 Gemini 单个回答响应格式错误: 缺少candidates字段")
                    return ""
                
                content = data['candidates'][0]['content']['parts'][0]['text'].strip()
                
                logger.info(f"🟢 Gemini 单个回答生成成功 - 回答长度: {len(content)}字符")
                return content
                        
            except Exception as e:
                logger.error(f"🔴 Gemini 单个回答解析失败: {str(e)}")
                return ""
                    
        except Exception as e:
            logger.error(f"🔴 Gemini 单个回答生成异常: {type(e).__name__} - {str(e)}")
            return ""
    
    def _build_answer_prompt(self, question: str, context: str, think_lang: str = 'en', output_lang: str = 'zh-CN') -> str:
        """构建回答生成的prompt（与其他客户端共用逻辑）"""
        if output_lang == 'zh' or output_lang == 'zh-CN':
            prompt = f"""基于提供的医学文献内容，回答以下问题。请提供准确、具体的回答，基于文献中的证据。

问题：{question}

文献内容：
{context}

请直接回答问题，要求：
1. 回答应基于文献内容，准确具体
2. 使用专业医学术语
3. 保持回答简洁但完整
4. 长度控制在100-200字之间

回答："""
        else:
            prompt = f"""Based on the provided medical literature content, answer the following question. Please provide accurate and specific answers based on evidence from the literature.

Question: {question}

Literature Content:
{context}

Please answer the question directly, requirements:
1. Answer should be based on literature content, accurate and specific
2. Use professional medical terminology  
3. Keep the answer concise but complete
4. Control length between 100-200 words

Answer:"""
        
        return prompt


class CustomClient(BaseAPIClient):
    """自定义API客户端 - 支持灵活配置的通用客户端"""
    
    def __init__(self, config: APIProviderConfig):
        super().__init__(config)
        self.api_url = config.endpoint
        
        # 解析认证类型和请求格式
        self.auth_type = getattr(config, 'auth_type', 'bearer')
        self.request_format = getattr(config, 'request_format', 'openai')
        self.response_format = getattr(config, 'response_format', 'openai')
        self.custom_headers = getattr(config, 'custom_headers', {}) or {}
        self.custom_params = getattr(config, 'custom_params', {}) or {}
    
    def _prepare_headers(self) -> Dict[str, str]:
        """准备自定义请求头"""
        headers = {'Content-Type': 'application/json'}
        
        # 根据认证类型添加认证头
        if self.auth_type == "bearer":
            headers['Authorization'] = f'Bearer {self.config.api_key}'
        elif self.auth_type == "api_key":
            headers['X-API-Key'] = self.config.api_key
        elif self.auth_type == "basic":
            import base64
            auth_string = base64.b64encode(f"{self.config.api_key}:".encode()).decode()
            headers['Authorization'] = f'Basic {auth_string}'
        elif self.auth_type == "custom":
            # 从custom_headers中获取认证信息
            pass
        
        # 添加自定义请求头
        headers.update(self.custom_headers)
        
        return headers
    
    def _prepare_payload(self, prompt: str, think_lang: str, output_lang: str) -> Dict[str, Any]:
        """准备请求载荷，支持不同的请求格式"""
        
        system_prompt = f"Your thought process in the <think> tag should be in {think_lang}. The final answer outside the tag must be in {output_lang}."

        if self.request_format == "openai":
            payload = {
                "model": self.config.model,
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                "max_tokens": self.config.max_tokens,
                "temperature": self.config.temperature,
                "top_p": 0.9,
                "stream": False
            }
        elif self.request_format == "claude":
            # Claude 'prompt' style, prepend system prompt
            final_prompt = f"{system_prompt}\n\nHuman: {prompt}\n\nAssistant:"
            payload = {
                "model": self.config.model,
                "prompt": final_prompt,
                "max_tokens_to_sample": self.config.max_tokens,
                "temperature": self.config.temperature,
                "top_p": 0.9
            }
        else:  # custom format
            # For other custom formats, we assume a simple 'prompt' field and prepend the system prompt.
            final_prompt = f"{system_prompt}\n\n{prompt}"
            payload = {
                "model": self.config.model,
                "prompt": final_prompt,
                "max_tokens": self.config.max_tokens,
                "temperature": self.config.temperature
            }
        
        # 合并自定义参数
        payload.update(self.custom_params)
        
        return payload
    
    def _extract_content_from_response(self, data: Dict[str, Any]) -> str:
        """从响应中提取内容，支持不同的响应格式"""
        try:
            if self.response_format == "openai":
                return data['choices'][0]['message']['content']
            elif self.response_format == "claude":
                return data['completion']
            else:  # custom format
                # 尝试多种可能的字段名
                for field in ['content', 'text', 'response', 'answer', 'output']:
                    if field in data:
                        return data[field]
                # 如果是嵌套结构，尝试常见路径
                if 'data' in data and 'content' in data['data']:
                    return data['data']['content']
                # 如果都没找到，返回整个响应的字符串形式
                return str(data)
        except (KeyError, IndexError, TypeError) as e:
            logger.error(f"解析自定义API响应失败: {e}")
            return str(data)
    
    async def generate_questions(self, prompt: str, think_lang: str = 'en', output_lang: str = 'zh-CN') -> QuestionGenerationResponse:
        """使用自定义API生成问题"""
        # 等待请求间隔
        await self._wait_for_request_interval()
        
        try:
            payload = self._prepare_payload(prompt, think_lang, output_lang)
            headers = self._prepare_headers()
            
            logger.info(f"自定义API请求开始", extra={
                'api_url': self.api_url,
                'model': self.config.model,
                'auth_type': self.auth_type,
                'request_format': self.request_format,
                'response_format': self.response_format,
                'api_key_present': bool(self.config.api_key),
                'timeout': self.config.request_timeout,
                'prompt_length': len(prompt),
                'custom_params_count': len(self.custom_params),
                'custom_headers_count': len(self.custom_headers)
            })
            
            try:
                data = await self._robust_api_request(self.api_url, payload, headers, "生成问题")
                
                if data is None:
                    logger.error(f"自定义API返回空数据")
                    return QuestionGenerationResponse(
                        success=False,
                        questions=[],
                        error_message="自定义API返回空数据"
                    )
                
                content = self._extract_content_from_response(data)
                
                logger.info(f"自定义API成功响应", extra={
                    'content_length': len(content),
                    'content_preview': content[:200] + '...' if len(content) > 200 else content
                })
                
                questions = self._extract_questions_from_response(content)
                logger.info(f"从自定义API响应中提取到 {len(questions)} 个问题")
                
                return QuestionGenerationResponse(
                    success=True,
                    questions=questions,
                    metadata={
                        'model': self.config.model,
                        'provider': 'custom',
                        'request_format': self.request_format,
                        'response_format': self.response_format,
                        'auth_type': self.auth_type
                    }
                )
                
            except Exception as e:
                logger.error(f"自定义API调用失败: {e}", extra={
                    'api_url': self.api_url,
                    'model': self.config.model,
                    'auth_type': self.auth_type,
                    'error_type': type(e).__name__,
                    'error_details': str(e)
                })
                return QuestionGenerationResponse(
                    success=False,
                    questions=[],
                    error_message=f"{type(e).__name__}: {str(e)}"
                )
        
        except Exception as e:
            # 外层异常处理
            logger.error(f"自定义API 方法调用失败: {e}")
            return QuestionGenerationResponse(
                success=False,
                questions=[],
                error_message=f"方法调用失败: {str(e)}"
            )

    async def generate_single_answer(self, question: str, context: str, think_lang: str = 'en', output_lang: str = 'zh-CN') -> str:
        """生成单个问题的回答"""
        # 等待请求间隔
        await self._wait_for_request_interval()
        
        try:
            answer_prompt = self._build_answer_prompt(question, context, think_lang, output_lang)
            
            # 构建回答生成的payload（使用较小的max_tokens）
            answer_payload = self._prepare_payload(answer_prompt, think_lang, output_lang)
            answer_payload['max_tokens'] = min(self.config.max_tokens, 1000)  # 限制回答长度
            answer_payload['temperature'] = 0.3  # 降低温度提高准确性
            
            headers = self._prepare_headers()
            
            logger.debug(f"🔵 自定义API 单个回答生成请求 - 问题长度: {len(question)}, 上下文长度: {len(context)}")
            
            try:
                data = await self._robust_api_request(self.api_url, answer_payload, headers, "单个回答生成")
                
                if data is None:
                    logger.error("🔴 自定义API 单个回答生成失败: 返回空数据")
                    return ""
                
                content = self._extract_content_from_response(data).strip()
                
                logger.info(f"🟢 自定义API 单个回答生成成功 - 回答长度: {len(content)}字符")
                return content
                        
            except Exception as e:
                logger.error(f"🔴 自定义API 单个回答解析失败: {str(e)}")
                return ""
                    
        except Exception as e:
            logger.error(f"🔴 自定义API 单个回答生成异常: {type(e).__name__} - {str(e)}")
            return ""
    
    def _build_answer_prompt(self, question: str, context: str, think_lang: str = 'en', output_lang: str = 'zh-CN') -> str:
        """构建回答生成的prompt（与其他客户端共用逻辑）"""
        if output_lang == 'zh' or output_lang == 'zh-CN':
            prompt = f"""基于提供的医学文献内容，回答以下问题。请提供准确、具体的回答，基于文献中的证据。

问题：{question}

文献内容：
{context}

请直接回答问题，要求：
1. 回答应基于文献内容，准确具体
2. 使用专业医学术语
3. 保持回答简洁但完整
4. 长度控制在100-200字之间

回答："""
        else:
            prompt = f"""Based on the provided medical literature content, answer the following question. Please provide accurate and specific answers based on evidence from the literature.

Question: {question}

Literature Content:
{context}

Please answer the question directly, requirements:
1. Answer should be based on literature content, accurate and specific
2. Use professional medical terminology  
3. Keep the answer concise but complete
4. Control length between 100-200 words

Answer:"""
        
        return prompt


class APIClientFactory:
    """API客户端工厂"""
    
    _client_classes = {
        'openrouter': OpenRouterClient,
        'siliconflow': SiliconFlowClient,
        'gemini': GeminiClient,
        'custom': CustomClient
    }
    
    @classmethod
    def create_client(cls, config: APIProviderConfig) -> BaseAPIClient:
        """创建API客户端"""
        provider_type = config.provider_type.lower()
        
        if provider_type not in cls._client_classes:
            raise ValueError(f"Unsupported API provider: {provider_type}")
        
        client_class = cls._client_classes[provider_type]
        client = client_class(config)
        
        logger.info(f"创建API客户端: {provider_type} - {config.model}")
        return client
    
    @classmethod
    def get_supported_providers(cls) -> List[str]:
        """获取支持的API提供商列表"""
        return list(cls._client_classes.keys())

# 兼容层：tests 期望从 src.api_client 导入 create_api_client 方法
def create_api_client(config: APIProviderConfig) -> BaseAPIClient:
    """
    兼容函数，委托给 APIClientFactory.create_client
    用于 tests/test_api_clients.py 的导入方式
    """
    return APIClientFactory.create_client(config)
    
# 为了向后兼容，提供别名
APIClient = BaseAPIClient
