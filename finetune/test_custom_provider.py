#!/usr/bin/env python3
"""
测试自定义API提供商配置和功能
"""

import os
import json
from dotenv import load_dotenv
from src.config import load_config, get_available_providers

def test_custom_provider_config():
    """测试自定义提供商配置加载"""
    print("🔧 测试自定义API提供商配置...")
    
    # 设置测试环境变量
    os.environ.update({
        "CUSTOM_API_KEY": "test-key-12345",
        "CUSTOM_MODEL": "test-model-v1",
        "CUSTOM_ENDPOINT": "http://test.example.com/v1/chat/completions",
        "CUSTOM_AUTH_TYPE": "bearer",
        "CUSTOM_REQUEST_FORMAT": "openai", 
        "CUSTOM_RESPONSE_FORMAT": "openai",
        "CUSTOM_HEADERS": '{"User-Agent": "Test-Agent", "X-Custom": "test"}',
        "CUSTOM_PARAMS": '{"top_k": 40, "repetition_penalty": 1.2}',
        "API_PROVIDER": "custom"
    })
    
    # 加载配置
    config = load_config()
    
    print(f"📋 配置加载结果:")
    print(f"   • 默认提供商: {config.default_provider}")
    
    if config.custom:
        print(f"   • ✅ 自定义提供商配置:")
        print(f"     - endpoint: {config.custom.endpoint}")
        print(f"     - model: {config.custom.model}")
        print(f"     - auth_type: {config.custom.auth_type}")
        print(f"     - request_format: {config.custom.request_format}")
        print(f"     - response_format: {config.custom.response_format}")
        print(f"     - custom_headers: {config.custom.custom_headers}")
        print(f"     - custom_params: {config.custom.custom_params}")
    else:
        print(f"   • ❌ 自定义提供商配置未加载")
        return False
    
    # 检查可用提供商
    available_providers = get_available_providers(config)
    print(f"\n📡 可用API提供商:")
    for name, provider_config in available_providers.items():
        print(f"   • {name}: endpoint={provider_config.endpoint}")
    
    return True

def test_custom_client_creation():
    """测试自定义客户端创建"""
    print(f"\n🤖 测试自定义API客户端创建...")
    
    try:
        from src.api_client import APIClientFactory
        from src.config import load_config, get_available_providers
        
        config = load_config()
        available_providers = get_available_providers(config)
        
        if 'custom' in available_providers:
            custom_config = available_providers['custom']
            print(f"   • 创建自定义客户端...")
            client = APIClientFactory.create_client(custom_config)
            
            print(f"   • 客户端类型: {type(client).__name__}")
            print(f"   • API URL: {client.api_url}")
            print(f"   • 认证类型: {client.auth_type}")
            print(f"   • 请求格式: {client.request_format}")
            print(f"   • 响应格式: {client.response_format}")
            print(f"   • 自定义头数量: {len(client.custom_headers)}")
            print(f"   • 自定义参数数量: {len(client.custom_params)}")
            
            print(f"   • ✅ 自定义客户端创建成功")
            return True
        else:
            print(f"   • ❌ 自定义提供商不可用")
            return False
            
    except Exception as e:
        print(f"   • ❌ 自定义客户端创建失败: {e}")
        return False

def show_usage_examples():
    """展示使用示例"""
    print(f"\n💡 自定义提供商使用示例:")
    
    print(f"\n1. 基本配置 (.env文件):")
    print(f"   CUSTOM_API_KEY=your-api-key")
    print(f"   CUSTOM_MODEL=your-model")
    print(f"   CUSTOM_ENDPOINT=http://your-api.com/v1/chat/completions")
    print(f"   API_PROVIDER=custom")
    
    print(f"\n2. 高级配置 (支持不同认证方式):")
    print(f"   # Bearer Token认证 (默认)")
    print(f"   CUSTOM_AUTH_TYPE=bearer")
    print(f"   ")
    print(f"   # API Key认证")
    print(f"   CUSTOM_AUTH_TYPE=api_key")
    print(f"   ")
    print(f"   # Basic认证")
    print(f"   CUSTOM_AUTH_TYPE=basic")
    
    print(f"\n3. 请求格式配置:")
    print(f"   # OpenAI格式 (默认)")
    print(f"   CUSTOM_REQUEST_FORMAT=openai")
    print(f"   CUSTOM_RESPONSE_FORMAT=openai")
    print(f"   ")
    print(f"   # Claude格式")
    print(f"   CUSTOM_REQUEST_FORMAT=claude")
    print(f"   CUSTOM_RESPONSE_FORMAT=claude")
    print(f"   ")
    print(f"   # 自定义格式")
    print(f"   CUSTOM_REQUEST_FORMAT=custom")
    print(f"   CUSTOM_RESPONSE_FORMAT=custom")
    
    print(f"\n4. 参数合并配置:")
    print(f"   # 自定义请求头")
    print(f'   CUSTOM_HEADERS={{"User-Agent": "MyApp", "X-Version": "1.0"}}')
    print(f"   ")
    print(f"   # 自定义请求参数")
    print(f'   CUSTOM_PARAMS={{"top_k": 50, "do_sample": true, "seed": 42}}')

def main():
    """主测试函数"""
    print("=" * 60)
    print("🚀 自定义API提供商测试")
    print("=" * 60)
    
    # 测试配置加载
    config_ok = test_custom_provider_config()
    
    # 测试客户端创建
    client_ok = test_custom_client_creation()
    
    # 展示使用示例
    show_usage_examples()
    
    print(f"\n" + "=" * 60)
    print(f"📊 测试结果总结:")
    print(f"   • 配置加载: {'✅ 通过' if config_ok else '❌ 失败'}")
    print(f"   • 客户端创建: {'✅ 通过' if client_ok else '❌ 失败'}")
    
    if config_ok and client_ok:
        print(f"   • 🎉 自定义提供商架构测试成功！")
        print(f"   • 系统现在支持灵活的自定义API提供商配置")
        return True
    else:
        print(f"   • ⚠️ 某些测试失败，请检查配置")
        return False

if __name__ == "__main__":
    success = main()
    exit(0 if success else 1)