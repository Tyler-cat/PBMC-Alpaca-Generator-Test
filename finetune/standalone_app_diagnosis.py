#!/usr/bin/env python3
"""
完全独立的应用程序API调用诊断
直接复制相关代码，不依赖任何外部模块
"""

import json
import requests
from typing import Dict, Any, Optional, List
from dataclasses import dataclass
from abc import ABC, abstractmethod


@dataclass
class APIProviderConfig:
    """API提供商配置"""
    provider_type: str
    api_key: str
    model: str
    base_url: Optional[str] = None
    max_tokens: int = 2000
    temperature: float = 0.7
    request_timeout: int = 600


@dataclass
class QuestionGenerationResponse:
    """问题生成响应"""
    success: bool
    questions: List[str]
    error_message: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None


class BaseAPIClient(ABC):
    """API客户端基类"""
    
    def __init__(self, config: APIProviderConfig):
        self.config = config
        self.session: Optional[requests.Session] = None
    
    def __enter__(self):
        self.initialize()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        self.cleanup()
    
    def initialize(self):
        """初始化客户端"""
        if not self.session:
            self.session = requests.Session()
            print(f"✅ 初始化API客户端会话，配置超时: {self.config.request_timeout}秒")
    
    def cleanup(self):
        """清理资源"""
        if self.session:
            self.session.close()
            self.session = None
    
    @abstractmethod
    def generate_questions(self, prompt: str) -> QuestionGenerationResponse:
        """生成问题"""
        pass
    
    def _prepare_headers(self) -> Dict[str, str]:
        """准备请求头"""
        return {
            'Content-Type': 'application/json',
            'Authorization': f'Bearer {self.config.api_key}'
        }
    
    def _extract_questions_from_response(self, response_text: str) -> List[str]:
        """从响应文本中提取问题"""
        try:
            # 尝试解析JSON
            if response_text.strip().startswith('{'):
                data = json.loads(response_text)
                if 'questions' in data:
                    questions = data['questions']
                    if isinstance(questions, list):
                        return [q.get('question', str(q)) if isinstance(q, dict) else str(q) for q in questions]
                        
            # 如果不是JSON格式，尝试按行分割
            lines = [line.strip() for line in response_text.split('\n') if line.strip()]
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
                if question and not question.endswith('?'):
                    question += '?'
                
                if len(question) > 10:  # 最小长度过滤
                    questions.append(question)
            
            return questions[:20]  # 限制最大数量
            
        except Exception as e:
            print(f"❌ 解析问题失败: {e}")
            return []


class SiliconFlowClient(BaseAPIClient):
    """SiliconFlow API客户端"""
    
    def __init__(self, config: APIProviderConfig):
        super().__init__(config)
        self.api_url = "https://api.siliconflow.cn/v1/chat/completions"
    
    def generate_questions(self, prompt: str) -> QuestionGenerationResponse:
        """使用SiliconFlow生成问题"""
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
            print(f"🔍 SiliconFlow API请求开始:")
            print(f"  api_url: {self.api_url}")
            print(f"  model: {self.config.model}")
            print(f"  api_key_prefix: {self.config.api_key[:10]}...{self.config.api_key[-4:] if self.config.api_key else 'None'}")
            print(f"  timeout: {self.config.request_timeout}")
            print(f"  max_tokens: {self.config.max_tokens}")
            print(f"  temperature: {self.config.temperature}")
            print(f"  prompt_length: {len(prompt)}")
            print(f"  request_headers: {[k for k in headers.keys() if k != 'Authorization']}")
            print(f"  session状态: {type(self.session)} - {self.session}")
            
            response = self.session.post(self.api_url, json=payload, headers=headers, timeout=self.config.request_timeout)
            response_text = response.text
            
            # 详细响应日志
            print(f"\n📥 SiliconFlow API响应:")
            print(f"  status_code: {response.status_code}")
            print(f"  response_headers: {dict(response.headers)}")
            print(f"  response_length: {len(response_text)}")
            print(f"  content_type: {response.headers.get('content-type', 'unknown')}")
            
            if response.status_code == 200:
                try:
                    data = response.json()
                    
                    # 验证响应格式
                    if 'choices' not in data:
                        print(f"❌ SiliconFlow API响应格式错误: 缺少choices字段")
                        print(f"  response_data: {str(data)[:500]}")
                        return QuestionGenerationResponse(
                            success=False,
                            questions=[],
                            error_message="API响应格式错误: 缺少choices字段"
                        )
                    
                    if not data['choices'] or 'message' not in data['choices'][0]:
                        print(f"❌ SiliconFlow API响应格式错误: choices格式异常")
                        print(f"  choices_data: {str(data.get('choices', []))[:300]}")
                        return QuestionGenerationResponse(
                            success=False,
                            questions=[],
                            error_message="API响应格式错误: choices格式异常"
                        )
                    
                    content = data['choices'][0]['message']['content']
                    print(f"\n✅ SiliconFlow API成功响应:")
                    print(f"  content_length: {len(content)}")
                    print(f"  content_preview: {content[:200]}{'...' if len(content) > 200 else ''}")
                    print(f"  usage_tokens: {data.get('usage', {}).get('total_tokens', 'unknown')}")
                    
                    questions = self._extract_questions_from_response(content)
                    print(f"  提取到 {len(questions)} 个问题")
                    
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
                    print(f"❌ SiliconFlow API JSON解析失败:")
                    print(f"  json_error: {str(je)}")
                    print(f"  response_text: {response_text[:500]}")
                    return QuestionGenerationResponse(
                        success=False,
                        questions=[],
                        error_message=f"JSON解析失败: {str(je)}"
                    )
            else:
                print(f"❌ SiliconFlow API错误 {response.status_code}:")
                print(f"  api_url: {self.api_url}")
                print(f"  model: {self.config.model}")
                print(f"  status_code: {response.status_code}")
                print(f"  response_headers: {dict(response.headers)}")
                print(f"  response_text: {response_text[:500]}")
                print(f"  request_payload_model: {self.config.model}")
                return QuestionGenerationResponse(
                    success=False,
                    questions=[],
                    error_message=f"HTTP {response.status_code}: {response_text[:200]}..."
                )
                    
        except Exception as e:
            # 增强错误日志，提供更多诊断信息
            print(f"❌ SiliconFlow API调用失败: {e}")
            print(f"  api_url: {self.api_url}")
            print(f"  model: {self.config.model}")
            print(f"  api_key_prefix: {self.config.api_key[:10]}...{self.config.api_key[-4:] if self.config.api_key else 'None'}")
            print(f"  timeout: {self.config.request_timeout}")
            print(f"  error_type: {type(e).__name__}")
            print(f"  error_details: {str(e)}")
            import traceback
            print(f"  traceback: {traceback.format_exc()}")
            return QuestionGenerationResponse(
                success=False,
                questions=[],
                error_message=f"{type(e).__name__}: {str(e)}"
            )


