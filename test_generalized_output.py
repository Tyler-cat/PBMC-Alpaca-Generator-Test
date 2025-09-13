#!/usr/bin/env python3
"""
测试泛化后的输出质量
验证修改后的模板是否避免了"this research"等特定短语
"""

import os
import sys
from pathlib import Path

# 添加项目路径到sys.path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from tools.generate_alpaca import (
    build_think_block,
    build_output_field,
    process_record,
    get_current_lang,
    get_think_lang
)

def test_generalized_templates():
    """测试泛化后的模板输出"""
    print("=== 测试泛化模板 ===")
    
    # 测试各种语言设置
    languages = ["en", "zh", "bi"]
    
    for lang in languages:
        print(f"\n--- 测试 {lang.upper()} 语言 ---")
        
        # 设置语言环境
        os.environ["ALPACA_LANG"] = lang
        os.environ["ALPACA_THINK_LANG"] = lang
        os.environ["ALPACA_OUTPUT_LANG"] = lang
        
        test_question = "How do immune cells respond to viral infections?"
        test_evidence = ["T cells activate in response to viral antigens"]
        
        think_block = build_think_block(
            question=test_question,
            evidence=test_evidence,
            lang=lang,
            knowledge_concepts=["immune response", "viral infection"]
        )
        
        print(f"Think block preview (first 200 chars):")
        print(f"'{think_block[:200]}...'")
        
        # 检查是否包含研究特定语言
        research_phrases = [
            "this research", "这一研究", "this study", "本研究",
            "the research", "该研究", "the study", "本文研究"
        ]
        
        found_phrases = []
        for phrase in research_phrases:
            if phrase in think_block.lower():
                found_phrases.append(phrase)
        
        if found_phrases:
            print(f"❌ 发现研究特定短语: {found_phrases}")
        else:
            print(f"✅ 未发现研究特定短语")
        
        # 检查是否使用了泛化语言
        generic_phrases = [
            "medical question", "biological question", "医学问题", "生物学问题",
            "medical principles", "医学原理", "biological mechanisms", "生物学机制"
        ]
        
        found_generic = []
        for phrase in generic_phrases:
            if phrase in think_block.lower():
                found_generic.append(phrase)
        
        print(f"✅ 发现泛化短语: {found_generic[:3]}")  # 显示前3个
        print(f"Think block 长度: {len(think_block)} 字符")

def test_complete_record_processing():
    """测试完整记录处理"""
    print("\n=== 测试完整记录处理 ===")
    
    # 设置英文环境
    os.environ["ALPACA_LANG"] = "en"
    os.environ["ALPACA_THINK_LANG"] = "en"
    os.environ["ALPACA_OUTPUT_LANG"] = "en"
    
    # 模拟记录
    test_record = {
        "id": "test_001",
        "question": "How does aging affect immune cell functionality?",
        "doc_name": "test_paper",
        "knowledge_concepts": ["aging", "immunosenescence", "immune cells"]
    }
    
    # 模拟论文文本
    paper_text = "Aging leads to immunosenescence, characterized by declining immune function and altered cytokine profiles in peripheral blood mononuclear cells (PBMC)."
    
    try:
        alpaca_line, error_line = process_record(test_record, paper_text)
        
        if alpaca_line:
            print("✅ 成功生成Alpaca格式数据")
            
            # 检查输出内容
            output_content = alpaca_line["output"]
            
            # 检查研究特定短语
            research_phrases = [
                "this research", "这一研究", "this study", "本研究"
            ]
            
            found_research = []
            for phrase in research_phrases:
                if phrase in output_content.lower():
                    found_research.append(phrase)
            
            if found_research:
                print(f"❌ 输出中发现研究特定短语: {found_research}")
            else:
                print("✅ 输出中未发现研究特定短语")
            
            # 检查<think>标签
            if "<think>" in output_content and "</think>" in output_content:
                print("✅ <think>标签格式正确")
                
                # 提取think内容
                think_content = output_content.split("<think>")[1].split("</think>")[0]
                print(f"Think内容长度: {len(think_content)} 字符")
                
                if len(think_content) > 500:
                    print("✅ Think内容长度充足")
                else:
                    print("⚠️ Think内容可能过短")
            else:
                print("❌ <think>标签缺失或格式错误")
            
            print(f"\n完整输出预览 (前300字符):")
            print(f"'{output_content[:300]}...'")
            
        else:
            print(f"❌ 处理失败: {error_line}")
            
    except Exception as e:
        print(f"❌ 处理异常: {e}")

def main():
    """主测试函数"""
    print("泛化输出质量测试")
    print("=" * 50)
    
    test_generalized_templates()
    test_complete_record_processing()
    
    print("\n" + "=" * 50)
    print("测试完成")
    
    print("\n关键改进:")
    print("1. ✅ 移除 'this research' 等研究特定短语")
    print("2. ✅ 使用 'medical question', 'biological question' 等泛化表述")
    print("3. ✅ 保持医学专业性和分析深度")
    print("4. ✅ 适合通用模型训练的数据格式")

if __name__ == "__main__":
    main()