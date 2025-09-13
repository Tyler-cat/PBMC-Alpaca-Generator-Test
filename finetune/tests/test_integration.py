"""
端到端集成测试
测试完整的问题生成流程
"""
import pytest
import asyncio
import tempfile
import json
from pathlib import Path
from unittest.mock import Mock, AsyncMock, patch

import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.main import PBMCQuestionGenerator
from src.config import AppConfig, APIProviderConfig
from src.api_client import APIError


class TestEndToEndIntegration:
    """端到端集成测试"""
    
    def setup_method(self):
        """测试初始化"""
        self.temp_dir = None
        self.output_dir = None
    
    def teardown_method(self):
        """测试清理"""
        import shutil
        if self.temp_dir:
            shutil.rmtree(self.temp_dir, ignore_errors=True)
        if self.output_dir:
            shutil.rmtree(self.output_dir, ignore_errors=True)
    
    def create_test_environment(self):
        """创建测试环境"""
        import tempfile
        
        # 创建输入目录和文件
        self.temp_dir = tempfile.mkdtemp()
        input_path = Path(self.temp_dir)
        
        # 创建测试论文文件
        test_papers = {
            "pbmc_study1.txt": """
Title: Peripheral Blood Mononuclear Cells in Immune Response

Abstract: This study investigates the role of peripheral blood mononuclear cells (PBMC) 
in immune response. We isolated PBMC from healthy donors and analyzed their activation 
status using flow cytometry. T cells and B cells showed distinct activation patterns 
in response to inflammatory stimuli. The results demonstrate that PBMC serve as key 
mediators in immune surveillance and response to pathogens.

Methods: PBMC were isolated using density gradient centrifugation with Ficoll-Paque. 
Cell viability was assessed using trypan blue exclusion. Flow cytometry analysis was 
performed to identify T cell subsets (CD4+, CD8+) and B cells (CD19+).

Results: CD4+ T cells showed significant upregulation of activation markers including 
CD25 and CD69 upon stimulation. B cells demonstrated increased antibody production 
capacity. NK cells exhibited enhanced cytotoxic activity.

Conclusion: PBMC represent a heterogeneous population of immune cells that play 
critical roles in adaptive and innate immunity.
            """,
            
            "immunology_research.txt": """
Title: T Cell Activation Mechanisms in PBMC

This research focuses on understanding T cell activation mechanisms within peripheral 
blood mononuclear cell populations. We examined the expression of various activation 
markers on CD4+ and CD8+ T cells following in vitro stimulation.

Key findings include:
1. CD4+ T cells express higher levels of CD25 compared to CD8+ T cells
2. Cytokine production profiles differ between T cell subsets
3. Memory T cells show faster activation kinetics than naive T cells

The study employed single-cell RNA sequencing (scRNA-seq) to profile gene expression 
changes during T cell activation. Differential gene expression analysis revealed 
key pathways involved in T cell activation including TCR signaling, cell cycle 
regulation, and cytokine production.
            """,
            
            "irrelevant_paper.txt": """
Title: Plant Photosynthesis and Chloroplast Function

This study examines the role of chloroplasts in plant photosynthesis. We investigated 
the light-dependent reactions and the Calvin cycle in various plant species. The 
research focuses on understanding how environmental factors affect photosynthetic 
efficiency and plant growth.

Methods included measurement of chlorophyll fluorescence, gas exchange analysis, 
and biochemical assays of photosynthetic enzymes. Results showed that temperature 
and light intensity significantly impact photosynthetic rates.
            """,
            
            "empty_file.txt": "",
        }
        
        for filename, content in test_papers.items():
            (input_path / filename).write_text(content.strip(), encoding='utf-8')
        
        # 创建输出目录
        self.output_dir = tempfile.mkdtemp()
        
        return input_path, Path(self.output_dir)
    
    @pytest.mark.asyncio
    async def test_complete_workflow(self):
        """测试完整的工作流程"""
        input_dir, output_dir = self.create_test_environment()
        
        # 配置
        api_config = APIProviderConfig(
            provider_type="openrouter",
            api_key="test-key",
            model_name="test-model"
        )
        
        app_config = AppConfig(
            api_provider_config=api_config,
            output_directory=str(output_dir),
            max_concurrent_requests=2,
            log_level="DEBUG"
        )
        
        # Mock API响应
        mock_api_responses = [
            {
                "questions": [
                    "什么是PBMC？",
                    "PBMC在免疫反应中起什么作用？",
                    "如何分离PBMC细胞？"
                ],
                "usage": {"total_tokens": 150}
            },
            {
                "questions": [
                    "T细胞激活的分子机制是什么？",
                    "CD4+和CD8+ T细胞有什么区别？",
                    "什么是单细胞RNA测序？"
                ],
                "usage": {"total_tokens": 200}
            }
        ]
        
        # Mock API客户端
        mock_api_client = AsyncMock()
        mock_api_client.generate_questions_async.side_effect = mock_api_responses
        
        with patch('src.api_client.create_api_client', return_value=mock_api_client):
            generator = PBMCQuestionGenerator(app_config)
            
            # 执行完整流程
            results = await generator.process_directory(str(input_dir))
            
            assert results is not None
            assert "total_papers" in results
            assert "processed_papers" in results
            assert "total_questions" in results
            
            # 验证处理结果
            assert results["total_papers"] >= 2  # 至少处理了相关的论文
            assert results["processed_papers"] >= 2
            assert results["total_questions"] >= 4  # 至少生成了4个问题
            
            # 检查输出文件
            output_files = list(output_dir.glob("*.jsonl"))
            assert len(output_files) >= 2  # 应该生成至少2个输出文件
            
            # 验证输出文件内容
            total_questions = 0
            for file_path in output_files:
                with open(file_path, 'r', encoding='utf-8') as f:
                    lines = f.readlines()
                    total_questions += len(lines)
                    
                    # 验证每行都是有效的JSON
                    for line in lines:
                        question_data = json.loads(line.strip())
                        assert "question" in question_data
                        assert "metadata" in question_data
            
            assert total_questions >= 4
    
    @pytest.mark.asyncio
    async def test_error_handling_integration(self):
        """测试集成环境下的错误处理"""
        input_dir, output_dir = self.create_test_environment()
        
        api_config = APIProviderConfig(
            provider_type="openrouter",
            api_key="test-key",
            model_name="test-model"
        )
        
        app_config = AppConfig(
            api_provider_config=api_config,
            output_directory=str(output_dir),
            max_concurrent_requests=2
        )
        
        # Mock API客户端，模拟部分失败
        mock_api_client = AsyncMock()
        mock_api_client.generate_questions_async.side_effect = [
            {
                "questions": ["成功生成的问题1", "成功生成的问题2"],
                "usage": {"total_tokens": 100}
            },
            APIError("API request failed", status_code=500),  # 模拟API错误
            {
                "questions": ["成功生成的问题3", "成功生成的问题4"],
                "usage": {"total_tokens": 120}
            }
        ]
        
        with patch('src.api_client.create_api_client', return_value=mock_api_client):
            generator = PBMCQuestionGenerator(app_config)
            
            # 执行流程，应该能处理错误并继续
            results = await generator.process_directory(str(input_dir))
            
            assert results is not None
            # 即使有错误，也应该处理了一些文件
            assert results["processed_papers"] >= 1
            assert results["total_questions"] >= 2
    
    @pytest.mark.asyncio
    async def test_concurrent_processing(self):
        """测试并发处理能力"""
        input_dir, output_dir = self.create_test_environment()
        
        # 创建更多测试文件以测试并发
        for i in range(10):
            test_file = input_dir / f"additional_paper_{i}.txt"
            test_file.write_text(
                f"PBMC research paper {i}: This study investigates immune cell "
                f"function and T cell activation in peripheral blood samples. "
                f"Flow cytometry analysis revealed distinct activation patterns.",
                encoding='utf-8'
            )
        
        api_config = APIProviderConfig(
            provider_type="openrouter",
            api_key="test-key",
            model_name="test-model"
        )
        
        app_config = AppConfig(
            api_provider_config=api_config,
            output_directory=str(output_dir),
            max_concurrent_requests=5  # 增加并发数
        )
        
        # Mock API响应
        mock_response = {
            "questions": ["测试问题1", "测试问题2"],
            "usage": {"total_tokens": 80}
        }
        
        mock_api_client = AsyncMock()
        mock_api_client.generate_questions_async.return_value = mock_response
        
        import time
        
        with patch('src.api_client.create_api_client', return_value=mock_api_client):
            generator = PBMCQuestionGenerator(app_config)
            
            start_time = time.time()
            results = await generator.process_directory(str(input_dir))
            end_time = time.time()
            
            processing_time = end_time - start_time
            
            assert results is not None
            assert results["processed_papers"] >= 10
            assert results["total_questions"] >= 20
            
            # 并发处理应该比串行快
            # 假设串行处理每个文件需要0.1秒，14个文件串行需要1.4秒
            # 并发处理应该明显更快
            assert processing_time < 1.0, f"并发处理时间过长: {processing_time}秒"