def load_env_config():
    """加载环境配置"""
    env_vars = {}
    try:
        with open('.env', 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith('#') and '=' in line:
                    key, value = line.split('=', 1)
                    env_vars[key.strip()] = value.strip()
    except Exception as e:
        print(f"❌ 读取.env文件失败: {e}")
        return {}
    return env_vars


def main():
    """主函数"""
    print("🔧 应用程序API调用诊断工具")
    print("=" * 50)
    
    # 1. 加载配置
    env_vars = load_env_config()
    
    # 2. 创建APIProviderConfig对象
    try:
        config = APIProviderConfig(
            provider_type='siliconflow',
            api_key=env_vars.get('SILICONFLOW_API_KEY'),
            model=env_vars.get('SILICONFLOW_MODEL'),
            base_url=env_vars.get('SILICONFLOW_BASE_URL'),
            max_tokens=int(env_vars.get('SILICONFLOW_MAX_TOKENS', 2000)),
            temperature=float(env_vars.get('SILICONFLOW_TEMPERATURE', 0.7)),
            request_timeout=int(env_vars.get('SILICONFLOW_REQUEST_TIMEOUT', 600))
        )
        
        print("✅ APIProviderConfig创建成功")
        print(f"配置详情:")
        print(f"  provider_type: {config.provider_type}")
        print(f"  api_key: {config.api_key[:10]}...{config.api_key[-4:] if config.api_key else 'None'}")
        print(f"  model: {config.model}")
        print(f"  base_url: {config.base_url}")
        print(f"  max_tokens: {config.max_tokens}")
        print(f"  temperature: {config.temperature}")
        print(f"  request_timeout: {config.request_timeout}")
        
    except Exception as e:
        print(f"❌ APIProviderConfig创建失败: {e}")
        return False
    
    # 3. 测试应用程序逻辑完全复制
    print(f"\n🧪 测试应用程序API调用逻辑:")
    print("-" * 30)
    
    try:
        with SiliconFlowClient(config) as client:
            test_prompt = "请简单回复一句话用于测试API连接。"
            
            response = client.generate_questions(test_prompt)
            
            print(f"\n📊 最终结果:")
            print(f"  success: {response.success}")
            print(f"  questions数量: {len(response.questions)}")
            print(f"  error_message: {response.error_message}")
            print(f"  metadata: {response.metadata}")
            
            if response.success:
                print(f"\n✅ 应用程序API调用逻辑成功!")
                print(f"问题：", response.questions[:3] if response.questions else "无")
                return True
            else:
                print(f"\n❌ 应用程序API调用逻辑失败!")
                print(f"错误信息: {response.error_message}")
                return False
                
    except Exception as e:
        print(f"❌ 应用程序API调用测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    main()