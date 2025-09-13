#!/usr/bin/env python3
"""
诊断Worker数量配置问题
"""
import sys
from pathlib import Path

# 添加src路径
sys.path.insert(0, str(Path(__file__).parent / "src"))

from config import AppConfig
from task_manager import TaskManager

def diagnose_worker_count_config():
    """诊断Worker数量配置问题"""
    print("🔍 开始诊断Worker数量配置...")
    
    # 1. 检查配置加载
    print(f"\n📋 配置加载检查:")
    try:
        config = AppConfig()
        print(f"   ✅ AppConfig加载成功")
        
        # 检查max_concurrent_requests配置
        if hasattr(config, 'max_concurrent_requests'):
            print(f"   ✅ max_concurrent_requests: {config.max_concurrent_requests}")
        else:
            print(f"   ❌ max_concurrent_requests属性不存在")
        
        # 检查其他相关配置
        relevant_attrs = [attr for attr in dir(config) if 'concurrent' in attr.lower() or 'worker' in attr.lower() or 'max' in attr.lower()]
        print(f"   📋 相关配置属性:")
        for attr in relevant_attrs:
            if not attr.startswith('_'):
                try:
                    value = getattr(config, attr)
                    print(f"      - {attr}: {value}")
                except Exception as e:
                    print(f"      - {attr}: 访问失败 - {e}")
                    
    except Exception as e:
        print(f"   ❌ AppConfig加载失败: {e}")
        return
    
    # 2. 检查TaskManager默认参数
    print(f"\n🔧 TaskManager参数检查:")
    try:
        # 检查默认创建
        task_manager_default = TaskManager()
        print(f"   📋 默认TaskManager:")
        print(f"      - max_concurrent (默认): {task_manager_default.concurrency_manager.max_concurrent}")
        
        # 检查带参数创建
        if hasattr(config, 'max_concurrent_requests'):
            task_manager_config = TaskManager(max_concurrent=config.max_concurrent_requests)
            print(f"   📋 配置TaskManager:")
            print(f"      - max_concurrent (配置): {task_manager_config.concurrency_manager.max_concurrent}")
            
            # 模拟worker创建过程
            print(f"   🔄 模拟worker创建:")
            worker_count = task_manager_config.concurrency_manager.max_concurrent
            worker_names = [f"worker-{i}" for i in range(worker_count)]
            print(f"      - 将创建的worker: {worker_names}")
            print(f"      - worker总数: {len(worker_names)}")
        else:
            print(f"   ⚠️  无法使用配置创建TaskManager，max_concurrent_requests不存在")
            
    except Exception as e:
        print(f"   ❌ TaskManager创建失败: {e}")
    
    # 3. 检查.env文件配置
    print(f"\n📄 .env文件配置检查:")
    env_file = Path(".env")
    if env_file.exists():
        try:
            with open(env_file, 'r', encoding='utf-8') as f:
                env_content = f.read()
            
            # 查找相关配置行
            lines = env_content.split('\n')
            concurrent_lines = [line for line in lines if 'concurrent' in line.lower() and not line.strip().startswith('#')]
            
            if concurrent_lines:
                print(f"   📋 相关配置行:")
                for line in concurrent_lines:
                    print(f"      {line}")
            else:
                print(f"   ⚠️  未找到concurrent相关配置")
                
        except Exception as e:
            print(f"   ❌ 读取.env文件失败: {e}")
    else:
        print(f"   ⚠️  .env文件不存在")
    
    print(f"\n🔬 诊断结论:")
    print(f"   - 检查TaskManager是否从配置正确读取max_concurrent参数")
    print(f"   - 检查main.py中TaskManager的创建方式")
    print(f"   - 可能的修复: 确保TaskManager(max_concurrent=config.max_concurrent_requests)")

if __name__ == "__main__":
    diagnose_worker_count_config()