#!/usr/bin/env python3
"""
专门调试中文think块生成问题
"""

import os
import sys
from pathlib import Path

# 添加项目路径到sys.path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from tools.generate_alpaca import build_think_block

def debug_chinese_think():
    """调试中文思考块生成"""
    print("=== 调试中文思考块生成 ===")
    
    # 设置中文环境
    os.environ["ALPACA_LANG"] = "zh"
    os.environ["ALPACA_THINK_LANG"] = "zh"
    
    question = "How does aging affect PBMC functionality?"
    evidence = ["Aging leads to immunosenescence and altered cytokine profiles in PBMC"]
    
    print(f"问题: {question}")
    print(f"证据: {evidence}")
    print(f"语言: zh")
    
    think_block = build_think_block(
        question=question,
        evidence=evidence,
        lang="zh",
        knowledge_concepts=["aging", "immunosenescence", "PBMC"]
    )
    
    print(f"\n生成的中文思考块:")
    print("-" * 60)
    print(think_block)
    print("-" * 60)
    print(f"长度: {len(think_block)} 字符")
    
    # 测试无证据的情况
    print(f"\n=== 测试无证据情况 ===")
    think_block_no_evidence = build_think_block(
        question=question,
        evidence=[],  # 空证据
        lang="zh",
        knowledge_concepts=["aging", "immunosenescence", "PBMC"]
    )
    
    print(f"无证据的中文思考块:")
    print("-" * 60)
    print(think_block_no_evidence)
    print("-" * 60)
    print(f"长度: {len(think_block_no_evidence)} 字符")

if __name__ == "__main__":
    debug_chinese_think()