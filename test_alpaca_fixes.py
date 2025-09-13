#!/usr/bin/env python3
"""
Alpaca Generator 修复验证脚本
测试语言一致性、instruction字段清理和内容深度问题的修复
"""

import os
import json
import sys
from pathlib import Path

# 添加项目路径到sys.path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

# 导入修复后的模块
from tools.generate_alpaca import (
    sanitize_instruction_field,
    _extract_medical_insights,
    build_output_field,
    build_think_block,
    get_current_lang,
    get_think_lang
)

def test_instruction_sanitization():
    """测试instruction字段清理功能"""
    print("=== 测试 Instruction 字段清理 ===")
    
    test_cases = [
        {
            "input": '"question": "Could long-term use of propolis-based dental products affect the composition of immune cells in gingival tissue or saliva?",?',
            "expected_clean": "Could long-term use of propolis-based dental products affect the composition of immune cells in gingival tissue or saliva?"
        },
        {
            "input": '"reasoning_guidance": "Reason about how propolis components might influence immune cell recruitment?",',
            "expected_clean": "Reason about how propolis components might influence immune cell recruitment?"
        },
        {
            "input": 'How do PBMC populations change during aging?',
            "expected_clean": "How do PBMC populations change during aging?"
        }
    ]
    
    all_passed = True
    for i, case in enumerate(test_cases):
        result = sanitize_instruction_field(case["input"])
        if result == case["expected_clean"]:
            print(f"✓ 测试用例 {i+1}: PASS")
            print(f"  输入: {case['input']}")
            print(f"  输出: {result}")
        else:
            print(f"✗ 测试用例 {i+1}: FAIL")
            print(f"  输入: {case['input']}")
            print(f"  期望: {case['expected_clean']}")
            print(f"  实际: {result}")
            all_passed = False
    
    return all_passed

def test_language_consistency():
    """测试语言一致性"""
    print("\n=== 测试语言一致性 ===")
    
    # 设置环境变量为英文
    os.environ["ALPACA_LANG"] = "en"
    os.environ["ALPACA_OUTPUT_LANG"] = "en" 
    os.environ["ALPACA_THINK_LANG"] = "en"
    
    current_lang = get_current_lang()
    think_lang = get_think_lang()
    
    print(f"当前语言设置: {current_lang}")
    print(f"思考语言设置: {think_lang}")
    
    # 测试医学洞察提取
    evidence = ["The immune system activation involves T cell proliferation and cytokine release."]
    insights = _extract_medical_insights(evidence, lang="en")
    
    print(f"医学洞察提取 (英文): {insights}")
    
    # 检查是否包含中文（应该不包含）
    contains_chinese = False
    for insight in insights:
        if any('\u4e00' <= char <= '\u9fff' for char in insight):
            contains_chinese = True
            break
    
    if not contains_chinese and current_lang == "en" and think_lang == "en":
        print("✓ 语言一致性测试: PASS")
        return True
    else:
        print("✗ 语言一致性测试: FAIL")
        print(f"  包含中文: {contains_chinese}")
        return False

def test_content_depth():
    """测试内容深度改进"""
    print("\n=== 测试内容深度改进 ===")
    
    question = "How do immune cells in PBMC respond to viral infections?"
    evidence = ["T cells activate and proliferate in response to viral antigens"]
    
    # 设置英文环境
    os.environ["ALPACA_LANG"] = "en"
    
    think_block = build_think_block(
        question,
        evidence,
        lang="en",
        knowledge_concepts=["immune response", "viral infection", "T cell activation"]
    )
    
    print(f"思考块长度: {len(think_block)} 字符")
    print(f"思考块内容预览: {think_block[:200]}...")
    
    # 检查内容是否足够详细（应该包含多个分析层面）
    analysis_keywords = [
        "understanding", "analysis", "mechanism", "principles", 
        "biological", "medical", "processes"
    ]
    
    keyword_count = sum(1 for keyword in analysis_keywords if keyword.lower() in think_block.lower())
    
    if len(think_block) > 300 and keyword_count >= 3:
        print("✓ 内容深度测试: PASS")
        return True
    else:
        print("✗ 内容深度测试: FAIL")
        print(f"  内容长度: {len(think_block)} (期望 >300)")
        print(f"  分析关键词数量: {keyword_count} (期望 >=3)")
        return False

def test_output_format():
    """测试输出格式"""
    print("\n=== 测试输出格式 ===")
    
    question = "How do PBMC change during aging?"
    think = "Task understanding: Analyzing cellular aging mechanisms."
    answer = "PBMC undergo various changes during aging including reduced functionality."
    
    output = build_output_field(question, think, answer)
    
    print(f"输出格式: {output[:100]}...")
    
    # 检查格式是否正确
    has_question_line = output.startswith("question:")
    has_think_tags = "<think>" in output and "</think>" in output
    no_answer_prefix = not output.split("</think>")[1].strip().startswith("answer:")
    
    if has_question_line and has_think_tags and no_answer_prefix:
        print("✓ 输出格式测试: PASS")
        return True
    else:
        print("✗ 输出格式测试: FAIL")
        print(f"  包含question行: {has_question_line}")
        print(f"  包含think标签: {has_think_tags}")
        print(f"  无answer前缀: {no_answer_prefix}")
        return False

def main():
    """主测试函数"""
    print("Alpaca Generator 修复验证测试")
    print("="*50)
    
    tests = [
        test_instruction_sanitization,
        test_language_consistency, 
        test_content_depth,
        test_output_format
    ]
    
    passed = 0
    total = len(tests)
    
    for test in tests:
        if test():
            passed += 1
    
    print(f"\n=== 测试结果总结 ===")
    print(f"通过: {passed}/{total}")
    print(f"成功率: {passed/total*100:.1f}%")
    
    if passed == total:
        print("🎉 所有修复验证通过！")
        return 0
    else:
        print("❌ 部分测试失败，需要进一步调试")
        return 1

if __name__ == "__main__":
    sys.exit(main())