#!/usr/bin/env python3
"""
Windows兼容的HTTP客户端，使用requests替代aiohttp
"""
import json
import time
import requests
from typing import Dict, List, Any, Optional


class WindowsAPIClient:
    """Windows环境下使用requests的同步API客户端"""
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.session = requests.Session()
        
        # 设置请求头
        self.session.headers.update({
            'Content-Type': 'application/json',
            'User-Agent': 'PBMC-Generator-Windows/1.0'
        })
        
        # API密钥认证
        if config.get('api_key'):
            if config.get('provider_type') == 'openrouter':
                self.session.headers['Authorization'] = f"Bearer {config['api_key']}"
            elif config.get('provider_type') == 'siliconflow':
                self.session.headers['Authorization'] = f"Bearer {config['api_key']}"
    
    def generate_questions(self, prompt: str) -> List[Dict[str, Any]]:
        """生成问题（同步版本）"""
        try:
            # 构建请求体
            data = {
                'model': self.config.get('model', 'gpt-3.5-turbo'),
                'messages': [
                    {'role': 'user', 'content': prompt}
                ],
                'temperature': self.config.get('temperature', 0.7),
                'max_tokens': self.config.get('max_tokens', 4000)
            }
            
            # 发送请求
            response = self.session.post(
                self.config.get('base_url', 'https://api.openai.com/v1/chat/completions'),
                json=data,
                timeout=self.config.get('request_timeout', 60)
            )
            
            if response.status_code == 200:
                result = response.json()
                content = result.get('choices', [{}])[0].get('message', {}).get('content', '')
                
                # 解析问题
                questions = self._parse_questions(content)
                return questions
            else:
                print(f"API请求失败: {response.status_code} - {response.text}")
                return []
                
        except Exception as e:
            print(f"API请求异常: {e}")
            return []
    
    def _parse_questions(self, content: str) -> List[Dict[str, Any]]:
        """解析API响应中的问题"""
        questions = []
        
        try:
            # 尝试解析JSON
            if content.strip().startswith('[') or content.strip().startswith('{'):
                data = json.loads(content)
                if isinstance(data, list):
                    questions = data
                elif isinstance(data, dict) and 'questions' in data:
                    questions = data['questions']
                    
        except json.JSONDecodeError:
            # 回退到文本解析
            lines = content.split('\n')
            current_q = {}
            
            for line in lines:
                line = line.strip()
                if not line:
                    continue
                    
                if line.startswith('问题') or line.startswith('Question'):
                    if current_q:
                        questions.append(current_q)
                    current_q = {'question': line.split(':', 1)[-1].strip()}
                elif line.startswith('分析') or line.startswith('Analysis'):
                    current_q['analysis_type'] = line.split(':', 1)[-1].strip()
                elif line.startswith('关键词') or line.startswith('Keywords'):
                    current_q['key_concepts'] = line.split(':', 1)[-1].strip()
            
            if current_q:
                questions.append(current_q)
        
        # 确保每个问题都有必需字段
        cleaned_questions = []
        for i, q in enumerate(questions):
            if isinstance(q, dict) and 'question' in q:
                cleaned_q = {
                    'question': q.get('question', f'生成的问题 {i+1}'),
                    'key_concepts': q.get('key_concepts', ['PBMC', '免疫细胞']),
                    'analysis_type': q.get('analysis_type', '生物医学分析'),
                    'importance': q.get('importance', 'high'),
                    'source_context': q.get('source_context', '基于论文内容生成')
                }
                cleaned_questions.append(cleaned_q)
        
        return cleaned_questions[:20]  # 限制返回数量


def create_windows_client(provider_type: str, config: Dict[str, Any]) -> WindowsAPIClient:
    """创建Windows兼容的API客户端"""
    return WindowsAPIClient(config)