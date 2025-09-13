"""
API客户端模块
支持多种API提供商：OpenRouter、SiliconFlow、Gemini
"""

import json
import asyncio
import aiohttp
import re
from typing import Dict, Any, Optional, List
from dataclasses import dataclass
from abc import ABC, abstractmethod
from loguru import logger
import time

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
                logger.info(f"等待API请求间隔: {wait_time:.2f}秒")
                await asyncio.sleep(wait_time)
            
            self._last_request_time = time.time()
    
    @abstractmethod
    async def generate_questions(self, prompt: str) -> QuestionGenerationResponse:
        """生成问题"""
        pass
    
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
        """从文本中智能提取完整的JSON对象"""
        questions = []
        
        try:
            # 首先尝试解析整个响应为JSON
            if text.strip().startswith('{') or text.strip().startswith('['):
                try:
                    data = json.loads(text.strip())
                    if isinstance(data, list):
                        questions.extend(data)
                    elif isinstance(data, dict) and 'questions' in data:
                        questions.extend(data['questions'])
                    elif isinstance(data, dict):
                        questions.append(data)
                    return questions
                except json.JSONDecodeError:
                    pass
            
            # 智能JSON对象重组：按行处理并重组JSON对象
            lines = [line.strip() for line in text.split('\n') if line.strip()]
            current_object = {}
            brace_count = 0
            in_json_object = False
            
            for line in lines:
                # 检测JSON对象开始
                if line.startswith('{'):
                    if current_object:  # 保存之前的对象
                        questions.append(current_object)
                    current_object = {}
                    brace_count = line.count('{') - line.count('}')
                    in_json_object = True
                    try:
                        # 尝试解析单行JSON对象
                        obj = json.loads(line)
                        questions.append(obj)
                        current_object = {}
                        in_json_object = False
                        continue
                    except json.JSONDecodeError:
                        # 多行JSON对象，继续累积
                        current_object = self._parse_partial_json_line(line, current_object)
                
                elif in_json_object:
                    # 继续累积JSON对象内容
                    brace_count += line.count('{') - line.count('}')
                    current_object = self._parse_partial_json_line(line, current_object)
                    
                    # 检查是否对象结束
                    if brace_count <= 0:
                        if current_object:
                            questions.append(current_object)
                        current_object = {}
                        in_json_object = False
                
                else:
                    # 检测单独的JSON字段行（被错误分割的情况）
                    field_data = self._extract_field_from_line(line)
                    if field_data:
                        if not current_object:
                            current_object = {}
                        current_object.update(field_data)
                    elif current_object:
                        # 当前行不是JSON字段，保存累积的对象
                        questions.append(current_object)
                        current_object = {}
            
            # 保存最后一个对象
            if current_object:
                questions.append(current_object)
            
            # 验证和清理提取的对象
            valid_questions = []
            for q in questions:
                if isinstance(q, dict) and q:
                    # 确保基本结构
                    cleaned_question = self._clean_question_object(q)
                    if cleaned_question:
                        valid_questions.append(cleaned_question)
            
            return valid_questions
            
        except Exception as e:
            logger.error(f"JSON对象提取失败: {e}")
            return []
    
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
            r'^"key_concepts":\s*(\[.*\])',
            r'^"analysis_type":\s*"([^"]*)"',
            r'^"importance":\s*"([^"]*)"',
            r'^"source_context":\s*"([^"]*)"',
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
            'key_concepts': obj.get('key_concepts', []),
            'analysis_type': obj.get('analysis_type', 'general'),
            'importance': obj.get('importance', 'medium'),
            'source_context': obj.get('source_context', ''),
        }
        
        # 确保key_concepts是列表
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
                    'importance': 'medium',
                    'source_context': ''
                })
        
        return questions


