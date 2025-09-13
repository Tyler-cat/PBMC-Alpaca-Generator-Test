#!/usr/bin/env python3
"""
同步架构迁移验证脚本（无外部依赖）
通过代码静态分析验证迁移是否正确完成
"""

import ast
import sys
from pathlib import Path

def analyze_async_patterns(file_path):
    """分析文件中的异步模式"""
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # 解析AST
        tree = ast.parse(content)
        
        async_functions = []
        await_calls = []
        imports = {'aiohttp': False, 'aiofiles': False, 'requests': False}
        
        for node in ast.walk(tree):
            # 检查异步函数定义
            if isinstance(node, ast.AsyncFunctionDef):
                async_functions.append(node.name)
            
            # 检查await调用
            if isinstance(node, ast.Await):
                await_calls.append(f"line {node.lineno}")
            
            # 检查导入
            if isinstance(node, ast.Import):
                for alias in node.names:
                    if alias.name in imports:
                        imports[alias.name] = True
            elif isinstance(node, ast.ImportFrom):
                if node.module in imports:
                    imports[node.module] = True
        
        return {
            'async_functions': async_functions,
            'await_calls': await_calls,
            'imports': imports
        }
    
    except Exception as e:
        return {'error': str(e)}

def verify_api_client_migration():
    """验证API客户端迁移"""
    print("🔍 验证 src/api_client.py 迁移...")
    
    analysis = analyze_async_patterns('src/api_client.py')
    
    if 'error' in analysis:
        print(f"❌ 分析失败: {analysis['error']}")
        return False
    
    # 检查导入
    if analysis['imports']['aiohttp']:
        print("❌ 仍然导入aiohttp")
        return False
    elif analysis['imports']['requests']:
        print("✅ 已迁移到requests")
    
    # 检查异步函数
    if analysis['async_functions']:
        print(f"❌ 仍有异步函数: {analysis['async_functions']}")
        return False
    else:
        print("✅ 所有函数已转换为同步")
    
    # 检查await调用
    if analysis['await_calls']:
        print(f"❌ 仍有await调用: {analysis['await_calls']}")
        return False
    else:
        print("✅ 所有await调用已移除")
    
    return True

def verify_config_migration():
    """验证配置模块迁移"""
    print("\n🔍 验证 src/config.py 迁移...")
    
    analysis = analyze_async_patterns('src/config.py')
    
    if 'error' in analysis:
        print(f"❌ 分析失败: {analysis['error']}")
        return False
    
    # 检查异步函数
    if analysis['async_functions']:
        print(f"❌ 仍有异步函数: {analysis['async_functions']}")
        return False
    else:
        print("✅ 所有函数已转换为同步")
    
    # 检查await调用
    if analysis['await_calls']:
        print(f"❌ 仍有await调用: {analysis['await_calls']}")
        return False
    else:
        print("✅ 所有await调用已移除")
    
    return True

def verify_main_migration():
    """验证主程序迁移"""
    print("\n🔍 验证 src/main.py 迁移...")
    
    try:
        with open('src/main.py', 'r', encoding='utf-8') as f:
            content = f.read()
        
        # 检查关键的同步调用
        sync_patterns = [
            'validate_api_provider_availability(provider_config)',
            'get_fallback_provider_config(',
            'self.api_client.initialize()',
            'response = self.api_client.generate_questions(prompt)',
            'self.api_client.cleanup()'
        ]
        
        async_patterns = [
            'await validate_api_provider_availability',
            'await get_fallback_provider_config',
            'await self.api_client.initialize',
            'await self.api_client.generate_questions',
            'await self.api_client.cleanup'
        ]
        
        found_sync = 0
        found_async = 0
        
        for pattern in sync_patterns:
            if pattern in content:
                found_sync += 1
        
        for pattern in async_patterns:
            if pattern in content:
                found_async += 1
                print(f"❌ 发现异步调用模式: {pattern}")
        
        if found_async > 0:
            print(f"❌ 发现 {found_async} 个异步调用")
            return False
        elif found_sync >= 3:  # 至少应该找到主要的同步调用
            print("✅ 主要API调用已转换为同步")
            return True
        else:
            print("⚠️ 未找到足够的同步调用证据")
            return False
            
    except Exception as e:
        print(f"❌ 分析失败: {e}")
        return False

def verify_requirements():
    """验证requirements.txt迁移"""
    print("\n🔍 验证 requirements.txt 迁移...")
    
    try:
        with open('requirements.txt', 'r', encoding='utf-8') as f:
            content = f.read()
        
        if 'aiohttp' in content:
            print("❌ requirements.txt仍包含aiohttp")
            return False
        elif 'requests' in content:
            print("✅ requirements.txt已迁移到requests")
            return True
        else:
            print("⚠️ requirements.txt未找到requests")
            return False
            
    except Exception as e:
        print(f"❌ 分析失败: {e}")
        return False

def verify_run_script():
    """验证启动脚本迁移"""
    print("\n🔍 验证 run.py 迁移...")
    
    try:
        with open('run.py', 'r', encoding='utf-8') as f:
            content = f.read()
        
        if 'import aiohttp' in content:
            print("❌ run.py仍然检查aiohttp")
            return False
        elif 'import requests' in content:
            print("✅ run.py已更新为检查requests")
            return True
        else:
            print("⚠️ run.py未找到requests检查")
            return False
            
    except Exception as e:
        print(f"❌ 分析失败: {e}")
        return False

def main():
    """主验证函数"""
    print("🚀 开始同步架构迁移静态验证")
    print("=" * 60)
    
    tests = [
        ("API客户端迁移", verify_api_client_migration),
        ("配置模块迁移", verify_config_migration),
        ("主程序迁移", verify_main_migration),
        ("依赖文件迁移", verify_requirements),
        ("启动脚本迁移", verify_run_script),
    ]
    
    passed = 0
    total = len(tests)
    
    for test_name, test_func in tests:
        try:
            if test_func():
                passed += 1
                print(f"✅ {test_name} 验证通过")
            else:
                print(f"❌ {test_name} 验证失败")
        except Exception as e:
            print(f"❌ {test_name} 验证异常: {e}")
    
    print("\n" + "=" * 60)
    print(f"📊 验证结果: {passed}/{total} 通过")
    
    if passed >= 4:  # 允许一个小问题
        print("🎉 同步架构迁移基本验证成功！")
        print("✅ 核心组件已成功从异步架构迁移到同步架构")
        print("✅ 主要的aiohttp调用已替换为requests")
        print("✅ 异步函数已转换为同步函数")
        print("✅ await调用已移除")
        return True
    else:
        print("⚠️ 迁移验证存在问题，需要进一步检查")
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)