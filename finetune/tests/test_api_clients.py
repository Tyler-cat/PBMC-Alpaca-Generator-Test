"""
API客户端测试用例
使用Mock对象测试API调用逻辑，避免实际API调用
"""
import pytest
import asyncio
import json
from unittest.mock import Mock, AsyncMock, patch, MagicMock
from pathlib import Path

import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.api_client import (
    APIClient, OpenRouterClient, SiliconFlowClient, GeminiClient,
    APIError, RateLimitError, AuthenticationError
)
from src.config import APIProviderConfig


class TestAPIClient:
    """API客户端基类测试"""
    
    def test_abstract_client_instantiation(self):
        """测试抽象客户端不能直接实例化"""
        with pytest.raises(TypeError):
            APIClient(APIProviderConfig(
                provider_type="test",
                api_key="test-key",
                model_name="test-model"
            ))


class TestOpenRouterClient:
    """OpenRouter客户端测试"""
    
    def setup_method(self):
        self.config = APIProviderConfig(
            provider_type="openrouter",
            api_key="test-openrouter-key",
            model_name="mistralai/mixtral-8x7b-instruct"
        )
        self.client = OpenRouterClient(self.config)
    
    @pytest.mark.asyncio
    async def test_successful_request(self):
        """测试成功的API请求"""
        # Mock响应数据
        mock_response_data = {
            "choices": [
                {
                    "message": {
                        "content": json.dumps([
                            "什么是PBMC？",
                            "PBMC在免疫反应中起什么作用？",
                            "如何分离PBMC细胞？"
                        ], ensure_ascii=False)
                    }
                }
            ],
            "usage": {
                "total_tokens": 150
            }
        }
        
        # Mock aiohttp ClientSession
        mock_response = AsyncMock()
        mock_response.status = 200
        mock_response.json.return_value = mock_response_data
        
        mock_session = AsyncMock()
        mock_session.post.return_value.__aenter__.return_value = mock_response
        
        with patch('aiohttp.ClientSession', return_value=mock_session):
            prompt = "基于这篇关于PBMC的论文生成问题："
            result = await self.client.generate_questions_async(prompt)
            
            assert result is not None
            assert "questions" in result
            assert "usage" in result
            assert len(result["questions"]) == 3
            assert "什么是PBMC？" in result["questions"]
    
    @pytest.mark.asyncio
    async def test_rate_limit_error(self):
        """测试速率限制错误处理"""
        mock_response = AsyncMock()
        mock_response.status = 429
        mock_response.json.return_value = {"error": {"message": "Rate limit exceeded"}}
        
        mock_session = AsyncMock()
        mock_session.post.return_value.__aenter__.return_value = mock_response
        
        with patch('aiohttp.ClientSession', return_value=mock_session):
            with pytest.raises(RateLimitError):
                await self.client.generate_questions_async("test prompt")
    
    @pytest.mark.asyncio
    async def test_authentication_error(self):
        """测试认证错误处理"""
        mock_response = AsyncMock()
        mock_response.status = 401
        mock_response.json.return_value = {"error": {"message": "Invalid API key"}}
        
        mock_session = AsyncMock()
        mock_session.post.return_value.__aenter__.return_value = mock_response
        
        with patch('aiohttp.ClientSession', return_value=mock_session):
            with pytest.raises(AuthenticationError):
                await self.client.generate_questions_async("test prompt")
    
    @pytest.mark.asyncio
    async def test_invalid_json_response(self):
        """测试无效JSON响应处理"""
        mock_response_data = {
            "choices": [
                {
                    "message": {
                        "content": "这不是一个有效的JSON格式"
                    }
                }
            ]
        }
        
        mock_response = AsyncMock()
        mock_response.status = 200
        mock_response.json.return_value = mock_response_data
        
        mock_session = AsyncMock()
        mock_session.post.return_value.__aenter__.return_value = mock_response
        
        with patch('aiohttp.ClientSession', return_value=mock_session):
            result = await self.client.generate_questions_async("test prompt")
            
            # 应该返回空结果或错误处理结果
            assert result is not None
            assert "questions" in result
            assert isinstance(result["questions"], list)
    
    @pytest.mark.asyncio
    async def test_timeout_handling(self):
        """测试超时处理"""
        mock_session = AsyncMock()
        mock_session.post.side_effect = asyncio.TimeoutError()
        
        with patch('aiohttp.ClientSession', return_value=mock_session):
            with pytest.raises(APIError):
                await self.client.generate_questions_async("test prompt")
    
    def test_request_headers(self):
        """测试请求头设置"""
        headers = self.client._get_headers()
        
        assert "Authorization" in headers
        assert headers["Authorization"] == f"Bearer {self.config.api_key}"
        assert headers["Content-Type"] == "application/json"
        assert "HTTP-Referer" in headers
        assert "X-Title" in headers


