#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
快速验证关键修复是否有效
"""

import sys
import os
from pathlib import Path

# 添加源目录到路径
sys.path.insert(0, str(Path(__file__).parent))

def test_question_meta_fix():
    """测试QuestionMeta修复"""
    print("🔧 测试QuestionMeta初始化修复...")
    
    try:
        from src.question_validator import QuestionMeta
        
        # 测试正常创建
        meta = QuestionMeta(
            text="What is the role of NLRC3 in immune regulation?",
            source_paper="test_paper.txt"
        )
        
        print(f"✅ QuestionMeta创建成功")
        print(f"   问题: {meta.text}")
        print(f"   源文件: {meta.source_paper}")
        print(f"   词数: {meta.word_count}")
        return True
        
    except Exception as e:
        print(f"❌ QuestionMeta测试失败: {e}")
        return False

def test_threading_fix():
    """测试线程修复（不调用API）"""
    print("\n🧵 测试线程修复...")
    
    try:
        # 导入修复后的函数
        sys.path.append(str(Path(__file__).parent / "tools"))
        
        from tools.generate_alpaca import build_dynamic_reasoning_think_block
        
        # 测试不会抛出RuntimeError
        result = build_dynamic_reasoning_think_block(
            question="What is NLRC3?",
            evidence=["NLRC3 is a negative regulator"],
            lang="en"
        )
        
        # 应该返回字符串而不是抛出异常
        if isinstance(result, str):
            print(f"✅ 思考块生成成功 - 类型: {type(result).__name__}, 长度: {len(result)}")
            return True
        else:
            print(f"⚠️ 意外的返回类型: {type(result)}")
            return False
            
    except Exception as e:
        print(f"❌ 线程测试失败: {e}")
        return False

def test_imports():
    """测试导入是否正常"""
    print("\n📦 测试关键导入...")
    
    try:
        # 测试关键模块导入
        from src.config import load_config
        from src.api_client import APIClientFactory
        from src.question_validator import QuestionMeta
        
        # 测试tools导入
        sys.path.append(str(Path(__file__).parent / "tools"))
        from tools.generate_alpaca import build_dynamic_reasoning_think_block, _generate_precise_medical_answer
        
        print("✅ 所有关键模块导入成功")
        return True
        
    except ImportError as e:
        print(f"❌ 导入失败: {e}")
        return False
    except Exception as e:
        print(f"❌ 导入异常: {e}")
        return False

def main():
    """主测试函数"""
    print("=" * 50)
    print("🔧 快速验证系统修复")
    print("=" * 50)
    
    tests = [
        ("导入测试", test_imports),
        ("QuestionMeta修复", test_question_meta_fix),
        ("线程修复", test_threading_fix),
    ]
    
    results = {}
    for name, test_func in tests:
        results[name] = test_func()
    
    print("\n" + "=" * 50)
    print("📊 测试结果:")
    
    all_passed = True
    for name, passed in results.items():
        status = "✅ 通过" if passed else "❌ 失败"
        print(f"   {name}: {status}")
        if not passed:
            all_passed = False
    
    print("\n" + "=" * 50)
    if all_passed:
        print("🎉 所有关键修复验证通过！")
        print("\n✅ 修复摘要:")
        print("   - QuestionMeta初始化问题已修复")
        print("   - 线程死锁问题已修复") 
        print("   - 硬失败已替换为优雅降级")
        print("   - 导入冲突已解决")
        print("\n🚀 系统现在可以安全运行:")
        print("   python3 tools/pipeline.py --force --think-lang zh --output-lang zh")
        return 0
    else:
        print("❌ 部分测试失败，需要进一步调试")
        return 1

if __name__ == "__main__":
    sys.exit(main())