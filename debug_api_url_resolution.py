#!/usr/bin/env python3
"""
调试API URL解析问题
验证各个API客户端构造的URL是否正确
"""

import os
import sys
from pathlib import Path

# 添加src路径到Python路径
sys.path.insert(0, str(Path(__file__).parent / "src"))

from src.config import load_config, get_available_providers
from src.api_client import APIClientFactory

def debug_api_url_resolution():
    """调试API URL解析"""
    
    print("🔍 开始调试API URL解析...")
    
    # 加载配置
    config = load_config()
    print(f"✅ 配置加载完成，默认提供商: {config.default_provider}")
    
    # 获取可用提供商
    available_providers = get_available_providers(config)
    print(f"📋 可用提供商: {list(available_providers.keys())}")
    
    if not available_providers:
        print("❌ 没有找到可用的API提供商")
        return
    
    # 使用默认提供商
    provider_name = config.default_provider
    provider_config = available_providers.get(provider_name)
    
    if not provider_config:
        print(f"❌ 默认提供商 {provider_name} 不可用")
        return
    
    print(f"\n🔧 提供商配置详情 ({provider_name}):")
    print(f"   - provider_type: {provider_config.provider_type}")
    print(f"   - model: {provider_config.model}")
    print(f"   - endpoint: {provider_config.endpoint}")
    print(f"   - api_key: {provider_config.api_key[:20]}..." if provider_config.api_key else "   - api_key: None")
    
    # 创建API客户端
    try:
        client = APIClientFactory.create_client(provider_config)
        print(f"✅ API客户端创建成功: {type(client).__name__}")
        
        # 检查api_url属性
        if hasattr(client, 'api_url'):
            print(f"🔗 客户端api_url: {client.api_url}")
        else:
            print("⚠️ 客户端没有api_url属性")
        
        # 模拟generate_medical_answer中的URL构建逻辑
        print(f"\n🎯 模拟generate_medical_answer URL构建:")
        if hasattr(client, 'api_url'):
            api_url = client.api_url
            print(f"   - 使用子类定义的api_url: {api_url}")
        else:
            if provider_config.endpoint.endswith('/chat/completions'):
                api_url = provider_config.endpoint
                print(f"   - 使用完整endpoint: {api_url}")
            else:
                api_url = f"{provider_config.endpoint}/chat/completions"
                print(f"   - 拼接endpoint: {provider_config.endpoint} + /chat/completions = {api_url}")
        
        print(f"🌐 最终API URL: {api_url}")
        print(f"🤖 使用模型: {provider_config.model}")
        
        # 验证URL格式
        if api_url.startswith('http') and '/chat/completions' in api_url:
            print("✅ URL格式看起来正确")
        else:
            print("❌ URL格式可能有问题")
        
        # 检查模型名称是否有效
        valid_openrouter_models = [
            "openai/gpt-4o-mini",
            "openai/gpt-4o",
            "anthropic/claude-3-5-sonnet",
            "meta-llama/llama-3.1-8b-instruct:free"
        ]
        
        if provider_name == "openrouter":
            if provider_config.model in valid_openrouter_models:
                print("✅ OpenRouter模型名称看起来有效")
            else:
                print(f"⚠️ OpenRouter模型名称可能无效: {provider_config.model}")
                print(f"   建议使用: {', '.join(valid_openrouter_models)}")
        
    except Exception as e:
        print(f"❌ API客户端创建失败: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    debug_api_url_resolution()