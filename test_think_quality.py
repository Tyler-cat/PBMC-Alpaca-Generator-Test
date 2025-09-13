#!/usr/bin/env python3
"""
验证 <think> 标签生成质量的测试脚本
检查思考内容的完整性、深度和格式正确性
"""

import os
import json
import sys
from pathlib import Path

# 添加项目路径到sys.path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from tools.generate_alpaca import (
    build_think_block,
    build_output_field,
    _extract_medical_insights,
    get_current_lang,
    get_think_lang
)

def test_think_block_generation():
    """测试think块的生成质量"""
    print("=== 测试 <think> 块生成 ===")
    
    # 设置英文环境
    os.environ["ALPACA_LANG"] = "en"
    os.environ["ALPACA_OUTPUT_LANG"] = "en" 
    os.environ["ALPACA_THINK_LANG"] = "en"
    
    # 测试用例
    test_question = "How do immune cells in PBMC respond to viral infections?"
    test_evidence = [
        "T cells activate and proliferate in response to viral antigens",
        "Cytokine production increases significantly during viral infection",
        "NK cells show enhanced cytotoxic activity against infected cells"
    ]
    test_knowledge_concepts = ["immune response", "viral infection", "T cell activation", "cytokine signaling"]
    test_reasoning_guidance = "Consider the sequential activation of different immune cell types and their coordinated response"
    
    think_block = build_think_block(
        question=test_question,
        evidence=test_evidence,
        lang="en",
        reasoning_guidance=test_reasoning_guidance,
        knowledge_concepts=test_knowledge_concepts,
        reasoning_approach="mechanism_based"
    )
    
    print(f"生成的思考块长度: {len(think_block)} 字符")
    print(f"生成的思考块内容:")
    print("-" * 80)
    print(think_block)
    print("-" * 80)
    
    # 质量评估
    quality_checks = {
        "长度充足 (>500字符)": len(think_block) > 500,
        "包含任务理解": "task understanding" in think_block.lower(),
        "包含机制分析": "mechanistic analysis" in think_block.lower() or "mechanism" in think_block.lower(),
        "包含理论框架": "theoretical framework" in think_block.lower() or "theory" in think_block.lower(),
        "包含临床推理": "clinical reasoning" in think_block.lower(),
        "包含医学概念": any(concept in think_block.lower() for concept in test_knowledge_concepts),
        "结构化内容": think_block.count('\n') >= 5,  # 至少5行结构化内容
    }
    
    passed_checks = sum(quality_checks.values())
    total_checks = len(quality_checks)
    
    print(f"\n质量检查结果:")
    for check, passed in quality_checks.items():
        status = "✓" if passed else "✗"
        print(f"  {status} {check}")
    
    print(f"\n总体质量: {passed_checks}/{total_checks} ({passed_checks/total_checks*100:.1f}%)")
    
    return passed_checks == total_checks

def test_complete_output_format():
    """测试完整的输出格式，包含<think>标签"""
    print("\n=== 测试完整输出格式 ===")
    
    question = "What role do regulatory T cells play in autoimmune disease progression?"
    evidence = ["Regulatory T cells suppress autoimmune responses through IL-10 and TGF-β production"]
    
    think_block = build_think_block(
        question=question,
        evidence=evidence,
        lang="en",
        knowledge_concepts=["regulatory T cells", "autoimmunity", "immune suppression"]
    )
    
    answer = "From a comprehensive medical perspective, regulatory T cells serve as critical immune modulators that prevent autoimmune disease progression through multiple mechanisms including cytokine-mediated suppression and direct cell-cell contact inhibition."
    
    complete_output = build_output_field(question, think_block, answer)
    
    print(f"完整输出长度: {len(complete_output)} 字符")
    print(f"完整输出内容:")
    print("-" * 80)
    print(complete_output)
    print("-" * 80)
    
    # 格式检查
    format_checks = {
        "以question开头": complete_output.startswith("question:"),
        "包含<think>开标签": "<think>" in complete_output,
        "包含</think>闭标签": "</think>" in complete_output,
        "think标签配对": complete_output.count("<think>") == complete_output.count("</think>"),
        "think内容非空": len(complete_output.split("<think>")[1].split("</think>")[0].strip()) > 100,
        "有最终答案": "</think>" in complete_output and len(complete_output.split("</think>")[1].strip()) > 50
    }
    
    passed_checks = sum(format_checks.values())
    total_checks = len(format_checks)
    
    print(f"\n格式检查结果:")
    for check, passed in format_checks.items():
        status = "✓" if passed else "✗"
        print(f"  {status} {check}")
    
    print(f"\n格式质量: {passed_checks}/{total_checks} ({passed_checks/total_checks*100:.1f}%)")
    
    return passed_checks == total_checks

