#!/usr/bin/env python3
"""
简化测试脚本 - 使用Python内置unittest模块
不需要外部依赖，直接验证核心功能
"""

import sys
import unittest
import asyncio
import tempfile
from pathlib import Path
import json
import os

# 添加src目录到路径
sys.path.insert(0, str(Path(__file__).parent / "src"))

# 导入要测试的模块
try:
    from config import Configuration
    from file_processor import FileProcessor, FileNameSanitizer
    from prompt_template import PromptTemplate
    from question_validator import QuestionValidator
    from output_manager import OutputManager
    print("✅ 所有核心模块导入成功")
except ImportError as e:
    print(f"❌ 模块导入失败: {e}")
    sys.exit(1)


class TestCoreModules(unittest.TestCase):
    """测试核心模块"""
    
    def setUp(self):
        """设置测试环境"""
        self.temp_dir = tempfile.mkdtemp()
        self.config_data = {
            "input_dir": self.temp_dir,
            "output_dir": self.temp_dir,
            "api_provider": "openrouter",
            "openrouter_api_key": "test_key",
            "questions_per_paper": 3,
            "max_concurrent_tasks": 2
        }
    
    def test_configuration(self):
        """测试配置管理"""
        config = Configuration(self.config_data)
        
        self.assertEqual(config.get("input_dir"), self.temp_dir)
        self.assertEqual(config.get("api_provider"), "openrouter")
        self.assertEqual(config.get("questions_per_paper"), 3)
        
        # 测试默认值
        self.assertEqual(config.get("nonexistent", "default"), "default")
        
        print("✅ 配置管理测试通过")
    
    def test_file_name_sanitizer(self):
        """测试文件名清理"""
        sanitizer = FileNameSanitizer()
        
        # 测试基本清理
        result = sanitizer.sanitize("test<>file|name?.txt")
        self.assertEqual(result, "test_file_name_.txt")
        
        # 测试长文件名
        long_name = "a" * 300 + ".txt"
        result = sanitizer.sanitize(long_name)
        self.assertLessEqual(len(result), 255)
        
        # 测试Unicode字符
        result = sanitizer.sanitize("论文：PBMC分析.txt")
        self.assertIn("论文", result)
        
        print("✅ 文件名清理测试通过")
    
    def test_prompt_template(self):
        """测试提示词模板"""
        template = PromptTemplate()
        
        paper_content = "这是一篇关于PBMC的论文，研究了T细胞的功能。"
        
        # 获取模板
        system_prompt = template.get_system_prompt()
        user_prompt = template.get_user_prompt(paper_content, 3)
        
        self.assertIn("PBMC", system_prompt)
        self.assertIn("免疫细胞", system_prompt)
        self.assertIn(paper_content, user_prompt)
        self.assertIn("3", user_prompt)
        
        print("✅ 提示词模板测试通过")
    
    def test_question_validator(self):
        """测试问题验证"""
        validator = QuestionValidator()
        
        # 测试有效问题
        valid_question = "PBMC中T细胞的主要功能是什么？"
        self.assertTrue(validator.validate_question(valid_question))
        
        # 测试无效问题（太短）
        invalid_question = "什么？"
        self.assertFalse(validator.validate_question(invalid_question))
        
        # 测试去重
        questions = [
            "PBMC的功能是什么？",
            "PBMC有什么功能？",  # 相似问题
            "T细胞如何工作？"
        ]
        
        unique_questions = validator.deduplicate_questions(questions)
        self.assertLessEqual(len(unique_questions), len(questions))
        
        print("✅ 问题验证测试通过")
    
    def test_file_processor(self):
        """测试文件处理"""
        processor = FileProcessor()
        
        # 创建测试文件
        test_file = Path(self.temp_dir) / "test.txt"
        test_content = "这是一个测试文件，包含PBMC相关内容。"
        test_file.write_text(test_content, encoding='utf-8')
        
        # 测试文件读取
        content = processor.read_file(test_file)
        self.assertEqual(content.strip(), test_content)
        
        # 测试文件扫描
        files = processor.scan_directory(self.temp_dir)
        self.assertGreater(len(files), 0)
        
        print("✅ 文件处理测试通过")
    
    def test_output_manager(self):
        """测试输出管理"""
        output_dir = Path(self.temp_dir)
        manager = OutputManager(output_dir)
        
        # 测试JSONL保存
        test_data = [
            {"question": "问题1", "context": "上下文1"},
            {"question": "问题2", "context": "上下文2"}
        ]
        
        filename = "test_output.jsonl"
        manager.save_jsonl(test_data, filename)
        
        # 验证文件存在
        output_file = output_dir / filename
        self.assertTrue(output_file.exists())
        
        # 验证内容
        with open(output_file, 'r', encoding='utf-8') as f:
            lines = f.readlines()
            self.assertEqual(len(lines), 2)
            
            # 验证JSON格式
            for line in lines:
                data = json.loads(line.strip())
                self.assertIn("question", data)
                self.assertIn("context", data)
        
        print("✅ 输出管理测试通过")


