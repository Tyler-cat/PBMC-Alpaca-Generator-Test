#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
测试修改后的prompt template和evidence处理逻辑
验证是否成功减少原文引用，增强智能推理
"""

import sys
import os
sys.path.append('./src')

from prompt_template import PromptManager

def test_prompt_changes():
    """测试提示词模板的变化"""
    
    print("=== 测试修改后的提示词模板 ===")
    
    # 创建PromptManager实例
    prompt_manager = PromptManager(questions_per_paper=5, language='zh')
    
    # 测试内容
    test_content = """
    PBMC cells showed significant upregulation of inflammatory cytokines including IL-6, TNF-α, and IL-1β. 
    T cell activation was observed with increased CD25 and CD69 expression.
    The PI3K-mTOR pathway was significantly activated in monocytes.
    NK cell proportions decreased by 30% compared to healthy controls.
    """
    
    # 生成提示词
    prompt = prompt_manager.format_generation_prompt(test_content)
    
    print("新的提示词模板（中文版本）:")
    print("=" * 80)
    print(prompt)
    print("=" * 80)
    
    print("\n=== 关键变化分析 ===")
    print("1. 移除了 'evidence_keywords' 和 'source_context' 字段")
    print("2. 添加了 'knowledge_concepts' 和 'reasoning_approach' 字段") 
    print("3. 强调概念理解和理论推理，而非文本检索")
    print("4. 要求基于医学理论进行分析，避免机械引用")
    
    # 测试英文版本
    prompt_manager_en = PromptManager(questions_per_paper=5, language='en')
    prompt_en = prompt_manager_en.format_generation_prompt(test_content)
    
    print("\n新的提示词模板（英文版本）:")
    print("=" * 80)
    print(prompt_en)
    print("=" * 80)

if __name__ == "__main__":
    test_prompt_changes()