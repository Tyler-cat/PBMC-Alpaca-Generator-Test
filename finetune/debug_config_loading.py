#!/usr/bin/env python3
"""
配置加载诊断工具
验证.env文件环境变量是否被正确加载
"""

import os
import sys
from pathlib import Path

def debug_env_loading():
    """调试环境变量加载"""
    print("🔧 配置加载诊断工具")
    print("=" * 50)
    
    # 1. 检查.env文件是否存在
    env_file = Path('.env')
    if env_file.exists():
        print(f"✅ .env文件存在: {env_file.absolute()}")
        print(f"   文件大小: {env_file.stat().st_size} 字节")
    else:
        print(f"❌ .env文件不存在: {env_file.absolute()}")
        return False
    
    # 2. 手动读取.env文件内容
    print(f"\n📄 手动解析.env文件:")
    print("-" * 30)
    env_vars_from_file = {}
    try:
        with open('.env', 'r', encoding='utf-8') as f:
            for line_num, line in enumerate(f, 1):
                line = line.strip()
                if line and not line.startswith('#') and '=' in line:
                    key, value = line.split('=', 1)
                    key, value = key.strip(), value.strip()
                    env_vars_from_file[key] = value
                    if key in ['MAX_CONCURRENT_REQUESTS', 'API_TIMEOUT', 'MAX_RETRIES', 'RETRY_DELAY']:
                        print(f"  第{line_num}行: {key}={value}")
    except Exception as e:
        print(f"❌ 读取.env文件失败: {e}")
        return False
    
    # 3. 不加载dotenv，直接查看系统环境变量
    print(f"\n🌍 系统环境变量 (dotenv加载前):")
    print("-" * 30)
    key_vars = ['MAX_CONCURRENT_REQUESTS', 'API_TIMEOUT', 'MAX_RETRIES', 'RETRY_DELAY']
    for key in key_vars:
        value = os.environ.get(key)
        print(f"  {key}: {value if value is not None else '未设置'}")
    
    # 4. 加载dotenv并检查
    try:
        from dotenv import load_dotenv
        print(f"\n📦 加载python-dotenv...")
        
        # 显式加载.env文件
        load_result = load_dotenv('.env', override=True)
        print(f"  load_dotenv()返回值: {load_result}")
        
        print(f"\n🌍 系统环境变量 (dotenv加载后):")
        print("-" * 30)
        for key in key_vars:
            env_value = os.environ.get(key)
            file_value = env_vars_from_file.get(key, '未在文件中找到')
            match_status = "✅" if str(env_value) == str(file_value) else "❌"
            print(f"  {key}:")
            print(f"    环境变量: {env_value if env_value is not None else '未设置'}")
            print(f"    文件中值: {file_value}")
            print(f"    匹配状态: {match_status}")
        
    except ImportError:
        print(f"❌ python-dotenv未安装")
        return False
    except Exception as e:
        print(f"❌ 加载dotenv失败: {e}")
        return False
    
    # 5. 测试config.py的加载逻辑
    print(f"\n⚙️ 测试config.py加载逻辑:")
    print("-" * 30)
    try:
        # 重新导入以确保最新配置
        if 'src.config' in sys.modules:
            del sys.modules['src.config']
        
        from src.config import load_config
        config = load_config()
        
        print(f"  max_concurrent_requests: {config.max_concurrent_requests}")
        print(f"  request_timeout: {config.request_timeout}")
        print(f"  max_retries: {config.max_retries}")
        print(f"  retry_delay: {config.retry_delay}")
        
        # 对比分析
        expected_values = {
            'max_concurrent_requests': int(env_vars_from_file.get('MAX_CONCURRENT_REQUESTS', '10')),
            'request_timeout': int(env_vars_from_file.get('API_TIMEOUT', '60')),
            'max_retries': int(env_vars_from_file.get('MAX_RETRIES', '3')),
            'retry_delay': float(env_vars_from_file.get('RETRY_DELAY', '2.0'))
        }
        
        print(f"\n📊 配置对比:")
        print("-" * 30)
        for key, expected in expected_values.items():
            actual = getattr(config, key)
            match_status = "✅" if actual == expected else "❌"
            print(f"  {key}: 期望={expected}, 实际={actual} {match_status}")
            
    except Exception as e:
        print(f"❌ 测试config.py失败: {e}")
        import traceback
        traceback.print_exc()
        return False
    
    return True

def main():
    """主函数"""
    success = debug_env_loading()
    
    if success:
        print(f"\n✅ 配置诊断完成")
    else:
        print(f"\n❌ 配置诊断失败")
    
    return success

if __name__ == "__main__":
    main()