class TestSiliconFlowClient:
    """SiliconFlow客户端测试"""
    
    def setup_method(self):
        self.config = APIProviderConfig(
            provider_type="siliconflow",
            api_key="test-siliconflow-key",
            model_name="Qwen/Qwen2.5-72B-Instruct"
        )
        self.client = SiliconFlowClient(self.config)
    
    @pytest.mark.asyncio
    async def test_successful_request(self):
        """测试成功的API请求"""
        mock_response_data = {
            "choices": [
                {
                    "message": {
                        "content": json.dumps([
                            "PBMC细胞的主要功能是什么？",
                            "如何检测PBMC的激活状态？"
                        ], ensure_ascii=False)
                    }
                }
            ],
            "usage": {
                "total_tokens": 100
            }
        }
        
        mock_response = AsyncMock()
        mock_response.status = 200
        mock_response.json.return_value = mock_response_data
        
        mock_session = AsyncMock()
        mock_session.post.return_value.__aenter__.return_value = mock_response
        
        with patch('aiohttp.ClientSession', return_value=mock_session):
            result = await self.client.generate_questions_async("test prompt")
            
            assert result is not None
            assert len(result["questions"]) == 2
            assert "PBMC细胞的主要功能是什么？" in result["questions"]
    
    def test_request_headers(self):
        """测试SiliconFlow特定的请求头"""
        headers = self.client._get_headers()
        
        assert "Authorization" in headers
        assert headers["Authorization"] == f"Bearer {self.config.api_key}"
        assert headers["Content-Type"] == "application/json"


class TestGeminiClient:
    """Gemini客户端测试"""
    
    def setup_method(self):
        self.config = APIProviderConfig(
            provider_type="gemini",
            api_key="test-gemini-key",
            model_name="gemini-1.5-flash"
        )
        self.client = GeminiClient(self.config)
    
    @pytest.mark.asyncio
    async def test_successful_request(self):
        """测试Gemini API成功请求"""
        mock_response_data = {
            "candidates": [
                {
                    "content": {
                        "parts": [
                            {
                                "text": json.dumps([
                                    "什么是外周血单核细胞？",
                                    "PBMC在疾病诊断中的应用？"
                                ], ensure_ascii=False)
                            }
                        ]
                    }
                }
            ],
            "usageMetadata": {
                "totalTokenCount": 120
            }
        }
        
        mock_response = AsyncMock()
        mock_response.status = 200
        mock_response.json.return_value = mock_response_data
        
        mock_session = AsyncMock()
        mock_session.post.return_value.__aenter__.return_value = mock_response
        
        with patch('aiohttp.ClientSession', return_value=mock_session):
            result = await self.client.generate_questions_async("test prompt")
            
            assert result is not None
            assert len(result["questions"]) == 2
            assert "什么是外周血单核细胞？" in result["questions"]
    
    def test_gemini_url_construction(self):
        """测试Gemini URL构造"""
        url = self.client._construct_url()
        expected_url = f"https://generativelanguage.googleapis.com/v1beta/models/{self.config.model_name}:generateContent"
        
        assert url == expected_url
    
    @pytest.mark.asyncio
    async def test_gemini_specific_error_handling(self):
        """测试Gemini特定的错误处理"""
        mock_response_data = {
            "error": {
                "code": 400,
                "message": "Invalid request format"
            }
        }
        
        mock_response = AsyncMock()
        mock_response.status = 400
        mock_response.json.return_value = mock_response_data
        
        mock_session = AsyncMock()
        mock_session.post.return_value.__aenter__.return_value = mock_response
        
        with patch('aiohttp.ClientSession', return_value=mock_session):
            with pytest.raises(APIError) as exc_info:
                await self.client.generate_questions_async("test prompt")
            
            assert "Invalid request format" in str(exc_info.value)


class TestAPIClientFactory:
    """API客户端工厂测试"""
    
    def test_create_openrouter_client(self):
        """测试创建OpenRouter客户端"""
        from src.api_client import create_api_client
        
        config = APIProviderConfig(
            provider_type="openrouter",
            api_key="test-key",
            model_name="test-model"
        )
        
        client = create_api_client(config)
        assert isinstance(client, OpenRouterClient)
    
    def test_create_siliconflow_client(self):
        """测试创建SiliconFlow客户端"""
        from src.api_client import create_api_client
        
        config = APIProviderConfig(
            provider_type="siliconflow",
            api_key="test-key",
            model_name="test-model"
        )
        
        client = create_api_client(config)
        assert isinstance(client, SiliconFlowClient)
    
    def test_create_gemini_client(self):
        """测试创建Gemini客户端"""
        from src.api_client import create_api_client
        
        config = APIProviderConfig(
            provider_type="gemini",
            api_key="test-key",
            model_name="test-model"
        )
        
        client = create_api_client(config)
        assert isinstance(client, GeminiClient)
    
    def test_invalid_provider_type(self):
        """测试无效的提供商类型"""
        from src.api_client import create_api_client
        
        config = APIProviderConfig(
            provider_type="invalid_provider",
            api_key="test-key",
            model_name="test-model"
        )
        
        with pytest.raises(ValueError) as exc_info:
            create_api_client(config)
        
        assert "Unsupported API provider" in str(exc_info.value)


