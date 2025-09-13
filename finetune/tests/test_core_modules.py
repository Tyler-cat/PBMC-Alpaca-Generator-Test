"""
核心模块测试用例
测试文件处理、配置管理、提示模板等核心功能
"""
import pytest
import asyncio
import tempfile
import json
from pathlib import Path
from unittest.mock import Mock, AsyncMock, patch

import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.config import AppConfig, APIProviderConfig, load_config
from src.file_processor import FileProcessor, FileNameSanitizer, PaperFile
from src.prompt_template import PBMCPromptTemplate, PromptManager
from src.question_validator import QuestionValidator, MedicalKeywordExtractor
from src.output_manager import OutputManager


class TestFileNameSanitizer:
    """文件名清理器测试"""
    
    def setup_method(self):
        self.sanitizer = FileNameSanitizer()
    
    def test_basic_sanitization(self):
        """测试基本文件名清理"""
        test_cases = [
            ("normal_file.txt", "normal_file.txt"),
            ("file with spaces.txt", "file_with_spaces.txt"),
            ("file<>:\"/|?*.txt", "file_________.txt"),
            ("中文文件名.txt", "中文文件名.txt"),
            ("file\x00\x01\x02.txt", "file___.txt"),
        ]
        
        for input_name, expected in test_cases:
            result = self.sanitizer.sanitize(input_name)
            assert result == expected, f"Expected {expected}, got {result} for input {input_name}"
    
    def test_length_limit(self):
        """测试长文件名处理"""
        long_name = "a" * 300 + ".txt"
        result = self.sanitizer.sanitize(long_name)
        assert len(result) <= 255
        assert result.endswith(".txt")
    
    def test_reserved_names(self):
        """测试保留文件名处理"""
        reserved_names = ["CON.txt", "PRN.txt", "AUX.txt", "NUL.txt"]
        for name in reserved_names:
            result = self.sanitizer.sanitize(name)
            assert result != name.lower()
            assert result.startswith("_")


class TestFileProcessor:
    """文件处理器测试"""
    
    def setup_method(self):
        self.processor = FileProcessor()
        self.temp_dir = None
    
    def teardown_method(self):
        if self.temp_dir:
            # 清理临时目录
            import shutil
            shutil.rmtree(self.temp_dir, ignore_errors=True)
    
    def create_test_files(self):
        """创建测试文件"""
        import tempfile
        self.temp_dir = tempfile.mkdtemp()
        temp_path = Path(self.temp_dir)
        
        # 创建测试文件
        test_files = {
            "paper1.txt": "This is a study on PBMC cells and immune response.",
            "paper2.txt": "Research on T cells and B cells in peripheral blood.",
            "不相关论文.txt": "This paper is about plant biology, not immunology.",
            "empty.txt": "",
        }
        
        for filename, content in test_files.items():
            (temp_path / filename).write_text(content, encoding='utf-8')
        
        return temp_path
    
    @pytest.mark.asyncio
    async def test_scan_directory(self):
        """测试目录扫描功能"""
        test_dir = self.create_test_files()
        papers = await self.processor.scan_directory(str(test_dir))
        
        assert len(papers) == 4  # 所有txt文件都应该被找到
        filenames = [p.original_filename for p in papers]
        assert "paper1.txt" in filenames
        assert "paper2.txt" in filenames
        assert "不相关论文.txt" in filenames
        assert "empty.txt" in filenames
    
    @pytest.mark.asyncio
    async def test_read_file_async(self):
        """测试异步文件读取"""
        test_dir = self.create_test_files()
        test_file = test_dir / "paper1.txt"
        
        content = await self.processor.read_file_async(str(test_file))
        assert content == "This is a study on PBMC cells and immune response."
    
    def test_validate_file_size(self):
        """测试文件大小验证"""
        # 模拟大文件
        large_size = self.processor.max_file_size_bytes + 1
        assert not self.processor.validate_file_size(large_size)
        
        # 正常大小文件
        normal_size = 1024
        assert self.processor.validate_file_size(normal_size)


class TestPromptTemplate:
    """提示模板测试"""
    
    def setup_method(self):
        self.template = PBMCPromptTemplate()
    
    def test_question_generation_prompt(self):
        """测试问题生成提示"""
        content = "This study investigates PBMC activation in response to inflammatory stimuli."
        prompt = self.template.create_question_generation_prompt(content)
        
        assert "PBMC" in prompt
        assert "问题" in prompt
        assert content in prompt
        assert len(prompt) > 100  # 确保提示足够详细
    
    def test_validation_prompt(self):
        """测试验证提示"""
        questions = ["什么是PBMC？", "PBMC在免疫反应中的作用是什么？"]
        prompt = self.template.create_validation_prompt(questions)
        
        assert "验证" in prompt or "质量" in prompt
        assert all(q in prompt for q in questions)


