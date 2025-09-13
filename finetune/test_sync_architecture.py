#!/usr/bin/env python3
"""
最小化同步架构测试脚本
直接测试API客户端的同步调用是否正常工作
"""

import sys
import os
from pathlib import Path

# 添加src目录到Python路径
sys.path.insert(0, str(Path(__file__).parent / "src"))

def test_imports():
    """测试核心模块导入"""
    print("🧪 测试模块导入...")
    
    try:
        import requests
        print("✅ requests包可用")
    except ImportError as e:
        print(f"❌ requests导入失败: {e}")
        return False
    
    try:
        from api_client import OpenRouterClient, SiliconFlowClient, GeminiClient
        print("✅ API客户端类导入成功")
    except ImportError as e:
        print(f"❌ API客户端导入失败: {e}")
        return False
    
    try:
        from config import APIProviderConfig
        print("✅ 配置类导入成功")
    except ImportError as e:
        print(f"❌ 配置类导入失败: {e}")
        return False
    
    return True

def test_sync_api_client():
    """测试同步API客户端初始化"""
    print("\n🧪 测试同步API客户端...")
    
    try:
        from api_client import OpenRouterClient
        from config import APIProviderConfig
        
        # 创建测试配置
        config = APIProviderConfig(
            api_key="test_key",
            base_url="https://openrouter.ai/api/v1",
            model="gpt-3.5-turbo",
            max_tokens=100,
            temperature=0.7,
            request_timeout=30
        )
        
        # 创建API客户端（不实际调用API）
        client = OpenRouterClient(config)
        print("✅ OpenRouterClient创建成功")
        
        # 测试上下文管理器
        with client:
            print("✅ 上下文管理器进入成功")
            # 注意：这里不实际调用generate_questions，因为需要真实API密钥
            print("✅ 同步上下文管理器正常工作")
        
        print("✅ 上下文管理器退出成功")
        return True
        
    except Exception as e:
        print(f"❌ 同步API客户端测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_config_functions():
    """测试配置模块的同步函数"""
    print("\n🧪 测试配置模块同步函数...")
    
    try:
        from config import validate_api_provider_availability, get_fallback_provider_config
        
        # 测试函数是否为同步函数（不是协程）
        import inspect
        
        if inspect.iscoroutinefunction(validate_api_provider_availability):
            print("❌ validate_api_provider_availability仍然是异步函数")
            return False
        else:
            print("✅ validate_api_provider_availability已转换为同步函数")
        
        if inspect.iscoroutinefunction(get_fallback_provider_config):
            print("❌ get_fallback_provider_config仍然是异步函数")
            return False
        else:
            print("✅ get_fallback_provider_config已转换为同步函数")
        
        return True
        
    except Exception as e:
        print(f"❌ 配置函数测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False

def main():
    """主测试函数"""
    print("🚀 开始同步架构迁移验证测试")
    print("=" * 50)
    
    # 检查.env文件
    if not Path(".env").exists():
        print("⚠️ 警告：.env文件不存在，但测试可以继续")
    
    tests = [
        ("模块导入测试", test_imports),
        ("同步API客户端测试", test_sync_api_client),
        ("配置函数同步化测试", test_config_functions),
    ]
    
    passed = 0
    total = len(tests)
    
    for test_name, test_func in tests:
        print(f"\n📋 执行 {test_name}...")
        try:
            if test_func():
                passed += 1
                print(f"✅ {test_name} 通过")
            else:
                print(f"❌ {test_name} 失败")
        except Exception as e:
            print(f"❌ {test_name} 异常: {e}")
    
    print("\n" + "=" * 50)
    print(f"📊 测试结果: {passed}/{total} 通过")
    
    if passed == total:
        print("🎉 同步架构迁移验证成功！")
        print("核心API客户端已成功从异步迁移到同步架构")
        return True
    else:
        print("⚠️ 部分测试失败，需要进一步检查")
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)