class TestAPIErrorHandling:
    """API错误处理测试"""
    
    def test_api_error_creation(self):
        """测试API错误创建"""
        error = APIError("Test error message", status_code=500)
        assert str(error) == "Test error message"
        assert error.status_code == 500
    
    def test_rate_limit_error(self):
        """测试速率限制错误"""
        error = RateLimitError("Rate limit exceeded", retry_after=60)
        assert "Rate limit exceeded" in str(error)
        assert error.retry_after == 60
    
    def test_authentication_error(self):
        """测试认证错误"""
        error = AuthenticationError("Invalid API key")
        assert "Invalid API key" in str(error)


class TestConcurrentAPIRequests:
    """并发API请求测试"""
    
    def setup_method(self):
        self.config = APIProviderConfig(
            provider_type="openrouter",
            api_key="test-key",
            model_name="test-model"
        )
        self.client = OpenRouterClient(self.config)
    
    @pytest.mark.asyncio
    async def test_concurrent_requests(self):
        """测试并发API请求"""
        # Mock成功响应
        mock_response_data = {
            "choices": [
                {
                    "message": {
                        "content": json.dumps(["测试问题1", "测试问题2"], ensure_ascii=False)
                    }
                }
            ],
            "usage": {"total_tokens": 50}
        }
        
        mock_response = AsyncMock()
        mock_response.status = 200
        mock_response.json.return_value = mock_response_data
        
        mock_session = AsyncMock()
        mock_session.post.return_value.__aenter__.return_value = mock_response
        
        with patch('aiohttp.ClientSession', return_value=mock_session):
            # 创建多个并发任务
            tasks = [
                self.client.generate_questions_async(f"prompt {i}")
                for i in range(5)
            ]
            
            results = await asyncio.gather(*tasks, return_exceptions=True)
            
            # 验证所有请求都成功
            assert len(results) == 5
            for result in results:
                assert not isinstance(result, Exception)
                assert "questions" in result
                assert len(result["questions"]) == 2
    
    @pytest.mark.asyncio
    async def test_partial_failure_handling(self):
        """测试部分失败的处理"""
        # Mock部分成功、部分失败的响应
        success_response = AsyncMock()
        success_response.status = 200
        success_response.json.return_value = {
            "choices": [{"message": {"content": '["成功问题"]'}}],
            "usage": {"total_tokens": 25}
        }
        
        failure_response = AsyncMock()
        failure_response.status = 500
        failure_response.json.return_value = {"error": {"message": "Server error"}}
        
        mock_session = AsyncMock()
        # 模拟前两个成功，后面的失败
        mock_session.post.return_value.__aenter__.side_effect = [
            success_response, success_response, failure_response, failure_response
        ]
        
        with patch('aiohttp.ClientSession', return_value=mock_session):
            tasks = [
                self.client.generate_questions_async(f"prompt {i}")
                for i in range(4)
            ]
            
            results = await asyncio.gather(*tasks, return_exceptions=True)
            
            # 前两个应该成功，后两个应该是异常
            assert len(results) == 4
            assert not isinstance(results[0], Exception)
            assert not isinstance(results[1], Exception)
            assert isinstance(results[2], Exception)
            assert isinstance(results[3], Exception)


class TestResponseParsing:
    """响应解析测试"""
    
    def setup_method(self):
        self.config = APIProviderConfig(
            provider_type="openrouter",
            api_key="test-key",
            model_name="test-model"
        )
        self.client = OpenRouterClient(self.config)
    
    def test_parse_valid_json_questions(self):
        """测试解析有效的JSON问题列表"""
        content = json.dumps([
            "什么是PBMC？",
            "PBMC在免疫系统中的作用？",
            "如何分离和纯化PBMC？"
        ], ensure_ascii=False)
        
        questions = self.client._parse_questions(content)
        
        assert len(questions) == 3
        assert "什么是PBMC？" in questions
        assert "PBMC在免疫系统中的作用？" in questions
    
    def test_parse_malformed_json(self):
        """测试解析格式错误的JSON"""
        malformed_content = '["问题1", "问题2"'  # 缺少结束括号
        
        questions = self.client._parse_questions(malformed_content)
        
        # 应该返回空列表或进行错误恢复
        assert isinstance(questions, list)
    
    def test_parse_non_list_json(self):
        """测试解析非列表格式的JSON"""
        non_list_content = json.dumps({
            "questions": ["问题1", "问题2"],
            "metadata": {"count": 2}
        }, ensure_ascii=False)
        
        questions = self.client._parse_questions(non_list_content)
        
        # 应该尝试提取questions字段或返回空列表
        assert isinstance(questions, list)
    
    def test_parse_empty_response(self):
        """测试解析空响应"""
        empty_content = ""
        
        questions = self.client._parse_questions(empty_content)
        
        assert isinstance(questions, list)
        assert len(questions) == 0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])