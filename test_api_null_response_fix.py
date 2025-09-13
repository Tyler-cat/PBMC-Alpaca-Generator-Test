#!/usr/bin/env python3
"""
测试API客户端空响应处理修复
验证所有API客户端都能正确处理None响应，不会崩溃
"""

import asyncio
import json
from unittest.mock import MagicMock, AsyncMock
from pathlib import Path
import sys

# 添加项目路径到sys.path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from src.api_client import (
    OpenRouterClient, 
    SiliconFlowClient, 
    GeminiClient, 
    CustomClient
)
from src.config import APIProviderConfig

def create_mock_config(provider_type: str) -> APIProviderConfig:
    """创建测试用的API配置"""
    return APIProviderConfig(
        provider_type=provider_type,
        api_key="test_key",
        model="test_model",
        endpoint="https://test.api.com",
        max_tokens=1000,
        temperature=0.7,
        request_timeout=60,
        request_interval=0.1
    )

class MockResponse:
    """模拟HTTP响应"""
    def __init__(self, status=200, json_data=None, text_data=""):
        self.status = status
        self._json_data = json_data
        self._text_data = text_data
        self.headers = {"content-type": "application/json"}
    
    async def json(self):
        return self._json_data
    
    async def text(self):
        return self._text_data

async def test_openrouter_null_response():
    """测试OpenRouter客户端处理空响应"""
    print("=== 测试OpenRouter空响应处理 ===")
    
    config = create_mock_config("openrouter")
    client = OpenRouterClient(config)
    
    # 初始化客户端
    await client.initialize()
    
    try:
        # 模拟返回None的响应
        mock_response = MockResponse(status=200, json_data=None)
        
        # 创建mock session
        mock_session = MagicMock()
        mock_post = AsyncMock()
        mock_post.return_value.__aenter__ = AsyncMock(return_value=mock_response)
        mock_post.return_value.__aexit__ = AsyncMock(return_value=None)
        mock_session.post = mock_post
        
        client.session = mock_session
        
        # 调用API方法
        response = await client.generate_questions("Test prompt")
        
        # 验证处理结果
        assert not response.success, "应该返回失败状态"
        assert "空数据" in response.error_message, f"错误信息应包含'空数据'，实际: {response.error_message}"
        
        print("✅ OpenRouter空响应处理测试通过")
        return True
        
    except Exception as e:
        print(f"❌ OpenRouter测试失败: {e}")
        return False
    finally:
        await client.cleanup()

async def test_siliconflow_null_response():
    """测试SiliconFlow客户端处理空响应"""
    print("=== 测试SiliconFlow空响应处理 ===")
    
    config = create_mock_config("siliconflow")
    client = SiliconFlowClient(config)
    
    await client.initialize()
    
    try:
        # 模拟返回None的响应
        mock_response = MockResponse(status=200, json_data=None, text_data="")
        
        # 创建mock session
        mock_session = MagicMock()
        mock_post = AsyncMock()
        mock_post.return_value.__aenter__ = AsyncMock(return_value=mock_response)
        mock_post.return_value.__aexit__ = AsyncMock(return_value=None)
        mock_session.post = mock_post
        
        client.session = mock_session
        
        # 调用API方法
        response = await client.generate_questions("Test prompt")
        
        # 验证处理结果
        assert not response.success, "应该返回失败状态"
        assert "空数据" in response.error_message, f"错误信息应包含'空数据'，实际: {response.error_message}"
        
        print("✅ SiliconFlow空响应处理测试通过")
        return True
        
    except Exception as e:
        print(f"❌ SiliconFlow测试失败: {e}")
        return False
    finally:
        await client.cleanup()