class TestPromptManager:
    """提示管理器测试"""
    
    def setup_method(self):
        self.manager = PromptManager()
    
    def test_content_relevance_detection(self):
        """测试内容相关性检测"""
        # 相关内容
        relevant_texts = [
            "PBMC cells were isolated and analyzed using flow cytometry.",
            "T cell activation was measured in peripheral blood samples.",
            "Immune cell populations in PBMC showed significant changes.",
            "外周血单核细胞(PBMC)在炎症反应中起重要作用。"
        ]
        
        for text in relevant_texts:
            assert self.manager.is_content_relevant(text), f"应该识别为相关: {text}"
        
        # 不相关内容
        irrelevant_texts = [
            "This study focuses on plant photosynthesis mechanisms.",
            "Mathematical modeling of fluid dynamics in engineering.",
            "Historical analysis of ancient civilizations.",
        ]
        
        for text in irrelevant_texts:
            assert not self.manager.is_content_relevant(text), f"应该识别为不相关: {text}"


class TestMedicalKeywordExtractor:
    """医学关键词提取器测试"""
    
    def setup_method(self):
        self.extractor = MedicalKeywordExtractor()
    
    def test_extract_keywords(self):
        """测试关键词提取"""
        text = "PBMC cells were analyzed using flow cytometry to study T cell activation and cytokine production."
        keywords = self.extractor.extract_keywords(text)
        
        expected_keywords = ["PBMC", "flow cytometry", "T cell", "cytokine"]
        for keyword in expected_keywords:
            assert any(keyword.lower() in k.lower() for k in keywords), f"应该提取到关键词: {keyword}"
    
    def test_calculate_relevance_score(self):
        """测试相关性评分"""
        # 高相关性文本
        high_relevance_text = "PBMC isolation and T cell activation analysis using flow cytometry"
        high_score = self.extractor.calculate_relevance_score(high_relevance_text)
        assert high_score > 0.7
        
        # 低相关性文本
        low_relevance_text = "Plant biology and photosynthesis research methods"
        low_score = self.extractor.calculate_relevance_score(low_relevance_text)
        assert low_score < 0.3


class TestQuestionValidator:
    """问题验证器测试"""
    
    def setup_method(self):
        self.validator = QuestionValidator(min_question_length=10)
    
    @pytest.mark.asyncio
    async def test_validate_questions(self):
        """测试问题验证"""
        questions = [
            "什么是PBMC细胞？",  # 有效问题
            "PBMC在免疫反应中的作用机制是什么？",  # 有效问题
            "短问题",  # 太短，应该被过滤
            "什么是PBMC细胞？",  # 重复，应该被去重
            "这是一个关于植物学的问题，与PBMC无关？",  # 不相关，应该被过滤
        ]
        
        validated = await self.validator.validate_questions(questions)
        
        # 检查结果
        assert len(validated) < len(questions)  # 应该过滤掉一些问题
        validated_texts = [q["question"] for q in validated]
        assert "什么是PBMC细胞？" in validated_texts
        assert "PBMC在免疫反应中的作用机制是什么？" in validated_texts
        assert "短问题" not in validated_texts
        
        # 检查去重（不应该有重复的问题）
        unique_questions = set(validated_texts)
        assert len(unique_questions) == len(validated_texts)


class TestOutputManager:
    """输出管理器测试"""
    
    def setup_method(self):
        self.temp_dir = None
    
    def teardown_method(self):
        if self.temp_dir:
            import shutil
            shutil.rmtree(self.temp_dir, ignore_errors=True)
    
    @pytest.mark.asyncio
    async def test_save_questions(self):
        """测试问题保存功能"""
        import tempfile
        self.temp_dir = tempfile.mkdtemp()
        
        manager = OutputManager(base_output_dir=self.temp_dir)
        
        questions = [
            {
                "question": "什么是PBMC？",
                "metadata": {
                    "relevance_score": 0.9,
                    "keywords": ["PBMC", "immune"],
                    "complexity": "basic"
                }
            },
            {
                "question": "PBMC在免疫反应中的作用是什么？",
                "metadata": {
                    "relevance_score": 0.95,
                    "keywords": ["PBMC", "immune response"],
                    "complexity": "intermediate"
                }
            }
        ]
        
        output_file = "test_paper.jsonl"
        await manager.save_questions(questions, output_file)
        
        # 验证文件是否创建
        output_path = Path(self.temp_dir) / output_file
        assert output_path.exists()
        
        # 验证内容
        with open(output_path, 'r', encoding='utf-8') as f:
            lines = f.readlines()
        
        assert len(lines) == 2
        
        # 验证JSON格式
        for line in lines:
            data = json.loads(line.strip())
            assert "question" in data
            assert "metadata" in data


