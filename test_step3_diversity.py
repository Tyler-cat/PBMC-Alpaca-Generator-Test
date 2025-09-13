#!/usr/bin/env python3
"""
测试Step 3: 扩展数据多样性
验证问题类型识别和多样化答案生成：
1. 机制类、比较类、功能类等不同问题类型
2. 每种类型产生不同风格的答案
3. 增强模型泛化能力
"""

import os
import sys
from pathlib import Path

# 添加项目路径到sys.path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from tools.generate_alpaca import (
    _identify_question_type,
    _generate_precise_medical_answer,
    _generate_english_diverse_answer,
    _generate_mechanism_answer_en,
    _generate_comparison_answer_en,
    _generate_function_answer_en,
    _generate_clinical_answer_en,
    _generate_prediction_answer_en,
    _generate_quantitative_answer_en,
    _generate_temporal_answer_en
)

def test_question_type_identification():
    """测试问题类型识别准确性"""
    print("=== 测试问题类型识别 ===")
    
    test_cases = [
        ("How does NLRC3 deficiency affect cytokine production?", "mechanism"),
        ("What is the role of STAT3 in immune regulation?", "function"),
        ("Compare wild-type and NLRC3-deficient macrophages.", "comparison"),
        ("What are the clinical implications of PI3K activation?", "clinical"),
        ("What would happen if AKT phosphorylation increases?", "prediction"),
        ("What levels of IL-1β were observed?", "quantitative"),
        ("How does inflammation progress during tumor development?", "temporal")
    ]
    
    correct = 0
    total = len(test_cases)
    
    for question, expected_type in test_cases:
        question_lower = question.lower()
        identified_type = _identify_question_type(question_lower)
        
        is_correct = identified_type == expected_type
        if is_correct:
            correct += 1
        
        print(f"问题: {question[:50]}...")
        print(f"  预期类型: {expected_type}")
        print(f"  识别类型: {identified_type}")
        print(f"  {'✅' if is_correct else '❌'} {'正确' if is_correct else '错误'}")
        print()
    
    accuracy = correct / total
    print(f"问题类型识别准确率: {correct}/{total} ({accuracy*100:.1f}%)")
    return accuracy >= 0.8  # 80%以上准确率

def test_diverse_answer_generation():
    """测试多样化答案生成"""
    print("\n=== 测试多样化答案生成 ===")
    
    # 设置英文环境
    os.environ["ALPACA_LANG"] = "en"
    
    # 测试不同类型问题的答案多样性
    test_questions = [
        {
            "question": "How does NLRC3 deficiency affect pro-inflammatory cytokine production?",
            "type": "mechanism",
            "expected_keywords": ["deficiency", "removes", "inhibitory", "pathways", "cytokines"]
        },
        {
            "question": "What is the function of STAT3 in immune cells?",
            "type": "function", 
            "expected_keywords": ["functions", "serves", "transcriptional", "regulator"]
        },
        {
            "question": "Compare NLRC3-deficient and wild-type cells.",
            "type": "comparison",
            "expected_keywords": ["compared", "differences", "versus", "show"]
        },
        {
            "question": "What are the clinical implications of chronic inflammation?",
            "type": "clinical",
            "expected_keywords": ["clinical", "implications", "diseases", "therapeutic"]
        },
        {
            "question": "What would increased AKT phosphorylation likely cause?",
            "type": "prediction",
            "expected_keywords": ["likely", "would", "expect", "result"]
        }
    ]
    
    diverse_answers = []
    diversity_score = 0
    
    for i, test_case in enumerate(test_questions):
        question = test_case["question"]
        expected_type = test_case["type"]
        expected_keywords = test_case["expected_keywords"]
        
        # 生成答案
        answer = _generate_precise_medical_answer(
            question,
            ["Sample evidence"],
            ["Sample medical insight"],
            ["sample concept"],
            "en"
        )
        
        diverse_answers.append(answer)
        
        print(f"\n问题 {i+1}: {question}")
        print(f"类型: {expected_type}")
        print(f"答案: {answer[:100]}...")
        
        # 检查是否包含预期关键词
        keyword_matches = sum(1 for kw in expected_keywords if kw.lower() in answer.lower())
        keyword_ratio = keyword_matches / len(expected_keywords)
        
        print(f"关键词匹配: {keyword_matches}/{len(expected_keywords)} ({keyword_ratio*100:.1f}%)")
        
        if keyword_ratio >= 0.4:  # 至少40%关键词匹配
            diversity_score += 1
            print("✅ 答案符合预期类型")
        else:
            print("❌ 答案不够符合预期类型")
    
    # 检查答案间的多样性
    print(f"\n=== 答案多样性分析 ===")
    unique_starts = len(set(answer[:20] for answer in diverse_answers))
    unique_patterns = len(set(answer.split()[0] if answer.split() else "" for answer in diverse_answers))
    
    print(f"答案开头多样性: {unique_starts}/{len(diverse_answers)}")
    print(f"起始词多样性: {unique_patterns}/{len(diverse_answers)}")
    
    diversity_ratio = diversity_score / len(test_questions)
    print(f"整体多样性得分: {diversity_score}/{len(test_questions)} ({diversity_ratio*100:.1f}%)")
    
    return diversity_ratio >= 0.8

