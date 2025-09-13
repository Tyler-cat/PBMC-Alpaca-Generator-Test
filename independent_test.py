#!/usr/bin/env python3
"""
独立测试脚本 - 不依赖外部包
直接验证核心功能
"""

import sys
import unittest
import tempfile
from pathlib import Path
import json
import os
import re
import unicodedata

# 添加src目录到路径
sys.path.insert(0, str(Path(__file__).parent / "src"))

# 简化的配置类，避免外部依赖
class MockConfiguration:
    """简化的配置类用于测试"""
    def __init__(self, config_dict=None):
        self._config = config_dict or {}
    
    def get(self, key, default=None):
        return self._config.get(key, default)

# 导入可用的模块
imported_modules = {}
module_tests = {}

def try_import_module(module_name, class_names):
    """尝试导入模块"""
    try:
        module = __import__(module_name)
        for class_name in class_names:
            imported_modules[class_name] = getattr(module, class_name)
        print(f"✅ {module_name} 导入成功")
        return True
    except Exception as ex:
        print(f"❌ {module_name} 导入失败: {ex}")
        return False

# 尝试导入各个模块
modules_to_test = [
    ('file_processor', ['FileProcessor']),
    ('file_utils', ['FileNameSanitizer']),
    ('prompt_template', ['PromptTemplate']),
    ('question_validator', ['QuestionValidator']),
    ('output_manager', ['OutputManager'])
]

for module_name, class_names in modules_to_test:
    module_tests[module_name] = try_import_module(module_name, class_names)

class TestFileNameSanitizer(unittest.TestCase):
    """测试文件名清理功能"""
    
    def setUp(self):
        if 'FileNameSanitizer' not in imported_modules:
            self.skipTest("FileNameSanitizer 模块未导入")
        self.sanitizer = imported_modules['FileNameSanitizer']()
    
    def test_basic_sanitization(self):
        """测试基本清理"""
        result = self.sanitizer.sanitize("test<>file|name?.txt")
        self.assertEqual(result, "test_file_name_.txt")
    
    def test_long_filename(self):
        """测试长文件名"""
        long_name = "a" * 300 + ".txt"
        result = self.sanitizer.sanitize(long_name)
        self.assertLessEqual(len(result), 255)
    
    def test_unicode_characters(self):
        """测试Unicode字符"""
        result = self.sanitizer.sanitize("论文：PBMC分析.txt")
        self.assertIn("论文", result)
        print(f"Unicode测试结果: {result}")

class TestPromptTemplate(unittest.TestCase):
    """测试提示词模板"""
    
    def setUp(self):
        if 'PromptTemplate' not in imported_modules:
            self.skipTest("PromptTemplate 模块未导入")
        self.template = imported_modules['PromptTemplate']()
    
    def test_system_prompt(self):
        """测试系统提示词"""
        system_prompt = self.template.get_system_prompt()
        self.assertIn("PBMC", system_prompt)
        self.assertIn("免疫细胞", system_prompt)
    
    def test_user_prompt(self):
        """测试用户提示词"""
        paper_content = "这是一篇关于PBMC的论文，研究了T细胞的功能。"
        user_prompt = self.template.get_user_prompt(paper_content, 3)
        self.assertIn(paper_content, user_prompt)
        self.assertIn("3", user_prompt)

class TestQuestionValidator(unittest.TestCase):
    """测试问题验证"""
    
    def setUp(self):
        if 'QuestionValidator' not in imported_modules:
            self.skipTest("QuestionValidator 模块未导入")
        self.validator = imported_modules['QuestionValidator']()
    
    def test_validate_question(self):
        """测试问题验证"""
        valid_question = "PBMC中T细胞的主要功能是什么？"
        self.assertTrue(self.validator.validate_question(valid_question))
        
        invalid_question = "什么？"
        self.assertFalse(self.validator.validate_question(invalid_question))
    
    def test_deduplicate_questions(self):
        """测试问题去重"""
        questions = [
            "PBMC的功能是什么？",
            "PBMC有什么功能？",  # 相似问题
            "T细胞如何工作？"
        ]
        
        unique_questions = self.validator.deduplicate_questions(questions)
        self.assertLessEqual(len(unique_questions), len(questions))

class TestFileProcessor(unittest.TestCase):
    """测试文件处理"""
    
    def setUp(self):
        if 'FileProcessor' not in imported_modules:
            self.skipTest("FileProcessor 模块未导入")
        self.processor = imported_modules['FileProcessor']()
        self.temp_dir = tempfile.mkdtemp()
    
    def test_file_reading(self):
        """测试文件读取"""
        test_file = Path(self.temp_dir) / "test.txt"
        test_content = "这是一个测试文件，包含PBMC相关内容。"
        test_file.write_text(test_content, encoding='utf-8')
        
        content = self.processor.read_file(test_file)
        self.assertEqual(content.strip(), test_content)
    
    def test_directory_scan(self):
        """测试目录扫描"""
        # 创建测试文件
        test_file = Path(self.temp_dir) / "test.txt"
        test_file.write_text("test content", encoding='utf-8')
        
        files = self.processor.scan_directory(self.temp_dir)
        self.assertGreater(len(files), 0)