class TestConfiguration:
    """配置管理测试"""
    
    def test_api_provider_config(self):
        """测试API提供商配置"""
        config = APIProviderConfig(
            provider_type="openrouter",
            api_key="test-key",
            model_name="test-model"
        )
        
        assert config.provider_type == "openrouter"
        assert config.api_key == "test-key"
        assert config.model_name == "test-model"
        assert config.is_configured()
    
    def test_app_config_defaults(self):
        """测试应用配置默认值"""
        provider_config = APIProviderConfig(
            provider_type="openrouter",
            api_key="test-key",
            model_name="test-model"
        )
        
        app_config = AppConfig(api_provider_config=provider_config)
        
        assert app_config.max_concurrent_requests == 10
        assert app_config.max_retries == 3
        assert app_config.output_directory == "output"
        assert app_config.log_level == "INFO"
    
    def test_config_loading_with_env_vars(self):
        """测试环境变量配置加载"""
        # 模拟环境变量
        env_vars = {
            "API_PROVIDER": "openrouter",
            "OPENROUTER_API_KEY": "test-key",
            "OPENROUTER_MODEL": "test-model",
            "MAX_CONCURRENT_REQUESTS": "15"
        }
        
        with patch.dict('os.environ', env_vars):
            config = load_config()
            assert config.api_provider_config.provider_type == "openrouter"
            assert config.api_provider_config.api_key == "test-key"
            assert config.max_concurrent_requests == 15


# 性能测试
class TestPerformance:
    """性能测试"""
    
    @pytest.mark.asyncio
    async def test_concurrent_file_processing(self):
        """测试并发文件处理性能"""
        import time
        import tempfile
        
        # 创建多个测试文件
        temp_dir = tempfile.mkdtemp()
        temp_path = Path(temp_dir)
        
        try:
            # 创建100个小文件
            for i in range(100):
                (temp_path / f"paper_{i}.txt").write_text(
                    f"PBMC study {i}: T cell activation and immune response analysis.",
                    encoding='utf-8'
                )
            
            processor = FileProcessor()
            
            # 测量扫描时间
            start_time = time.time()
            papers = await processor.scan_directory(str(temp_path))
            scan_time = time.time() - start_time
            
            assert len(papers) == 100
            assert scan_time < 5.0  # 应该在5秒内完成扫描
            
            # 测量并发读取时间
            start_time = time.time()
            tasks = [processor.read_file_async(str(paper.file_path)) for paper in papers[:10]]
            results = await asyncio.gather(*tasks)
            read_time = time.time() - start_time
            
            assert len(results) == 10
            assert all(result for result in results)  # 所有文件都应该成功读取
            assert read_time < 2.0  # 10个文件应该在2秒内读取完成
            
        finally:
            import shutil
            shutil.rmtree(temp_dir, ignore_errors=True)
    
    def test_memory_usage(self):
        """测试内存使用情况"""
        import psutil
        import gc
        
        process = psutil.Process()
        initial_memory = process.memory_info().rss
        
        # 创建大量对象
        large_data = []
        for i in range(10000):
            large_data.append({
                "question": f"Question {i} about PBMC and immune cells?",
                "metadata": {
                    "relevance_score": 0.9,
                    "keywords": ["PBMC", "immune", "cells"],
                    "complexity": "medium"
                }
            })
        
        peak_memory = process.memory_info().rss
        memory_increase = peak_memory - initial_memory
        
        # 清理
        del large_data
        gc.collect()
        
        final_memory = process.memory_info().rss
        
        # 验证内存使用是合理的
        assert memory_increase < 100 * 1024 * 1024  # 不应该超过100MB
        assert (peak_memory - final_memory) > memory_increase * 0.8  # 大部分内存应该被释放


if __name__ == "__main__":
    pytest.main([__file__, "-v"])