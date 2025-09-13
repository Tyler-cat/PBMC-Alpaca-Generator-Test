#!/usr/bin/env python3
"""
测试.env配置加载功能
"""
import sys
import os
sys.path.append('src')

from config import load_config, get_available_providers

def test_env_config():
    """测试环境变量配置加载"""
    print("🧪 测试.env配置加载功能...")
    
    try:
        # 加载配置
        config = load_config()
        
        print("\n✅ 配置加载成功!")
        
        # 测试API提供商配置
        providers = get_available_providers(config)
        print(f"\n📡 可用的API提供商 ({len(providers)}个):")
        
        for provider_name, provider_config in providers.items():
            print(f"   • {provider_name}:")
            print(f"     - 模型: {provider_config.model}")
            print(f"     - Max Tokens: {provider_config.max_tokens}")
            print(f"     - Temperature: {provider_config.temperature}")
            print(f"     - 请求超时: {provider_config.request_timeout}秒")
        
        # 显示其他重要配置
        print(f"\n⚙️  其他配置:")
        print(f"   • 文本分块: {'启用' if config.enable_chunking else '禁用'}")
        print(f"   • 分块大小: {config.chunk_size} 字符")
        print(f"   • 每次最大问题数: {config.max_questions_per_request}")
        print(f"   • 问题最小长度: {config.min_question_length}")
        print(f"   • AI质量验证: {'启用' if config.enable_ai_quality_validation else '禁用'}")
        
        return True
        
    except Exception as e:
        print(f"❌ 配置加载失败: {e}")
        return False

if __name__ == "__main__":
    success = test_env_config()
    exit(0 if success else 1)