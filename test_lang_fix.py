#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
验证语言配置修复效果的测试脚本
"""

import os
import sys
from pathlib import Path

# 添加项目根目录到sys.path
sys.path.insert(0, str(Path(__file__).parent))

# 导入修复后的模块
from tools.generate_alpaca import build_think_block, get_current_lang

def test_language_configuration():
    """测试语言配置是否正确工作"""
    
    print("=" * 60)
    print("语言配置修复验证测试")
    print("=" * 60)
    
    # 测试不同语言配置
    test_configs = [
        {"ALPACA_LANG": "en", "expected": "en"},
        {"ALPACA_LANG": "zh", "expected": "zh"},
        {"ALPACA_LANG": "bi", "expected": "bi"},
        {"ALPACA_LANG": "", "expected": "en"},  # 空值应该回退到英文
        {"ALPACA_LANG": "invalid", "expected": "en"},  # 无效值应该回退到英文
    ]
    
    for i, test_config in enumerate(test_configs, 1):
        print(f"\n测试 {i}: ALPACA_LANG={test_config['ALPACA_LANG']}")
        
        # 设置环境变量
        if test_config["ALPACA_LANG"]:
            os.environ["ALPACA_LANG"] = test_config["ALPACA_LANG"]
        else:
            os.environ.pop("ALPACA_LANG", None)
        
        # 重新导入模块以获取更新的配置
        import importlib
        import tools.generate_alpaca
        importlib.reload(tools.generate_alpaca)
        
        # 测试get_current_lang函数
        current_lang = tools.generate_alpaca.get_current_lang()
        print(f"  get_current_lang() 返回: {current_lang}")
        print(f"  预期: {test_config['expected']}")
        
        if current_lang == test_config["expected"]:
            print(f"  ✅ 通过")
        else:
            print(f"  ❌ 失败")
        
        # 测试build_think_block函数的多语言支持
        print(f"  测试 build_think_block 多语言输出:")
        think_block = tools.generate_alpaca.build_think_block(
            question="测试问题",
            evidence=["测试证据1", "测试证据2"],
            lang=current_lang
        )
        
        # 检查输出是否包含预期语言的关键词
        language_keywords = {
            "en": ["Task understanding", "Evidence excerpts", "Key information"],
            "zh": ["任务理解", "证据摘录", "关键信息"],
            "bi": ["Task understanding", "任务理解", "Evidence excerpts", "证据摘录"]
        }
        
        expected_keywords = language_keywords.get(current_lang, language_keywords["en"])
        found_keywords = [kw for kw in expected_keywords if kw in think_block]
        
        print(f"    找到的关键词: {found_keywords}")
        print(f"    预期关键词数量: {len(expected_keywords)}")
        
        if len(found_keywords) >= len(expected_keywords) // 2:  # 至少找到一半的关键词
            print(f"    ✅ 语言模板正确")
        else:
            print(f"    ❌ 语言模板可能有问题")
            print(f"    输出预览: {think_block[:200]}...")
    
    print("\n" + "=" * 60)
    print("验证测试完成")
    print("=" * 60)

if __name__ == "__main__":
    test_language_configuration()