async def test_gemini_null_response():
    """测试Gemini客户端处理空响应"""
    print("=== 测试Gemini空响应处理 ===")
    
    config = create_mock_config("gemini")
    client = GeminiClient(config)
    
    await client.initialize()
    
    try:
        # 模拟返回None的响应
        mock_response = MockResponse(status=200, json_data=None)
        
        # 创建mock session
        mock_session = MagicMock()
        mock_post = AsyncMock()
        mock_post.return_value.__aenter__ = AsyncMock(return_value=mock_response)
        mock_post.return_value.__aexit__ = AsyncMock(return_value=None)
        mock_session.post = mock_post
        
        client.session = mock_session
        
        # 调用API方法
        response = await client.generate_questions("Test prompt")
        
        # 验证处理结果
        assert not response.success, "应该返回失败状态"
        assert "空数据" in response.error_message, f"错误信息应包含'空数据'，实际: {response.error_message}"
        
        print("✅ Gemini空响应处理测试通过")
        return True
        
    except Exception as e:
        print(f"❌ Gemini测试失败: {e}")
        return False
    finally:
        await client.cleanup()

async def test_custom_null_response():
    """测试Custom客户端处理空响应"""
    print("=== 测试Custom空响应处理 ===")
    
    config = create_mock_config("custom")
    client = CustomClient(config)
    
    await client.initialize()
    
    try:
        # 模拟返回None的响应
        mock_response = MockResponse(status=200, json_data=None, text_data="")
        
        # 创建mock session
        mock_session = MagicMock()
        mock_post = AsyncMock()
        mock_post.return_value.__aenter__ = AsyncMock(return_value=mock_response)
        mock_post.return_value.__aexit__ = AsyncMock(return_value=None)
        mock_session.post = mock_post
        
        client.session = mock_session
        
        # 调用API方法
        response = await client.generate_questions("Test prompt")
        
        # 验证处理结果
        assert not response.success, "应该返回失败状态"
        assert "空数据" in response.error_message, f"错误信息应包含'空数据'，实际: {response.error_message}"
        
        print("✅ Custom空响应处理测试通过")
        return True
        
    except Exception as e:
        print(f"❌ Custom测试失败: {e}")
        return False
    finally:
        await client.cleanup()

async def test_base_client_medical_answer_null_response():
    """测试BaseClient的generate_medical_answer方法空响应处理"""
    print("=== 测试BaseClient医学答案生成空响应处理 ===")
    
    config = create_mock_config("openrouter")
    client = OpenRouterClient(config)  # 使用OpenRouter作为具体实现
    
    await client.initialize()
    
    try:
        # 模拟返回None的响应
        mock_response = MockResponse(status=200, json_data=None)
        
        # 创建mock session
        mock_session = MagicMock()
        mock_post = AsyncMock()
        mock_post.return_value.__aenter__ = AsyncMock(return_value=mock_response)
        mock_post.return_value.__aexit__ = AsyncMock(return_value=None)
        mock_session.post = mock_post
        
        client.session = mock_session
        
        # 调用medical answer API方法
        result = await client.generate_medical_answer("Test medical prompt")
        
        # 验证处理结果 - 应该返回空字符串而不是崩溃
        assert result == "", f"应该返回空字符串，实际返回: {result}"
        
        print("✅ BaseClient医学答案生成空响应处理测试通过")
        return True
        
    except Exception as e:
        print(f"❌ BaseClient医学答案测试失败: {e}")
        return False
    finally:
        await client.cleanup()

async def main():
    """主测试函数"""
    print("API客户端空响应处理修复验证测试")
    print("=" * 50)
    
    tests = [
        test_openrouter_null_response,
        test_siliconflow_null_response,
        test_gemini_null_response,
        test_custom_null_response,
        test_base_client_medical_answer_null_response
    ]
    
    passed = 0
    total = len(tests)
    
    for test in tests:
        try:
            if await test():
                passed += 1
        except Exception as e:
            print(f"❌ 测试异常: {e}")
    
    print("\n" + "=" * 50)
    print(f"测试结果: {passed}/{total} 通过")
    
    if passed == total:
        print("\n🎉 所有API客户端空响应处理修复验证成功！")
        print("✅ 系统现在可以安全处理API返回的空数据")
        print("✅ 不会再出现 'NoneType' object has no attribute 'get' 错误")
        return 0
    else:
        print(f"\n❌ 仍有 {total - passed} 个测试未通过，需要进一步修复")
        return 1

if __name__ == "__main__":
    import sys
    sys.exit(asyncio.run(main()))