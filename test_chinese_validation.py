#!/usr/bin/env python3
"""
测试中文问题验证修复效果
"""

import sys
sys.path.append('src')

from src.question_validator import QuestionQualityAssessor

def test_chinese_questions():
    """测试中文问题验证"""
    assessor = QuestionQualityAssessor()
    
    # 测试问题列表
    test_questions = [
        "什么是PBMC细胞的主要功能？",
        "如何进行单细胞RNA测序分析？", 
        "为什么T细胞在免疫反应中起重要作用？",
        "哪些基因在免疫细胞分化中起关键作用？",
        "PBMC中的哪种细胞类型最重要？",
        "What are the main functions of PBMC cells?",
        "How to perform single-cell RNA-seq analysis?",
        "Why do T cells play important roles?"
    ]
    
    print("=== 中文问题验证测试 ===\n")
    
    for i, question in enumerate(test_questions, 1):
        print(f"问题 {i}: {question}")
        
        # 进行质量评估
        meta = assessor.assess_question_quality(question, "test_paper")
        
        print(f"  词数统计: {meta.word_count}")
        print(f"  质量评分: {meta.quality_score:.3f}")
        print(f"  相关性评分: {meta.relevance_score:.3f}")
        print(f"  是否有效: {'✓' if meta.is_valid else '✗'}")
        
        if meta.rejection_reasons:
            print(f"  拒绝原因: {', '.join(meta.rejection_reasons)}")
        
        print()

if __name__ == "__main__":
    test_chinese_questions()