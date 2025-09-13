#!/usr/bin/env python3
"""
测试SiliconFlow环境变量配置是否正常工作
"""

import os
from dotenv import load_dotenv
from src.config import load_config, get_available_providers

def test_siliconflow_config():
    """测试SiliconFlow配置加载"""
    print("🔧 测试SiliconFlow环境变量配置...")
    
    # 加载环境变量
    load_dotenv()
    
    # 显示当前环境变量
    siliconflow_base_url = os.getenv("SILICONFLOW_BASE_URL")
    siliconflow_api_key = os.getenv("SILICONFLOW_API_KEY")
    siliconflow_model = os.getenv("SILICONFLOW_MODEL")
    api_provider = os.getenv("API_PROVIDER")
    
    print(f"📋 环境变量读取结果:")
    print(f"   • SILICONFLOW_BASE_URL: {siliconflow_base_url}")
    print(f"   • SILICONFLOW_API_KEY: {'✅ 已设置' if siliconflow_api_key else '❌ 未设置'}")
    print(f"   • SILICONFLOW_MODEL: {siliconflow_model}")
    print(f"   • API_PROVIDER: {api_provider}")
    
    # 加载完整配置
    try:
        config = load_config()
        print(f"\n🏗️ 配置加载结果:")
        print(f"   • 默认提供商: {config.default_provider}")
        
        # 检查SiliconFlow配置
        if config.siliconflow:
            print(f"   • SiliconFlow 配置:")
            print(f"     - endpoint: {config.siliconflow.endpoint}")
            print(f"     - model: {config.siliconflow.model}")
            print(f"     - api_key: {'✅ 已设置' if config.siliconflow.api_key else '❌ 未设置'}")
            print(f"     - provider_type: {config.siliconflow.provider_type}")
        else:
            print(f"   • ❌ SiliconFlow配置未加载")
        
        # 检查可用提供商
        available_providers = get_available_providers(config)
        print(f"\n📡 可用API提供商:")
        for name, provider_config in available_providers.items():
            print(f"   • {name}: endpoint={provider_config.endpoint}")
            
        return True
        
    except Exception as e:
        print(f"❌ 配置加载失败: {e}")
        return False

def test_api_client_initialization():
    """测试API客户端初始化"""
    print(f"\n🤖 测试API客户端初始化...")
    
    try:
        from src.api_client import APIClientFactory
        from src.config import load_config, get_available_providers
        
        config = load_config()
        available_providers = get_available_providers(config)
        
        if 'siliconflow' in available_providers:
            siliconflow_config = available_providers['siliconflow']
            print(f"   • 创建SiliconFlow客户端...")
            client = APIClientFactory.create_client(siliconflow_config)
            
            print(f"   • 客户端API URL: {client.api_url}")
            print(f"   • 预期URL应包含: {siliconflow_config.endpoint}")
            
            if client.api_url == siliconflow_config.endpoint:
                print(f"   • ✅ API URL配置正确")
                return True
            else:
                print(f"   • ❌ API URL配置错误")
                return False
        else:
            print(f"   • ❌ SiliconFlow提供商不可用")
            return False
            
    except Exception as e:
        print(f"   • ❌ API客户端初始化失败: {e}")
        return False

def main():
    """主测试函数"""
    print("=" * 60)
    print("🚀 SiliconFlow环境变量配置测试")
    print("=" * 60)
    
    # 测试配置加载
    config_ok = test_siliconflow_config()
    
    # 测试客户端初始化
    client_ok = test_api_client_initialization()
    
    print(f"\n" + "=" * 60)
    print(f"📊 测试结果总结:")
    print(f"   • 配置加载: {'✅ 通过' if config_ok else '❌ 失败'}")
    print(f"   • 客户端初始化: {'✅ 通过' if client_ok else '❌ 失败'}")
    
    if config_ok and client_ok:
        print(f"   • 🎉 所有测试通过！SILICONFLOW_BASE_URL环境变量配置正常工作")
        return True
    else:
        print(f"   • ⚠️ 某些测试失败，请检查配置")
        return False

if __name__ == "__main__":
    success = main()
    exit(0 if success else 1)