class TestConfigurationIntegration:
    """配置集成测试"""
    
    @pytest.mark.asyncio
    async def test_different_api_providers(self):
        """测试不同API提供商的集成"""
        import tempfile
        
        temp_dir = tempfile.mkdtemp()
        input_path = Path(temp_dir)
        output_path = Path(temp_dir) / "output"
        output_path.mkdir()
        
        try:
            # 创建测试文件
            test_file = input_path / "test_paper.txt"
            test_file.write_text(
                "PBMC analysis using flow cytometry shows T cell activation patterns.",
                encoding='utf-8'
            )
            
            # 测试不同的API提供商配置
            providers = ["openrouter", "siliconflow", "gemini"]
            
            for provider in providers:
                api_config = APIProviderConfig(
                    provider_type=provider,
                    api_key=f"test-{provider}-key",
                    model_name=f"test-{provider}-model"
                )
                
                app_config = AppConfig(
                    api_provider_config=api_config,
                    output_directory=str(output_path),
                )
                
                # Mock对应的API客户端
                mock_response = {
                    "questions": [f"{provider}生成的问题1", f"{provider}生成的问题2"],
                    "usage": {"total_tokens": 100}
                }
                
                mock_api_client = AsyncMock()
                mock_api_client.generate_questions_async.return_value = mock_response
                
                with patch('src.api_client.create_api_client', return_value=mock_api_client):
                    generator = PBMCQuestionGenerator(app_config)
                    results = await generator.process_directory(str(input_path))
                    
                    assert results is not None
                    assert results["processed_papers"] >= 1
                    assert results["total_questions"] >= 2
        
        finally:
            import shutil
            shutil.rmtree(temp_dir, ignore_errors=True)