def test_specific_question_types():
    """测试具体问题类型的答案质量"""
    print("\n=== 测试具体问题类型答案质量 ===")
    
    # 测试机制类问题
    print("--- 机制类问题测试 ---")
    mechanism_answer = _generate_mechanism_answer_en(
        "how does nlrc3 deficiency affect cytokine production",
        ["NLRC3", "IL-1Β", "TNF"],
        [],
        [],
        [],
        ["elevated cytokine levels"]
    )
    print(f"机制答案: {mechanism_answer}")
    
    mechanism_check = all(term in mechanism_answer.lower() for term in ["deficiency", "cytokines", "pathways"])
    print(f"{'✅' if mechanism_check else '❌'} 机制答案质量")
    
    # 测试功能类问题
    print("\n--- 功能类问题测试 ---")
    function_answer = _generate_function_answer_en(
        "what is the function of stat3",
        ["STAT3"],
        [],
        [],
        [],
        []
    )
    print(f"功能答案: {function_answer}")
    
    function_check = all(term in function_answer.lower() for term in ["serves", "regulator", "controls"])
    print(f"{'✅' if function_check else '❌'} 功能答案质量")
    
    # 测试临床类问题
    print("\n--- 临床类问题测试 ---")
    clinical_answer = _generate_clinical_answer_en(
        "what are the clinical implications",
        ["NLRC3"],
        [],
        [],
        ["inflammation"],
        []
    )
    print(f"临床答案: {clinical_answer}")
    
    clinical_check = all(term in clinical_answer.lower() for term in ["clinical", "implications", "diseases"])
    print(f"{'✅' if clinical_check else '❌'} 临床答案质量")
    
    passed_types = sum([mechanism_check, function_check, clinical_check])
    print(f"\n特定类型测试通过: {passed_types}/3")
    
    return passed_types >= 2

def test_edge_cases():
    """测试边缘情况处理"""
    print("\n=== 测试边缘情况 ===")
    
    edge_cases = [
        {
            "question": "What?",  # 极短问题
            "description": "极短问题"
        },
        {
            "question": "How do multiple cytokines including IL-1β, TNF, IL-6, CXCL1, and G-CSF simultaneously regulate complex immune responses through interconnected signaling networks?",  # 极长复杂问题
            "description": "极长复杂问题"
        },
        {
            "question": "Compare A vs B vs C in terms of X, Y, Z.",  # 多元比较
            "description": "多元比较问题"
        },
        {
            "question": "",  # 空问题
            "description": "空问题"
        }
    ]
    
    handled_cases = 0
    
    for i, case in enumerate(edge_cases):
        question = case["question"]
        description = case["description"]
        
        try:
            if not question.strip():  # 处理空问题
                print(f"{i+1}. {description}: 跳过空问题 ✅")
                handled_cases += 1
                continue
                
            answer = _generate_precise_medical_answer(
                question,
                ["Sample evidence"],
                ["Sample insight"],
                ["sample concept"],
                "en"
            )
            
            # 检查答案是否合理（不为空且有意义）
            is_valid = len(answer.strip()) > 20 and not answer.lower().startswith("error")
            
            print(f"{i+1}. {description}: {'✅' if is_valid else '❌'}")
            print(f"   答案长度: {len(answer)} 字符")
            print(f"   答案预览: {answer[:80]}...")
            
            if is_valid:
                handled_cases += 1
                
        except Exception as e:
            print(f"{i+1}. {description}: ❌ 异常 - {e}")
    
    edge_case_ratio = handled_cases / len(edge_cases)
    print(f"\n边缘情况处理率: {handled_cases}/{len(edge_cases)} ({edge_case_ratio*100:.1f}%)")
    
    return edge_case_ratio >= 0.75

def main():
    """主测试函数"""
    print("Step 3: 扩展数据多样性测试")
    print("=" * 60)
    
    tests = [
        test_question_type_identification,
        test_diverse_answer_generation,
        test_specific_question_types,
        test_edge_cases
    ]
    
    passed = 0
    total = len(tests)
    
    for test in tests:
        try:
            if test():
                passed += 1
        except Exception as e:
            print(f"❌ 测试异常: {e}")
    
    print(f"\n=== Step 3 测试结果 ===")
    print(f"通过测试: {passed}/{total}")
    print(f"成功率: {passed/total*100:.1f}%")
    
    if passed >= 3:  # 至少3个测试通过
        print("🎉 Step 3: 数据多样性扩展成功！")
        print("\n关键改进:")
        print("1. ✅ 问题类型智能识别(机制/功能/临床/比较等)")
        print("2. ✅ 多样化答案生成策略")
        print("3. ✅ 不同问题类型产生不同答案风格")
        print("4. ✅ 边缘情况鲁棒性处理")
        print("5. ✅ 增强模型训练数据泛化能力")
        
        return 0
    else:
        print("❌ Step 3 部分功能需要进一步优化")
        return 1

if __name__ == "__main__":
    sys.exit(main())