def test_multilingual_think_generation():
    """测试多语言思考块生成"""
    print("\n=== 测试多语言思考生成 ===")
    
    languages = ["en", "zh", "bi"]
    question = "How does aging affect PBMC functionality?"
    evidence = ["Aging leads to immunosenescence and altered cytokine profiles in PBMC"]
    
    all_passed = True
    
    for lang in languages:
        print(f"\n--- 测试 {lang.upper()} 语言 ---")
        
        # 设置对应语言环境
        os.environ["ALPACA_LANG"] = lang
        os.environ["ALPACA_THINK_LANG"] = lang
        
        think_block = build_think_block(
            question=question,
            evidence=evidence,
            lang=lang,
            knowledge_concepts=["aging", "immunosenescence", "PBMC"]
        )
        
        print(f"生成长度: {len(think_block)} 字符")
        print(f"内容预览: {think_block[:200]}...")
        
        # 语言特定检查
        if lang == "en":
            has_expected = "task understanding" in think_block.lower()
        elif lang == "zh":
            has_expected = "任务理解" in think_block
        else:  # bi
            has_expected = ("task understanding" in think_block.lower()) and ("任务理解" in think_block)
        
        min_length_ok = len(think_block) > 300
        
        lang_passed = has_expected and min_length_ok
        all_passed = all_passed and lang_passed
        
        status = "✓" if lang_passed else "✗"
        print(f"{status} {lang.upper()}语言生成质量: {'通过' if lang_passed else '失败'}")
    
    return all_passed

def demonstrate_before_after():
    """展示优化前后的对比"""
    print("\n=== 优化前后对比 ===")
    
    # 模拟优化前的简单think块
    old_think = "Task understanding: Analyze the question from medical theory perspective, focusing on biological mechanisms rather than text retrieval.\nMechanism analysis: Applying immunology and molecular biology principles to understand the underlying processes.\nTheoretical reasoning: Based on established medical knowledge..."
    
    # 优化后的详细think块
    new_think = build_think_block(
        question="How do immune cells respond to cancer?",
        evidence=["T cells infiltrate tumor microenvironment", "NK cells eliminate cancer cells", "Cytokines regulate immune response"],
        lang="en",
        knowledge_concepts=["tumor immunity", "T cell activation", "immune surveillance"],
        reasoning_guidance="Consider the complex interplay between immune cells and cancer cells"
    )
    
    print("优化前 (<think> 内容):")
    print(f"长度: {len(old_think)} 字符")
    print(old_think)
    
    print(f"\n优化后 (<think> 内容):")
    print(f"长度: {len(new_think)} 字符")
    print(new_think)
    
    improvement = (len(new_think) - len(old_think)) / len(old_think) * 100
    print(f"\n内容增长: {improvement:.1f}%")

def main():
    """主测试函数"""
    print("Think 标签生成质量验证测试")
    print("=" * 60)
    
    tests = [
        test_think_block_generation,
        test_complete_output_format,
        test_multilingual_think_generation
    ]
    
    passed = 0
    total = len(tests)
    
    for test in tests:
        if test():
            passed += 1
    
    # 展示优化效果
    demonstrate_before_after()
    
    print(f"\n=== 最终测试结果 ===")
    print(f"通过测试: {passed}/{total}")
    print(f"成功率: {passed/total*100:.1f}%")
    
    if passed == total:
        print("🎉 所有 <think> 标签质量验证通过！")
        print("现在生成的Alpaca数据将包含完整、详细的推理过程。")
        return 0
    else:
        print("❌ 部分测试失败，需要进一步优化")
        return 1

if __name__ == "__main__":
    sys.exit(main())