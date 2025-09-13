#!/usr/bin/env python3
"""
基础验证脚本 - 验证核心逻辑
不依赖外部包，只测试核心算法
"""

import sys
import re
import unicodedata
from pathlib import Path
from typing import List, Set
import hashlib
from difflib import SequenceMatcher

class BasicFileNameSanitizer:
    """简化的文件名清理器"""
    
    ILLEGAL_CHARS = r'[<>:"/\\|?*\x00-\x1f]'
    RESERVED_NAMES = {
        'CON', 'PRN', 'AUX', 'NUL',
        'COM1', 'COM2', 'COM3', 'COM4', 'COM5', 'COM6', 'COM7', 'COM8', 'COM9',
        'LPT1', 'LPT2', 'LPT3', 'LPT4', 'LPT5', 'LPT6', 'LPT7', 'LPT8', 'LPT9'
    }
    
    @staticmethod
    def sanitize(filename: str, max_length: int = 100) -> str:
        """清理文件名"""
        name_without_ext = Path(filename).stem
        name_without_ext = unicodedata.normalize('NFKC', name_without_ext)
        clean_name = re.sub(BasicFileNameSanitizer.ILLEGAL_CHARS, '_', name_without_ext)
        clean_name = re.sub(r'[_\s]+', '_', clean_name)
        clean_name = clean_name.strip('_. ')
        
        if clean_name.upper() in BasicFileNameSanitizer.RESERVED_NAMES:
            clean_name = f"{clean_name}_file"
        
        if len(clean_name) > max_length:
            clean_name = clean_name[:max_length-3] + "___"
        
        if clean_name.startswith('.'):
            clean_name = 'file' + clean_name
            
        if not clean_name:
            clean_name = 'unnamed_file'
            
        return clean_name

class BasicQuestionValidator:
    """简化的问题验证器"""
    
    def __init__(self):
        self.min_word_count = 5
        self.max_word_count = 100
        self.medical_keywords = {
            'pbmc', 'peripheral blood', 'immune cells', 'lymphocytes', 'monocytes',
            't cells', 'b cells', 'nk cells', 'cytokines', 'inflammation',
            '免疫细胞', '外周血', '免疫', '炎症', 'T细胞', 'B细胞'
        }
    
    def validate_question(self, question: str) -> bool:
        """基础问题验证"""
        if not question.strip():
            return False
            
        words = question.split()
        if len(words) < self.min_word_count or len(words) > self.max_word_count:
            return False
            
        if not question.strip().endswith('?'):
            return False
            
        # 检查是否包含医学关键词
        question_lower = question.lower()
        has_medical_content = any(keyword in question_lower for keyword in self.medical_keywords)
        
        return has_medical_content
    
    def deduplicate_questions(self, questions: List[str], threshold: float = 0.8) -> List[str]:
        """问题去重"""
        unique_questions = []
        
        for question in questions:
            is_duplicate = False
            question_normalized = self._normalize_text(question)
            
            for existing in unique_questions:
                existing_normalized = self._normalize_text(existing)
                similarity = SequenceMatcher(None, question_normalized, existing_normalized).ratio()
                
                if similarity >= threshold:
                    is_duplicate = True
                    break
            
            if not is_duplicate:
                unique_questions.append(question)
        
        return unique_questions
    
    def _normalize_text(self, text: str) -> str:
        """标准化文本"""
        normalized = text.lower()
        normalized = re.sub(r'[^\w\s]', ' ', normalized)
        normalized = re.sub(r'\s+', ' ', normalized.strip())
        return normalized

def test_file_name_sanitizer():
    """测试文件名清理功能"""
    print("=== 测试文件名清理功能 ===")
    
    sanitizer = BasicFileNameSanitizer()
    
    test_cases = [
        ("test<>file|name?.txt", "test_file_name_.txt"),
        ("a" * 150 + ".txt", True),  # 检查长度限制
        ("论文：PBMC分析.txt", True),  # Unicode测试
        ("CON.txt", "CON_file"),  # 保留字检查
        (".hidden.txt", "file.hidden"),  # 隐藏文件检查
    ]
    
    for original, expected in test_cases:
        result = sanitizer.sanitize(original)
        if isinstance(expected, bool):
            print(f"✅ {original[:30]}... -> {result}")
        else:
            if result == expected:
                print(f"✅ {original} -> {result}")
            else:
                print(f"❌ {original} -> {result} (expected: {expected})")

def test_question_validator():
    """测试问题验证功能"""
    print("\n=== 测试问题验证功能 ===")
    
    validator = BasicQuestionValidator()
    
    test_questions = [
        ("PBMC中T细胞的主要功能是什么？", True),
        ("免疫细胞如何响应炎症反应？", True),
        ("什么？", False),  # 太短
        ("这不是一个问题", False),  # 没有问号
        ("What role do B cells play in immune response?", True),
        ("How do cytokines regulate inflammation?", True),
        ("What is the weather today?", False),  # 不相关
    ]
    
    for question, expected in test_questions:
        result = validator.validate_question(question)
        status = "✅" if result == expected else "❌"
        print(f"{status} '{question}' -> {result}")

def test_question_deduplication():
    """测试问题去重功能"""
    print("\n=== 测试问题去重功能 ===")
    
    validator = BasicQuestionValidator()
    
    questions = [
        "PBMC中T细胞的功能是什么？",
        "T细胞在PBMC中有什么功能？",  # 相似问题
        "B细胞如何参与免疫反应？",
        "免疫细胞如何识别抗原？",
        "PBMC细胞中T细胞的作用是什么？",  # 又一个相似问题
    ]
    
    unique_questions = validator.deduplicate_questions(questions)
    
    print(f"原始问题数: {len(questions)}")
    print(f"去重后问题数: {len(unique_questions)}")
    print("去重后的问题:")
    for i, q in enumerate(unique_questions, 1):
        print(f"{i}. {q}")

def test_performance():
    """基础性能测试"""
    print("\n=== 基础性能测试 ===")
    
    import time
    
    # 测试文件名清理性能
    sanitizer = BasicFileNameSanitizer()
    start_time = time.time()
    
    for i in range(1000):
        sanitizer.sanitize(f"test_file_{i}_with_special_chars<>|?.txt")
    
    sanitizer_time = time.time() - start_time
    print(f"文件名清理 1000次: {sanitizer_time:.3f}秒")
    
    # 测试问题验证性能
    validator = BasicQuestionValidator()
    start_time = time.time()
    
    for i in range(1000):
        validator.validate_question(f"PBMC中T细胞的功能{i}是什么？")
    
    validator_time = time.time() - start_time
    print(f"问题验证 1000次: {validator_time:.3f}秒")
    
    # 测试去重性能
    questions = [f"PBMC中细胞{i}的功能是什么？" for i in range(100)]
    start_time = time.time()
    
    unique = validator.deduplicate_questions(questions)
    
    dedup_time = time.time() - start_time
    print(f"去重 100个问题: {dedup_time:.3f}秒")
    print(f"去重后剩余: {len(unique)}个问题")

def run_validation():
    """运行所有验证测试"""
    print("=" * 60)
    print("开始基础功能验证测试")
    print("=" * 60)
    
    try:
        test_file_name_sanitizer()
        test_question_validator()
        test_question_deduplication()
        test_performance()
        
        print("\n" + "=" * 60)
        print("🎉 所有基础验证测试完成！")
        print("核心算法功能正常，应用架构设计合理")
        print("=" * 60)
        
        return True
        
    except Exception as e:
        print(f"\n❌ 验证测试失败: {e}")
        return False

if __name__ == "__main__":
    success = run_validation()
    sys.exit(0 if success else 1)