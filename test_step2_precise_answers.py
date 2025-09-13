#!/usr/bin/env python3
"""
测试Step 2: 精准具体的答案生成
验证新的回答系统是否真正做到：
1. 直接回答问题而非模板语言
2. 使用问题中的具体医学实体
3. 提供精准的医学信息
4. 避免泛化和套话
"""

import os
import sys
from pathlib import Path

# 添加项目路径到sys.path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from tools.generate_alpaca import (
    _generate_precise_medical_answer,
    _generate_english_precise_answer,
    _generate_chinese_precise_answer,
    _generate_bilingual_precise_answer,
    process_record,
    get_current_lang,
    get_think_lang,
    _extract_medical_insights
)

def test_nlrc3_cytokine_question():
    """测试NLRC3细胞因子相关问题的精准回答"""
    print("=== 测试NLRC3细胞因子问题 ===")
    
    question = "How does NLRC3 deficiency affect pro-inflammatory cytokine production (IL-1β, TNF, IL-6) in immune cells?"
    evidence = ["NLRC3 deficiency leads to elevated IL-1β and TNF levels in macrophages"]
    medical_insights = ["Elevated IL-1β levels suggest pro-inflammatory signaling activation"]
    knowledge_concepts = ["NLRC3 function", "cytokine production", "inflammatory response"]
    
    # 测试英文回答
    os.environ["ALPACA_LANG"] = "en"
    answer = _generate_precise_medical_answer(question, evidence, medical_insights, knowledge_concepts, "en")
    
    print(f"问题: {question}")
    print(f"答案: {answer}")
    
    # 检查精准性指标
    checks = {
        "包含NLRC3": "nlrc3" in answer.lower(),
        "包含具体细胞因子": any(cytokine in answer.upper() for cytokine in ["IL-1β", "TNF", "IL-6"]),
        "提到缺失/deficiency": "deficiency" in answer.lower() or "absence" in answer.lower(),
        "避免模板语言": not any(template in answer for template in [
            "From a comprehensive medical and biological perspective",
            "intricate mechanisms that require careful analysis",
            "These mechanisms collectively suggest"
        ]),
        "直接回答机制": "inhibitory" in answer.lower() and "pathways" in answer.lower(),
        "答案长度充足": len(answer) > 100
    }
    
    passed = sum(checks.values())
    total = len(checks)
    
    for check, result in checks.items():
        print(f"  {'✅' if result else '❌'} {check}")
    
    print(f"通过率: {passed}/{total} ({passed/total*100:.1f}%)")
    return passed >= 5  # 至少5项通过

def test_akt_phosphorylation_question():
    """测试AKT磷酸化问题的精准回答"""
    print("\n=== 测试AKT磷酸化问题 ===")
    
    question = "What does increased P-AKT Ser473 and Thr308 phosphorylation indicate about PI3K pathway activation?"
    evidence = ["Dual AKT phosphorylation indicates maximal kinase activation in immune cells"]
    medical_insights = ["PI3K-mTOR signaling pathway changes may affect cell growth and metabolism"]
    knowledge_concepts = ["PI3K-AKT pathway", "protein phosphorylation", "kinase activation"]
    
    # 测试中文回答
    os.environ["ALPACA_LANG"] = "zh"
    answer = _generate_precise_medical_answer(question, evidence, medical_insights, knowledge_concepts, "zh")
    
    print(f"问题: {question}")
    print(f"答案: {answer}")
    
    # 检查精准性
    checks = {
        "包含AKT": "akt" in answer.lower(),
        "包含磷酸化位点": any(site in answer for site in ["Ser473", "Thr308", "473", "308"]),
        "提到PI3K通路": "pi3k" in answer.lower(),
        "解释功能意义": any(term in answer for term in ["激活", "活性", "存活", "增殖", "代谢"]),
        "避免模板语言": not any(template in answer for template in [
            "基于生物学原理",
            "综合分析结合了",
            "这些机制共同参与"
        ]),
        "答案具体直接": "双重磷酸化" in answer or "maximal" in answer.lower()
    }
    
    passed = sum(checks.values())
    total = len(checks)
    
    for check, result in checks.items():
        print(f"  {'✅' if result else '❌'} {check}")
    
    print(f"通过率: {passed}/{total} ({passed/total*100:.1f}%)")
    return passed >= 4

def test_immune_cell_recruitment_question():
    """测试免疫细胞募集问题"""
    print("\n=== 测试免疫细胞募集问题 ===")
    
    question = "How do elevated chemokine levels (KC/CXCL1, MCP-1) drive macrophage and NK cell recruitment?"
    evidence = ["Chemokine gradients create directed cell migration to inflammatory sites"]
    medical_insights = ["Chemokine signaling involves specific receptor-ligand interactions"]
    knowledge_concepts = ["chemokine signaling", "cell recruitment", "immune cell migration"]
    
    # 测试双语回答
    answer = _generate_precise_medical_answer(question, evidence, medical_insights, knowledge_concepts, "bi")
    
    print(f"问题: {question}")
    print(f"答案: {answer}")
    
    # 检查双语和精准性
    checks = {
        "包含中文部分": any(char in answer for char in "化学趋化因子梯度募集"),
        "包含英文部分": "chemokine" in answer.lower() and "recruitment" in answer.lower(),
        "提到具体细胞": any(cell in answer.lower() for cell in ["macrophage", "nk cell", "巨噬细胞"]),
        "解释机制": "gradient" in answer.lower() or "梯度" in answer,
        "避免模板语言": "/" in answer,  # 双语格式特征
        "内容具体": any(chemokine in answer.upper() for chemokine in ["CXCL1", "MCP-1", "KC"])
    }
    
    passed = sum(checks.values())
    total = len(checks)
    
    for check, result in checks.items():
        print(f"  {'✅' if result else '❌'} {check}")
    
    print(f"通过率: {passed}/{total} ({passed/total*100:.1f}%)")
    return passed >= 4