class TestIntegration(unittest.TestCase):
    """集成测试"""
    
    def setUp(self):
        """设置测试环境"""
        self.temp_dir = tempfile.mkdtemp()
        self.config = Configuration({
            "input_dir": self.temp_dir,
            "output_dir": self.temp_dir,
            "api_provider": "test",
            "questions_per_paper": 2,
            "max_concurrent_tasks": 1
        })
    
    def test_workflow_integration(self):
        """测试工作流集成"""
        # 创建测试文件
        test_file = Path(self.temp_dir) / "pbmc_paper.txt"
        test_content = """
        这是一篇关于PBMC（外周血单个核细胞）的研究论文。
        研究了T细胞和B细胞在免疫反应中的作用。
        实验使用了单细胞RNA测序技术分析细胞类型。
        """
        test_file.write_text(test_content, encoding='utf-8')
        
        # 测试文件处理链
        processor = FileProcessor()
        sanitizer = FileNameSanitizer()
        template = PromptTemplate()
        validator = QuestionValidator()
        output_manager = OutputManager(Path(self.temp_dir))
        
        # 1. 扫描文件
        files = processor.scan_directory(self.temp_dir)
        self.assertGreater(len(files), 0)
        
        # 2. 读取内容
        content = processor.read_file(test_file)
        self.assertIn("PBMC", content)
        
        # 3. 生成提示词
        system_prompt = template.get_system_prompt()
        user_prompt = template.get_user_prompt(content, 2)
        self.assertIn("PBMC", system_prompt)
        
        # 4. 模拟问题生成
        mock_questions = [
            "PBMC中主要包含哪些细胞类型？",
            "单细胞RNA测序在PBMC研究中的应用是什么？"
        ]
        
        # 5. 验证问题
        for question in mock_questions:
            self.assertTrue(validator.validate_question(question))
        
        # 6. 清理文件名
        clean_name = sanitizer.sanitize(test_file.name)
        self.assertTrue(clean_name.endswith('.txt'))
        
        # 7. 保存结果
        output_data = [
            {"question": q, "context": content[:200], "source": clean_name}
            for q in mock_questions
        ]
        
        output_manager.save_jsonl(output_data, "test_results.jsonl")
        
        # 验证输出文件
        output_file = Path(self.temp_dir) / "test_results.jsonl"
        self.assertTrue(output_file.exists())
        
        print("✅ 工作流集成测试通过")


def run_tests():
    """运行所有测试"""
    print("=" * 60)
    print("开始运行简化测试套件")
    print("=" * 60)
    
    # 创建测试套件
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()
    
    # 添加测试
    suite.addTests(loader.loadTestsFromTestCase(TestCoreModules))
    suite.addTests(loader.loadTestsFromTestCase(TestIntegration))
    
    # 运行测试
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    
    # 输出结果
    print("\n" + "=" * 60)
    print("测试结果汇总:")
    print(f"运行测试: {result.testsRun}")
    print(f"失败: {len(result.failures)}")
    print(f"错误: {len(result.errors)}")
    
    if result.failures:
        print("\n失败的测试:")
        for test, traceback in result.failures:
            print(f"- {test}: {traceback}")
    
    if result.errors:
        print("\n错误的测试:")
        for test, traceback in result.errors:
            print(f"- {test}: {traceback}")
    
    if result.wasSuccessful():
        print("\n🎉 所有测试通过！")
        return True
    else:
        print("\n❌ 部分测试失败")
        return False


if __name__ == "__main__":
    success = run_tests()
    sys.exit(0 if success else 1)