class TestRealWorldScenarios:
    """真实场景测试"""
    
    def setup_method(self):
        self.temp_dir = None
    
    def teardown_method(self):
        if self.temp_dir:
            import shutil
            shutil.rmtree(self.temp_dir, ignore_errors=True)
    
    @pytest.mark.asyncio
    async def test_large_dataset_processing(self):
        """测试大数据集处理能力"""
        import tempfile
        
        self.temp_dir = tempfile.mkdtemp()
        input_path = Path(self.temp_dir)
        output_path = input_path / "output"
        output_path.mkdir()
        
        # 创建大量小文件模拟真实场景
        paper_templates = [
            "PBMC isolation and characterization study focusing on {topic}.",
            "Flow cytometry analysis of {cell_type} in peripheral blood samples.",
            "Immune cell activation patterns in {condition} patients using PBMC.",
            "Single-cell RNA sequencing reveals {finding} in T cell populations.",
            "Cytokine production profiles of {cell_subset} from PBMC cultures."
        ]
        
        topics = ["immune response", "inflammation", "autoimmunity", "cancer", "aging"]
        cell_types = ["T cells", "B cells", "NK cells", "monocytes", "dendritic cells"]
        conditions = ["diabetes", "COVID-19", "rheumatoid arthritis", "multiple sclerosis"]
        findings = ["novel gene expression patterns", "activation signatures", "differentiation markers"]
        cell_subsets = ["CD4+ T cells", "CD8+ T cells", "regulatory T cells", "memory B cells"]
        
        # 创建100个文件
        for i in range(100):
            template = paper_templates[i % len(paper_templates)]
            if "{topic}" in template:
                content = template.format(topic=topics[i % len(topics)])
            elif "{cell_type}" in template:
                content = template.format(cell_type=cell_types[i % len(cell_types)])
            elif "{condition}" in template:
                content = template.format(condition=conditions[i % len(conditions)])
            elif "{finding}" in template:
                content = template.format(finding=findings[i % len(findings)])
            elif "{cell_subset}" in template:
                content = template.format(cell_subset=cell_subsets[i % len(cell_subsets)])
            else:
                content = template
            
            file_path = input_path / f"paper_{i:03d}.txt"
            file_path.write_text(content, encoding='utf-8')
        
        # 配置高并发处理
        api_config = APIProviderConfig(
            provider_type="openrouter",
            api_key="test-key",
            model_name="test-model"
        )
        
        app_config = AppConfig(
            api_provider_config=api_config,
            output_directory=str(output_path),
            max_concurrent_requests=20,  # 高并发
            max_retries=2
        )
        
        # Mock快速响应
        mock_response = {
            "questions": ["问题1", "问题2", "问题3"],
            "usage": {"total_tokens": 75}
        }
        
        mock_api_client = AsyncMock()
        mock_api_client.generate_questions_async.return_value = mock_response
        
        import time
        
        with patch('src.api_client.create_api_client', return_value=mock_api_client):
            generator = PBMCQuestionGenerator(app_config)
            
            start_time = time.time()
            results = await generator.process_directory(str(input_path))
            processing_time = time.time() - start_time
            
            # 验证处理结果
            assert results["total_papers"] == 100
            assert results["processed_papers"] >= 95  # 允许少量失败
            assert results["total_questions"] >= 285  # 至少每个文件3个问题
            
            # 性能要求：100个文件应该在合理时间内处理完成
            assert processing_time < 30, f"处理时间过长: {processing_time}秒"
            
            # 验证输出文件数量
            output_files = list(output_path.glob("*.jsonl"))
            assert len(output_files) >= 95
    
    @pytest.mark.asyncio
    async def test_mixed_content_filtering(self):
        """测试混合内容过滤"""
        import tempfile
        
        self.temp_dir = tempfile.mkdtemp()
        input_path = Path(self.temp_dir)
        output_path = input_path / "output"
        output_path.mkdir()
        
        # 创建混合相关性的内容
        test_files = {
            "relevant_1.txt": "PBMC isolation and T cell activation analysis using flow cytometry.",
            "relevant_2.txt": "Immune cell subsets in peripheral blood: B cells, T cells, and NK cells.",
            "relevant_3.txt": "Single-cell sequencing reveals gene expression in PBMC populations.",
            "irrelevant_1.txt": "Plant biology and photosynthesis mechanisms in chloroplasts.",
            "irrelevant_2.txt": "Machine learning algorithms for image recognition tasks.",
            "irrelevant_3.txt": "Historical analysis of ancient Roman architecture and culture.",
            "borderline_1.txt": "Blood samples were collected for routine clinical testing.",
            "borderline_2.txt": "Cell culture techniques for maintaining laboratory cell lines.",
            "empty.txt": "",
            "chinese_relevant.txt": "外周血单核细胞(PBMC)在免疫反应中的重要作用和机制研究。",
        }
        
        for filename, content in test_files.items():
            (input_path / filename).write_text(content, encoding='utf-8')
        
        api_config = APIProviderConfig(
            provider_type="openrouter",
            api_key="test-key",
            model_name="test-model"
        )
        
        app_config = AppConfig(
            api_provider_config=api_config,
            output_directory=str(output_path)
        )
        
        # Mock API响应
        mock_response = {
            "questions": ["相关问题1", "相关问题2"],
            "usage": {"total_tokens": 60}
        }
        
        mock_api_client = AsyncMock()
        mock_api_client.generate_questions_async.return_value = mock_response
        
        with patch('src.api_client.create_api_client', return_value=mock_api_client):
            generator = PBMCQuestionGenerator(app_config)
            results = await generator.process_directory(str(input_path))
            
            # 应该主要处理相关文件，过滤掉不相关文件
            assert results["total_papers"] == 10  # 总文件数
            # 处理的文件应该主要是相关文件（3个明确相关 + 1个中文相关，可能包含边界情况）
            assert 4 <= results["processed_papers"] <= 7
            
            # 验证只为相关文件生成了输出
            output_files = list(output_path.glob("*.jsonl"))
            relevant_outputs = [f for f in output_files if any(keyword in f.name for keyword in ["relevant", "chinese"])]
            assert len(relevant_outputs) >= 4


if __name__ == "__main__":
    pytest.main([__file__, "-v"])