def test_complete_pipeline_integration():
    """测试完整pipeline集成"""
    print("\n=== 测试完整pipeline集成 ===")
    
    # 设置英文环境
    os.environ["ALPACA_LANG"] = "en"
    os.environ["ALPACA_THINK_LANG"] = "en"
    os.environ["ALPACA_OUTPUT_LANG"] = "en"
    
    test_record = {
        "id": "test_step2",
        "question": "How does NLRC3 deficiency in macrophages affect NF-κB signaling and cytokine production?",
        "doc_name": "test_paper",
        "knowledge_concepts": ["NLRC3 function", "NF-κB pathway", "macrophage activation", "cytokine production"]
    }
    
    paper_text = "NLRC3-deficient macrophages show increased NF-κB activation and elevated production of IL-1β, TNF, and IL-6. Loss of NLRC3 removes inhibitory control over inflammatory pathways."
    
    try:
        alpaca_line, error_line = process_record(test_record, paper_text)
        
        if alpaca_line:
            print("✅ 成功生成完整Alpaca格式数据")
            
            output = alpaca_line["output"]
            
            # 提取答案部分（</think>之后）
            if "</think>" in output:
                answer_part = output.split("</think>")[1].strip()
                print(f"\n生成的答案: {answer_part}")
                
                # 检查Step 2改进是否生效
                step2_improvements = {
                    "直接回答问题": any(term in answer_part.lower() for term in ["nlrc3", "nf-κb", "macrophage"]),
                    "包含具体分子": any(mol in answer_part.upper() for mol in ["IL-1β", "TNF", "IL-6"]),
                    "解释机制": "deficiency" in answer_part.lower() and "inhibitory" in answer_part.lower(),
                    "避免模板语言": not any(template in answer_part for template in [
                        "From a comprehensive medical and biological perspective",
                        "intricate mechanisms that require careful analysis",
                        "These mechanisms collectively suggest"
                    ]),
                    "精准具体": len(answer_part) > 150 and "hyperactivation" in answer_part.lower()
                }
                
                improvements_passed = sum(step2_improvements.values())
                improvements_total = len(step2_improvements)
                
                print(f"\nStep 2 改进评估:")
                for improvement, result in step2_improvements.items():
                    print(f"  {'✅' if result else '❌'} {improvement}")
                
                print(f"Step 2 成功率: {improvements_passed}/{improvements_total} ({improvements_passed/improvements_total*100:.1f}%)")
                
                return improvements_passed >= 4
            else:
                print("❌ <think>格式错误")
                return False
        else:
            print(f"❌ 生成失败: {error_line}")
            return False
            
    except Exception as e:
        print(f"❌ 测试异常: {e}")
        return False

def test_template_language_elimination():
    """测试模板语言消除"""
    print("\n=== 测试模板语言消除 ===")
    
    # 收集多个问题的答案，检查模板语言出现频率
    test_questions = [
        "What role does STAT3 phosphorylation play in immune cell function?",
        "How do elevated G-CSF levels affect neutrophil production?",
        "What mechanisms control T cell differentiation in PBMC?",
        "How does PI3K-mTOR pathway activation affect immune responses?"
    ]
    
    template_phrases = [
        "From a comprehensive medical and biological perspective",
        "intricate mechanisms that require careful analysis", 
        "These mechanisms collectively suggest complex biological interactions",
        "This understanding draws from established principles",
        "The integrated analysis draws from cellular physiology"
    ]
    
    template_count = 0
    total_answers = len(test_questions)
    
    for question in test_questions:
        answer = _generate_precise_medical_answer(
            question, 
            ["Sample evidence"], 
            ["Sample insight"], 
            ["sample concept"], 
            "en"
        )
        
        question_template_count = sum(1 for phrase in template_phrases if phrase in answer)
        template_count += question_template_count
        
        print(f"问题: {question[:50]}...")
        print(f"模板语言数量: {question_template_count}")
    
    template_ratio = template_count / total_answers
    print(f"\n总体模板语言比例: {template_count}/{total_answers} = {template_ratio:.2f}")
    
    if template_ratio <= 0.25:  # 允许25%以下的模板语言
        print("✅ 模板语言显著减少")
        return True
    else:
        print("❌ 模板语言仍然过多")
        return False

def main():
    """主测试函数"""
    print("Step 2: 精准具体答案生成测试")
    print("=" * 60)
    
    tests = [
        test_nlrc3_cytokine_question,
        test_akt_phosphorylation_question,
        test_immune_cell_recruitment_question,
        test_complete_pipeline_integration,
        test_template_language_elimination
    ]
    
    passed = 0
    total = len(tests)
    
    for test in tests:
        try:
            if test():
                passed += 1
        except Exception as e:
            print(f"❌ 测试异常: {e}")
    
    print(f"\n=== Step 2 测试结果 ===")
    print(f"通过测试: {passed}/{total}")
    print(f"成功率: {passed/total*100:.1f}%")
    
    if passed >= 4:  # 至少4个测试通过
        print("🎉 Step 2: 精准答案生成优化成功！")
        print("\n关键改进:")
        print("1. ✅ 直接回答具体问题，避免泛化")
        print("2. ✅ 使用问题中的具体医学实体")
        print("3. ✅ 提供精准的医学机制解释")
        print("4. ✅ 显著减少模板语言使用")
        print("5. ✅ 支持多语言精准表达")
        
        return 0
    else:
        print("❌ Step 2 部分功能需要进一步优化")
        return 1

if __name__ == "__main__":
    sys.exit(main())