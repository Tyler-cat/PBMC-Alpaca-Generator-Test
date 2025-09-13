#!/usr/bin/env python3
"""
简化的中文问题验证测试 - 不依赖外部包
"""

import re
from typing import List

def calculate_word_count(text: str) -> int:
    """智能计算中英文词数"""
    # 检测是否包含中文字符
    chinese_chars = re.findall(r'[\u4e00-\u9fff]', text)
    english_words = re.findall(r'[a-zA-Z]+', text)
    
    if chinese_chars:
        # 如果包含中文，使用中文字符数作为词数（更适合中文）
        return len(chinese_chars) + len(english_words)
    else:
        # 纯英文使用空格分词
        return len(text.split())

def check_question_format(question: str) -> tuple:
    """检查问句格式 - 支持中英文"""
    question = question.strip()
    rejection_reasons = []
    
    # 长度检查
    word_count = calculate_word_count(question)
    if word_count < 3:
        rejection_reasons.append(f"问题太短 ({word_count} 词)")
    elif word_count > 200:
        rejection_reasons.append(f"问题太长 ({word_count} 词)")
    
    # 必须包含问号
    if not (question.endswith('?') or question.endswith('？')):
        rejection_reasons.append("缺少问号")
    
    # 支持中英文疑问词开头
    english_question_words = ['what', 'how', 'why', 'when', 'where', 'which', 'who', 'can', 'could', 'would', 'should', 'do', 'does', 'did', 'is', 'are', 'was', 'were']
    chinese_question_words = ['什么', '如何', '怎样', '为什么', '哪个', '哪些', '什么时候', '在哪里', '谁', '能否', '是否', '可以', '应该', '怎么']
    
    # 检测问句开头
    words = question.split()
    first_word = words[0].lower() if words else ""
    
    # 对于中文，检查第一个字符
    first_char = question[0] if question else ""
    
    is_valid_question = (
        first_word in english_question_words or 
        first_char in ['什', '如', '怎', '为', '哪', '谁', '能', '是', '可', '应'] or
        any(question.startswith(cw) for cw in chinese_question_words) or
        question.strip().endswith('?') or 
        question.strip().endswith('？')
    )
    
    if not is_valid_question:
        rejection_reasons.append("不是标准问句格式")
    
    return word_count, rejection_reasons, len(rejection_reasons) <= 4

def test_chinese_questions():
    """测试中文问题验证"""
    # 测试问题列表
    test_questions = [
        "什么是PBMC细胞的主要功能？",
        "如何进行单细胞RNA测序分析？", 
        "为什么T细胞在免疫反应中起重要作用？",
        "哪些基因在免疫细胞分化中起关键作用？",
        "PBMC中的哪种细胞类型最重要？",
        "What are the main functions of PBMC cells?",
        "How to perform single-cell RNA-seq analysis?",
        "Why do T cells play important roles?",
        "短问题？",  # 测试短问题
        "This is not a question",  # 测试非问句
    ]
    
    print("=== 中文问题验证修复测试 ===\n")
    
    passed_tests = 0
    failed_tests = 0
    
    for i, question in enumerate(test_questions, 1):
        print(f"问题 {i}: {question}")
        
        word_count, rejection_reasons, is_valid = check_question_format(question)
        
        print(f"  词数统计: {word_count}")
        print(f"  是否有效: {'✓' if is_valid else '✗'}")
        
        if rejection_reasons:
            print(f"  拒绝原因: {', '.join(rejection_reasons)}")
        
        # 评估测试结果
        expected_valid = i <= 8  # 前8个问题应该有效，后2个无效
        if is_valid == expected_valid:
            passed_tests += 1
            print("  测试结果: PASS")
        else:
            failed_tests += 1
            print("  测试结果: FAIL")
        
        print()
    
    print(f"=== 测试总结 ===")
    print(f"通过测试: {passed_tests}")
    print(f"失败测试: {failed_tests}")
    print(f"总体结果: {'SUCCESS' if failed_tests == 0 else 'FAILED'}")

if __name__ == "__main__":
    test_chinese_questions()