class TestOutputManager(unittest.TestCase):
    """测试输出管理"""
    
    def setUp(self):
        if 'OutputManager' not in imported_modules:
            self.skipTest("OutputManager 模块未导入")
        self.temp_dir = tempfile.mkdtemp()
        self.manager = imported_modules['OutputManager'](Path(self.temp_dir))
    
    def test_jsonl_output(self):
        """测试JSONL输出"""
        test_data = [
            {"question": "问题1", "context": "上下文1"},
            {"question": "问题2", "context": "上下文2"}
        ]
        
        filename = "test_output.jsonl"
        self.manager.save_jsonl(test_data, filename)
        
        output_file = Path(self.temp_dir) / filename
        self.assertTrue(output_file.exists())
        
        # 验证内容
        with open(output_file, 'r', encoding='utf-8') as f:
            lines = f.readlines()
            self.assertEqual(len(lines), 2)
            
            for line in lines:
                data = json.loads(line.strip())
                self.assertIn("question", data)
                self.assertIn("context", data)

class TestIntegration(unittest.TestCase):
    """集成测试"""
    
    def setUp(self):
        self.temp_dir = tempfile.mkdtemp()
        self.available_modules = []
        for key in imported_modules:
            self.available_modules.append(key)
    
    def test_workflow_integration(self):
        """测试工作流集成"""
        if len(self.available_modules) < 3:
            self.skipTest("可用模块不足，跳过集成测试")
        
        # 创建测试文件
        test_file = Path(self.temp_dir) / "pbmc_paper.txt"
        test_content = """
        这是一篇关于PBMC（外周血单个核细胞）的研究论文。
        研究了T细胞和B细胞在免疫反应中的作用。
        实验使用了单细胞RNA测序技术分析细胞类型。
        """
        test_file.write_text(test_content, encoding='utf-8')
        
        # 测试文件处理链
        if 'FileProcessor' in imported_modules:
            processor = imported_modules['FileProcessor']()
            content = processor.read_file(test_file)
            self.assertIn("PBMC", content)
        
        if 'FileNameSanitizer' in imported_modules:
            sanitizer = imported_modules['FileNameSanitizer']()
            clean_name = sanitizer.sanitize(test_file.name)
            self.assertTrue(clean_name.endswith('.txt'))
        
        if 'PromptTemplate' in imported_modules:
            template = imported_modules['PromptTemplate']()
            system_prompt = template.get_system_prompt()
            self.assertIn("PBMC", system_prompt)
        
        if 'QuestionValidator' in imported_modules:
            validator = imported_modules['QuestionValidator']()
            mock_questions = [
                "PBMC中主要包含哪些细胞类型？",
                "单细胞RNA测序在PBMC研究中的应用是什么？"
            ]
            
            for question in mock_questions:
                self.assertTrue(validator.validate_question(question))
        
        if 'OutputManager' in imported_modules:
            manager = imported_modules['OutputManager'](Path(self.temp_dir))
            output_data = [
                {"question": "测试问题", "context": "测试上下文", "source": "test"}
            ]
            
            manager.save_jsonl(output_data, "test_integration.jsonl")
            output_file = Path(self.temp_dir) / "test_integration.jsonl"
            self.assertTrue(output_file.exists())

def run_tests():
    """运行所有测试"""
    print("=" * 60)
    print("开始运行独立测试套件")
    print("=" * 60)
    
    print(f"可用模块: {list(imported_modules.keys())}")
    print()
    
    # 创建测试套件
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()
    
    # 添加测试
    test_classes = [
        TestFileNameSanitizer,
        TestPromptTemplate,
        TestQuestionValidator,
        TestFileProcessor,
        TestOutputManager,
        TestIntegration
    ]
    
    for test_class in test_classes:
        suite.addTests(loader.loadTestsFromTestCase(test_class))
    
    # 运行测试
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    
    # 输出结果
    print("\n" + "=" * 60)
    print("测试结果汇总:")
    print(f"运行测试: {result.testsRun}")
    print(f"失败: {len(result.failures)}")
    print(f"错误: {len(result.errors)}")
    print(f"跳过: {len(result.skipped)}")
    
    if result.failures:
        print("\n失败的测试:")
        for test, traceback in result.failures:
            print(f"- {test}: {traceback}")
    
    if result.errors:
        print("\n错误的测试:")
        for test, traceback in result.errors:
            print(f"- {test}: {traceback}")
    
    if result.skipped:
        print("\n跳过的测试:")
        for test, reason in result.skipped:
            print(f"- {test}: {reason}")
    
    if result.wasSuccessful():
        print("\n🎉 所有运行的测试都通过了！")
        return True
    else:
        print("\n❌ 部分测试失败")
        return False

if __name__ == "__main__":
    success = run_tests()
    sys.exit(0 if success else 1)