class OpenRouterClient(BaseAPIClient):
    """OpenRouter API客户端"""
    
    def __init__(self, config: APIProviderConfig):
        super().__init__(config)
        self.api_url = "https://openrouter.ai/api/v1/chat/completions"
    
    async def generate_questions(self, prompt: str) -> QuestionGenerationResponse:
        """使用OpenRouter生成问题"""
        # 等待请求间隔
        await self._wait_for_request_interval()
        
        try:
            payload = {
                "model": self.config.model,
                "messages": [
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
            
            async with self.session.post(self.api_url, json=payload, headers=headers) as response:
                if response.status == 200:
                    data = await response.json()
                    content = data['choices'][0]['message']['content']
                    questions = self._extract_questions_from_response(content)
                    
                    return QuestionGenerationResponse(
                        success=True,
                        questions=questions,
                        metadata={
                            'model': self.config.model,
                            'provider': 'openrouter',
                            'token_count': data.get('usage', {}).get('total_tokens', 0)
                        }
                    )
                else:
                    error_text = await response.text()
                    logger.error(f"OpenRouter API错误 {response.status}: {error_text}")
                    return QuestionGenerationResponse(
                        success=False,
                        questions=[],
                        error_message=f"API错误: {response.status}"
                    )
                    
        except Exception as e:
            logger.error(f"OpenRouter API调用失败: {e}")
            return QuestionGenerationResponse(
                success=False,
                questions=[],
                error_message=str(e)
            )


class SiliconFlowClient(BaseAPIClient):
    """SiliconFlow API客户端"""
    
    def __init__(self, config: APIProviderConfig):
        super().__init__(config)
        self.api_url = config.endpoint
    
    async def generate_questions(self, prompt: str) -> QuestionGenerationResponse:
        """使用SiliconFlow生成问题"""
        # 等待请求间隔
        await self._wait_for_request_interval()
        
        try:
            payload = {
                "model": self.config.model,
                "messages": [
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
            
            # 详细请求日志
            logger.info(f"SiliconFlow API请求开始", extra={
                'api_url': self.api_url,
                'model': self.config.model,
                'api_key_prefix': self.config.api_key[:10] + '...' if self.config.api_key else 'None',
                'timeout': self.config.request_timeout,
                'max_tokens': self.config.max_tokens,
                'temperature': self.config.temperature,
                'prompt_length': len(prompt),
                'request_headers': {k: v for k, v in headers.items() if k != 'Authorization'}
            })
            
            async with self.session.post(self.api_url, json=payload, headers=headers) as response:
                response_text = await response.text()
                
                # 详细响应日志
                logger.info(f"SiliconFlow API响应", extra={
                    'status_code': response.status,
                    'response_headers': dict(response.headers),
                    'response_length': len(response_text),
                    'content_type': response.headers.get('content-type', 'unknown')
                })
                
                if response.status == 200:
                    try:
                        data = await response.json()
                        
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
                    except json.JSONDecodeError as je:
                        logger.error(f"SiliconFlow API JSON解析失败", extra={
                            'json_error': str(je),
                            'response_text': response_text[:500]
                        })
                        return QuestionGenerationResponse(
                            success=False,
                            questions=[],
                            error_message=f"JSON解析失败: {str(je)}"
                        )
                else:
                    logger.error(f"SiliconFlow API错误 {response.status}", extra={
                        'api_url': self.api_url,
                        'model': self.config.model,
                        'status_code': response.status,
                        'response_headers': dict(response.headers),
                        'response_text': response_text[:500],
                        'request_payload_model': self.config.model
                    })
                    return QuestionGenerationResponse(
                        success=False,
                        questions=[],
                        error_message=f"HTTP {response.status}: {response_text[:200]}..."
                    )
                    
        except Exception as e:
            # 增强错误日志，提供更多诊断信息
            logger.error(f"SiliconFlow API调用失败: {e}", extra={
                'api_url': self.api_url,
                'model': self.config.model,
                'api_key_prefix': self.config.api_key[:10] + '...' if self.config.api_key else 'None',
                'timeout': self.config.request_timeout,
                'error_type': type(e).__name__,
                'error_details': str(e)
            })
            return QuestionGenerationResponse(
                success=False,
                questions=[],
                error_message=f"{type(e).__name__}: {str(e)}"
            )


class GeminiClient(BaseAPIClient):
    """Google Gemini API客户端"""
    
    def __init__(self, config: APIProviderConfig):
        super().__init__(config)
        self.api_url = f"https://generativelanguage.googleapis.com/v1beta/models/{self.config.model}:generateContent"
    
    def _prepare_headers(self) -> Dict[str, str]:
        """准备Gemini请求头"""
        return {
            'Content-Type': 'application/json',
            'x-goog-api-key': self.config.api_key
        }
    
    async def generate_questions(self, prompt: str) -> QuestionGenerationResponse:
        """使用Gemini生成问题"""
        # 等待请求间隔
        await self._wait_for_request_interval()
        
        try:
            payload = {
                "contents": [
                    {
                        "parts": [
                            {
                                "text": prompt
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
            
            async with self.session.post(self.api_url, json=payload, headers=headers) as response:
                if response.status == 200:
                    data = await response.json()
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
                else:
                    error_text = await response.text()
                    logger.error(f"Gemini API错误 {response.status}: {error_text}")
                    return QuestionGenerationResponse(
                        success=False,
                        questions=[],
                        error_message=f"API错误: {response.status}"
                    )
                    
        except Exception as e:
            logger.error(f"Gemini API调用失败: {e}")
            return QuestionGenerationResponse(
                success=False,
                questions=[],
                error_message=str(e)
            )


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
    
    def _prepare_payload(self, prompt: str) -> Dict[str, Any]:
        """准备请求载荷，支持不同的请求格式"""
        
        if self.request_format == "openai":
            payload = {
                "model": self.config.model,
                "messages": [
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
            payload = {
                "model": self.config.model,
                "prompt": f"Human: {prompt}\n\nAssistant:",
                "max_tokens_to_sample": self.config.max_tokens,
                "temperature": self.config.temperature,
                "top_p": 0.9
            }
        else:  # custom format
            payload = {
                "model": self.config.model,
                "prompt": prompt,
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
    
    async def generate_questions(self, prompt: str) -> QuestionGenerationResponse:
        """使用自定义API生成问题"""
        # 等待请求间隔
        await self._wait_for_request_interval()
        
        try:
            payload = self._prepare_payload(prompt)
            headers = self._prepare_headers()
            
            # 详细请求日志
            logger.info(f"自定义API请求开始", extra={
                'api_url': self.api_url,
                'model': self.config.model,
                'auth_type': self.auth_type,
                'request_format': self.request_format,
                'response_format': self.response_format,
                'api_key_prefix': self.config.api_key[:10] + '...' if self.config.api_key else 'None',
                'timeout': self.config.request_timeout,
                'prompt_length': len(prompt),
                'custom_params_count': len(self.custom_params),
                'custom_headers_count': len(self.custom_headers)
            })
            
            async with self.session.post(self.api_url, json=payload, headers=headers) as response:
                response_text = await response.text()
                
                # 详细响应日志
                logger.info(f"自定义API响应", extra={
                    'status_code': response.status,
                    'response_headers': dict(response.headers),
                    'response_length': len(response_text),
                    'content_type': response.headers.get('content-type', 'unknown')
                })
                
                if response.status == 200:
                    try:
                        data = await response.json()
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
                    except json.JSONDecodeError as je:
                        logger.error(f"自定义API JSON解析失败", extra={
                            'json_error': str(je),
                            'response_text': response_text[:500]
                        })
                        return QuestionGenerationResponse(
                            success=False,
                            questions=[],
                            error_message=f"JSON解析失败: {str(je)}"
                        )
                else:
                    logger.error(f"自定义API错误 {response.status}", extra={
                        'api_url': self.api_url,
                        'model': self.config.model,
                        'status_code': response.status,
                        'response_headers': dict(response.headers),
                        'response_text': response_text[:500]
                    })
                    return QuestionGenerationResponse(
                        success=False,
                        questions=[],
                        error_message=f"HTTP {response.status}: {response_text[:200]}..."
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
            raise ValueError(f"不支持的API提供商: {provider_type}")
        
        client_class = cls._client_classes[provider_type]
        client = client_class(config)
        
        logger.info(f"创建API客户端: {provider_type} - {config.model}")
        return client
    
    @classmethod
    def get_supported_providers(cls) -> List[str]:
        """获取支持的API提供商列表"""
        return list(cls._client_classes.keys())

# 为了向后兼容，提供别名
APIClient = BaseAPIClient