#!/usr/bin/env python3
"""
应用程序API调用 vs 独立测试对比诊断
"""

import os
import sys
import json

# 添加项目路径
sys.path.append('.')

from src.config import APIProviderConfig
from src.api_client import SiliconFlowClient
from loguru import logger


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


def test_app_api_client():
    """测试应用程序的API客户端实现"""
    
    print("🔍 测试应用程序API客户端实现")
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
    
    # 3. 测试SiliconFlowClient初始化
    try:
        client = SiliconFlowClient(config)
        print("✅ SiliconFlowClient创建成功")
        print(f"  api_url: {client.api_url}")
        print(f"  session初始状态: {client.session}")
        
    except Exception as e:
        print(f"❌ SiliconFlowClient创建失败: {e}")
        return False
    
    # 4. 测试会话手动初始化
    print("\n🔧 测试会话初始化:")
    try:
        client.initialize()
        print(f"✅ 会话初始化成功")
        print(f"  session状态: {type(client.session)}")
        print(f"  session对象: {client.session}")
        
    except Exception as e:
        print(f"❌ 会话初始化失败: {e}")
        return False
    
    # 5. 测试with上下文管理器
    print("\n🔧 测试上下文管理器:")
    try:
        with SiliconFlowClient(config) as test_client:
            print(f"✅ 上下文管理器成功")
            print(f"  session状态: {type(test_client.session)}")
            
            # 6. 进行实际API调用测试
            print("\n💬 测试API调用:")
            test_prompt = "请简单回复一句话用于测试。"
            
            # 启用详细日志
            logger.add(sys.stdout, format="{time} | {level} | {message}", level="DEBUG")
            
            response = test_client.generate_questions(test_prompt)
            
            print(f"API调用结果:")
            print(f"  success: {response.success}")
            print(f"  questions数量: {len(response.questions)}")
            print(f"  error_message: {response.error_message}")
            print(f"  metadata: {response.metadata}")
            
            if response.success:
                print("✅ 应用程序API调用成功!")
                return True
            else:
                print(f"❌ 应用程序API调用失败: {response.error_message}")
                return False
                
    except Exception as e:
        print(f"❌ 上下文管理器测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False
    

def main():
    """主函数"""
    print("应用程序 vs 独立测试对比诊断工具")
    print("正在分析应用程序API调用逻辑...")
    
    success = test_app_api_client()
    
    print("\n" + "=" * 50)
    if success:
        print("✅ 应用程序API客户端工作正常")
        print("问题可能在应用程序的其他部分（如配置加载、日志过滤等）")
    else:
        print("❌ 发现应用程序API客户端问题")
        print("需要进一步修复API客户端实现")


if __name__ == "__main__":
    main()