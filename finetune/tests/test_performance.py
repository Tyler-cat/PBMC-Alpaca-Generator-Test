"""
性能基准测试
测试系统在各种负载下的性能表现
"""
import pytest
import asyncio
import time
import psutil
import tempfile
import json
import statistics
from pathlib import Path
from unittest.mock import AsyncMock, patch
from concurrent.futures import ThreadPoolExecutor

import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.main import PBMCQuestionGenerator
from src.config import AppConfig, APIProviderConfig
from src.file_processor import FileProcessor
from src.task_manager import TaskManager, ConcurrencyManager
from src.question_validator import QuestionValidator


class TestPerformanceBenchmarks:
    """性能基准测试"""
    
    def setup_method(self):
        """测试初始化"""
        self.temp_dirs = []
    
    def teardown_method(self):
        """清理测试环境"""
        import shutil
        for temp_dir in self.temp_dirs:
            shutil.rmtree(temp_dir, ignore_errors=True)
    
    def create_test_dataset(self, num_files: int, file_size: str = "small"):
        """创建测试数据集"""
        import tempfile
        
        temp_dir = tempfile.mkdtemp()
        self.temp_dirs.append(temp_dir)
        input_path = Path(temp_dir)
        
        # 不同大小的文件模板
        templates = {
            "small": "PBMC analysis study {i}: T cell activation patterns in immune response.",
            "medium": """
Title: PBMC Research Study {i}

Abstract: This comprehensive study examines peripheral blood mononuclear cells (PBMC) 
isolated from healthy donors. We investigated T cell activation, B cell function, 
and NK cell cytotoxicity using advanced flow cytometry techniques. The research 
focuses on understanding immune cell interactions and their role in adaptive immunity.

Methods: PBMC were isolated using Ficoll-Paque density gradient centrifugation. 
Cell viability was assessed and cells were cultured under various stimulation conditions. 
Flow cytometry analysis included markers for T cell subsets (CD3, CD4, CD8), 
B cells (CD19, CD20), and activation markers (CD25, CD69).

Results: Our findings demonstrate significant activation of CD4+ T cells upon stimulation 
with anti-CD3/CD28 antibodies. B cells showed enhanced proliferation and antibody production. 
NK cells exhibited increased perforin and granzyme expression indicating enhanced cytotoxic capacity.

Conclusion: This study provides valuable insights into PBMC functionality and immune 
cell cooperation in healthy individuals, establishing baseline parameters for future 
clinical studies involving immune disorders.
            """,
            "large": """
Title: Comprehensive Analysis of Peripheral Blood Mononuclear Cells in Immune Function Study {i}

Abstract: 
Peripheral blood mononuclear cells (PBMC) represent a heterogeneous population of immune cells 
that play critical roles in both innate and adaptive immunity. This extensive research project 
aims to characterize the functional properties of various PBMC subsets including T lymphocytes, 
B lymphocytes, natural killer (NK) cells, monocytes, and dendritic cells. Through comprehensive 
multi-parameter flow cytometry analysis, single-cell RNA sequencing (scRNA-seq), and functional 
assays, we have established detailed phenotypic and functional profiles of these cell populations.

Introduction:
The immune system relies on complex interactions between different cell types to mount effective 
responses against pathogens while maintaining tolerance to self-antigens. PBMC represent the 
circulating arm of the immune system and serve as accessible biomarkers for immune status. 
Understanding the baseline characteristics of PBMC populations is essential for clinical 
immunology and vaccine development.

Methods:
Sample Collection: Blood samples were collected from 100 healthy donors (age 18-65) following 
institutional review board approval. PBMC were isolated using Ficoll-Paque PLUS density gradient 
centrifugation within 2 hours of blood draw. Cell viability was assessed using trypan blue 
exclusion and flow cytometry-based viability assays.

Flow Cytometry: Comprehensive immunophenotyping was performed using 20-color flow cytometry panels. 
Antibodies targeting surface markers (CD3, CD4, CD8, CD19, CD56, CD14, HLA-DR) and intracellular 
markers (IFN-γ, IL-4, IL-17, perforin, granzyme B) were utilized. Data acquisition was performed 
on BD Symphony A5 cytometer with analysis using FlowJo software.

Single-cell RNA Sequencing: scRNA-seq was performed using 10X Genomics Chromium platform. 
Libraries were sequenced on Illumina NovaSeq 6000. Data processing included quality control, 
normalization, dimensional reduction, and clustering analysis using Seurat package in R.

Functional Assays: T cell proliferation was assessed using CFSE dilution assays. Cytokine 
production was measured by ELISA and cytometric bead arrays. NK cell cytotoxicity was evaluated 
using chromium-51 release assays against K562 target cells.

Results:
Cell Population Distribution: Flow cytometry analysis revealed typical PBMC composition with 
T cells (60-80%), B cells (5-15%), NK cells (5-20%), and monocytes (10-20%). CD4:CD8 ratios 
averaged 2:1 across all donors. Memory T cell subsets showed expected age-related changes.

Activation Markers: Baseline expression of activation markers was low in unstimulated cells. 
Upon stimulation with PHA or anti-CD3/CD28, T cells showed rapid upregulation of CD25, CD69, 
and CD71. Peak activation occurred at 48-72 hours post-stimulation.

Gene Expression Profiles: scRNA-seq identified 15 distinct cell clusters including naive and 
memory T cell subsets, plasma cells, NK cell subsets, and monocyte populations. Differential 
gene expression analysis revealed cluster-specific transcriptional signatures.

Functional Capacity: T cells demonstrated robust proliferative responses to mitogens and 
antigens. Th1, Th2, and Th17 cytokine production patterns were donor-dependent but showed 
consistent polarization upon appropriate stimulation. NK cells exhibited strong cytolytic 
activity against malignant target cells.

Discussion:
Our comprehensive analysis provides detailed baseline characterization of PBMC populations 
in healthy individuals. These data serve as reference standards for clinical studies and 
highlight the remarkable diversity within circulating immune cells. Age-related changes 
in memory T cell populations align with previous immunosenescence studies.

The integration of flow cytometry, scRNA-seq, and functional assays provides multi-dimensional 
insights into immune cell biology. This approach can be applied to disease states to identify 
immunological biomarkers and therapeutic targets.

Conclusion:
This study establishes comprehensive baseline parameters for PBMC populations in healthy donors. 
The multi-modal analysis approach demonstrated here can be applied to understand immune 
dysfunction in various disease states and to monitor therapeutic interventions. Future studies 
will extend these analyses to patient populations with autoimmune diseases, cancer, and 
infectious diseases to identify disease-specific immune signatures.

Keywords: PBMC, flow cytometry, scRNA-seq, T cells, B cells, NK cells, immunophenotyping
            """
        }
        
        template = templates.get(file_size, templates["small"])
        
        # 创建指定数量的文件
        for i in range(num_files):
            filename = f"paper_{i:04d}.txt"
            content = template.format(i=i)
            (input_path / filename).write_text(content, encoding='utf-8')
        
        return input_path
    
    @pytest.mark.asyncio
    async def test_file_processing_performance(self):
        """测试文件处理性能"""
        # 测试不同规模的文件处理
        test_cases = [
            (10, "small"),
            (50, "small"),
            (100, "small"),
            (10, "medium"),
            (10, "large")
        ]
        
        processor = FileProcessor()
        results = {}
        
        for num_files, file_size in test_cases:
            input_dir = self.create_test_dataset(num_files, file_size)
            
            # 测量扫描性能
            start_time = time.time()
            papers = await processor.scan_directory(str(input_dir))
            scan_time = time.time() - start_time
            
            # 测量读取性能
            start_time = time.time()
            read_tasks = [processor.read_file_async(str(p.file_path)) for p in papers[:min(10, len(papers))]]
            contents = await asyncio.gather(*read_tasks)
            read_time = time.time() - start_time
            
            results[f"{num_files}_{file_size}"] = {
                "scan_time": scan_time,
                "read_time": read_time,
                "files_found": len(papers),
                "avg_scan_per_file": scan_time / num_files,
                "avg_read_per_file": read_time / min(10, len(papers)) if len(papers) > 0 else 0
            }
        
        # 性能基准检查
        assert results["10_small"]["scan_time"] < 0.5  # 10个小文件扫描应该<0.5秒
        assert results["100_small"]["scan_time"] < 2.0  # 100个小文件扫描应该<2秒
        assert results["10_medium"]["avg_read_per_file"] < 0.1  # 平均每个中等文件读取<0.1秒
        
        # 验证扩展性
        assert results["50_small"]["avg_scan_per_file"] <= results["10_small"]["avg_scan_per_file"] * 1.5
        
        print("\n文件处理性能结果:")
        for case, metrics in results.items():
            print(f"{case}: 扫描={metrics['scan_time']:.3f}s, 读取={metrics['read_time']:.3f}s")
    
    @pytest.mark.asyncio
    async def test_concurrent_processing_scalability(self):
        """测试并发处理的扩展性"""
        input_dir = self.create_test_dataset(20, "medium")
        
        # 测试不同并发级别的性能
        concurrency_levels = [1, 2, 5, 10, 15]
        performance_data = {}
        
        for max_concurrent in concurrency_levels:
            api_config = APIProviderConfig(
                provider_type="openrouter",
                api_key="test-key",
                model_name="test-model"
            )
            
            app_config = AppConfig(
                api_provider_config=api_config,
                output_directory=str(input_dir / "output"),
                max_concurrent_requests=max_concurrent
            )
            
            # Mock API响应（固定延迟模拟）
            async def mock_api_call(*args, **kwargs):
                await asyncio.sleep(0.1)  # 模拟100ms API调用
                return {
                    "questions": ["问题1", "问题2"],
                    "usage": {"total_tokens": 50}
                }
            
            mock_api_client = AsyncMock()
            mock_api_client.generate_questions_async.side_effect = mock_api_call
            
            with patch('src.api_client.create_api_client', return_value=mock_api_client):
                generator = PBMCQuestionGenerator(app_config)
                
                start_time = time.time()
                results = await generator.process_directory(str(input_dir))
                processing_time = time.time() - start_time
                
                performance_data[max_concurrent] = {
                    "processing_time": processing_time,
                    "throughput": results["processed_papers"] / processing_time,
                    "processed_papers": results["processed_papers"]
                }
        
        print("\n并发处理扩展性结果:")
        for level, data in performance_data.items():
            print(f"并发度{level}: {data['processing_time']:.2f}s, 吞吐量{data['throughput']:.2f}papers/s")
        
        # 验证并发性能提升
        assert performance_data[5]["throughput"] > performance_data[1]["throughput"] * 2
        assert performance_data[10]["throughput"] > performance_data[5]["throughput"]
    
    @pytest.mark.asyncio
    async def test_memory_usage_under_load(self):
        """测试高负载下的内存使用"""
        import gc
        
        process = psutil.Process()
        initial_memory = process.memory_info().rss
        
        # 创建大量文件
        input_dir = self.create_test_dataset(200, "medium")
        
        api_config = APIProviderConfig(
            provider_type="openrouter",
            api_key="test-key",
            model_name="test-model"
        )
        
        app_config = AppConfig(
            api_provider_config=api_config,
            output_directory=str(input_dir / "output"),
            max_concurrent_requests=20
        )
        
        # Mock API响应
        mock_response = {
            "questions": ["问题1", "问题2", "问题3"],
            "usage": {"total_tokens": 75}
        }
        
        mock_api_client = AsyncMock()
        mock_api_client.generate_questions_async.return_value = mock_response
        
        memory_samples = []
        
        async def memory_monitor():
            """内存监控协程"""
            while True:
                current_memory = process.memory_info().rss
                memory_samples.append(current_memory)
                await asyncio.sleep(0.5)
        
        with patch('src.api_client.create_api_client', return_value=mock_api_client):
            generator = PBMCQuestionGenerator(app_config)
            
            # 启动内存监控
            monitor_task = asyncio.create_task(memory_monitor())
            
            try:
                # 执行处理
                results = await generator.process_directory(str(input_dir))
            finally:
                monitor_task.cancel()
        
        final_memory = process.memory_info().rss
        peak_memory = max(memory_samples) if memory_samples else final_memory
        
        memory_increase = peak_memory - initial_memory
        memory_per_file = memory_increase / results["processed_papers"] if results["processed_papers"] > 0 else 0
        
        print(f"\n内存使用分析:")
        print(f"初始内存: {initial_memory / 1024 / 1024:.1f} MB")
        print(f"峰值内存: {peak_memory / 1024 / 1024:.1f} MB")
        print(f"最终内存: {final_memory / 1024 / 1024:.1f} MB")
        print(f"内存增长: {memory_increase / 1024 / 1024:.1f} MB")
        print(f"每文件内存: {memory_per_file / 1024:.1f} KB")
        
        # 内存使用应该合理
        assert memory_increase < 500 * 1024 * 1024  # 不应该超过500MB
        assert memory_per_file < 1024 * 1024  # 每个文件不应该超过1MB内存
        
        # 强制垃圾回收后检查内存释放
        gc.collect()
        await asyncio.sleep(1)
        gc_memory = process.memory_info().rss
        memory_released = final_memory - gc_memory
        
        print(f"GC后内存: {gc_memory / 1024 / 1024:.1f} MB")
        print(f"释放内存: {memory_released / 1024 / 1024:.1f} MB")
    
    @pytest.mark.asyncio
    async def test_question_validation_performance(self):
        """测试问题验证性能"""
        validator = QuestionValidator()
        
        # 创建大量测试问题
        test_questions = []
        question_templates = [
            "什么是{topic}？",
            "{topic}在免疫反应中的作用是什么？",
            "如何检测{topic}的功能？",
            "{topic}与其他免疫细胞的相互作用机制是什么？",
            "{topic}在疾病发生过程中如何变化？"
        ]
        
        topics = ["PBMC", "T细胞", "B细胞", "NK细胞", "单核细胞", "树突细胞", "细胞因子", "抗体", "免疫反应", "炎症因子"]
        
        for i in range(1000):
            template = question_templates[i % len(question_templates)]
            topic = topics[i % len(topics)]
            question = template.format(topic=topic)
            test_questions.append(question)
        
        # 添加一些重复问题测试去重性能
        test_questions.extend(test_questions[:100])
        
        # 添加一些低质量问题
        test_questions.extend(["短", "这是什么", "a" * 500])  # 太短、太模糊、太长
        
        start_time = time.time()
        validated_questions = await validator.validate_questions(test_questions)
        validation_time = time.time() - start_time
        
        print(f"\n问题验证性能:")
        print(f"原始问题数: {len(test_questions)}")
        print(f"验证后问题数: {len(validated_questions)}")
        print(f"验证时间: {validation_time:.2f}s")
        print(f"处理速度: {len(test_questions) / validation_time:.0f} 问题/秒")
        
        # 性能要求
        assert validation_time < 10.0  # 1000+问题应该在10秒内完成验证
        assert len(test_questions) / validation_time > 100  # 处理速度应该>100问题/秒
        
        # 验证去重效果
        question_texts = [q["question"] for q in validated_questions]
        unique_questions = set(question_texts)
        assert len(unique_questions) == len(question_texts)  # 应该没有重复
    
    @pytest.mark.asyncio
    async def test_api_error_recovery_performance(self):
        """测试API错误恢复性能"""
        input_dir = self.create_test_dataset(20, "small")
        
        api_config = APIProviderConfig(
            provider_type="openrouter",
            api_key="test-key",
            model_name="test-model"
        )
        
        app_config = AppConfig(
            api_provider_config=api_config,
            output_directory=str(input_dir / "output"),
            max_concurrent_requests=5,
            max_retries=3
        )
        
        # 模拟不稳定的API（50%失败率）
        call_count = 0
        
        async def unstable_api(*args, **kwargs):
            nonlocal call_count
            call_count += 1
            
            if call_count % 2 == 0:  # 50%失败
                from src.api_client import APIError
                raise APIError("Simulated API failure", status_code=500)
            
            await asyncio.sleep(0.1)  # 模拟网络延迟
            return {
                "questions": ["恢复后的问题1", "恢复后的问题2"],
                "usage": {"total_tokens": 60}
            }
        
        mock_api_client = AsyncMock()
        mock_api_client.generate_questions_async.side_effect = unstable_api
        
        with patch('src.api_client.create_api_client', return_value=mock_api_client):
            generator = PBMCQuestionGenerator(app_config)
            
            start_time = time.time()
            results = await generator.process_directory(str(input_dir))
            recovery_time = time.time() - start_time
            
            print(f"\nAPI错误恢复性能:")
            print(f"处理时间: {recovery_time:.2f}s")
            print(f"成功处理: {results['processed_papers']}")
            print(f"API调用次数: {call_count}")
            print(f"重试效率: {results['processed_papers'] / call_count * 100:.1f}%")
            
            # 验证错误恢复
            assert results["processed_papers"] > 10  # 至少处理了一半文件
            assert recovery_time < 30  # 重试机制下也应该在合理时间内完成
    
    def test_concurrent_task_manager_performance(self):
        """测试并发任务管理器性能"""
        from src.task_manager import ConcurrencyManager
        
        async def benchmark_concurrency():
            manager = ConcurrencyManager(max_concurrent=10)
            
            # 创建大量任务
            async def dummy_task(task_id: int):
                await asyncio.sleep(0.01)  # 模拟短时间任务
                return task_id
            
            tasks = [manager.run_with_semaphore(dummy_task(i)) for i in range(100)]
            
            start_time = time.time()
            results = await asyncio.gather(*tasks)
            completion_time = time.time() - start_time
            
            return len(results), completion_time
        
        # 运行基准测试
        num_completed, time_taken = asyncio.run(benchmark_concurrency())
        
        print(f"\n并发任务管理器性能:")
        print(f"完成任务数: {num_completed}")
        print(f"总耗时: {time_taken:.2f}s")
        print(f"任务吞吐量: {num_completed / time_taken:.0f} 任务/秒")
        
        # 性能验证
        assert num_completed == 100
        assert time_taken < 2.0  # 100个0.01s任务在10并发下应该约0.1s，留足够余量
        assert num_completed / time_taken > 50  # 吞吐量应该>50任务/秒


class TestPerformanceRegression:
    """性能回归测试"""
    
    def setup_method(self):
        self.temp_dirs = []
    
    def teardown_method(self):
        import shutil
        for temp_dir in self.temp_dirs:
            shutil.rmtree(temp_dir, ignore_errors=True)
    
    @pytest.mark.asyncio
    async def test_performance_baselines(self):
        """建立性能基准线"""
        import tempfile
        
        temp_dir = tempfile.mkdtemp()
        self.temp_dirs.append(temp_dir)
        input_path = Path(temp_dir)
        
        # 创建标准测试集
        for i in range(50):
            content = f"PBMC study {i}: Analysis of T cell activation and immune response in peripheral blood samples using flow cytometry and molecular techniques."
            (input_path / f"standard_paper_{i:02d}.txt").write_text(content, encoding='utf-8')
        
        # 配置标准测试环境
        api_config = APIProviderConfig(
            provider_type="openrouter",
            api_key="test-key",
            model_name="test-model"
        )
        
        app_config = AppConfig(
            api_provider_config=api_config,
            output_directory=str(input_path / "output"),
            max_concurrent_requests=10
        )
        
        # Mock API响应
        mock_response = {
            "questions": ["基准问题1", "基准问题2", "基准问题3"],
            "usage": {"total_tokens": 80}
        }
        
        mock_api_client = AsyncMock()
        mock_api_client.generate_questions_async.return_value = mock_response
        
        # 执行多次测试获取稳定结果
        execution_times = []
        memory_usage = []
        
        for run in range(5):
            process = psutil.Process()
            initial_memory = process.memory_info().rss
            
            with patch('src.api_client.create_api_client', return_value=mock_api_client):
                generator = PBMCQuestionGenerator(app_config)
                
                start_time = time.time()
                results = await generator.process_directory(str(input_path))
                execution_time = time.time() - start_time
                
                final_memory = process.memory_info().rss
                
                execution_times.append(execution_time)
                memory_usage.append(final_memory - initial_memory)
        
        # 计算基准指标
        avg_execution_time = statistics.mean(execution_times)
        std_execution_time = statistics.stdev(execution_times)
        avg_memory_usage = statistics.mean(memory_usage)
        
        # 性能基准
        performance_baseline = {
            "avg_execution_time": avg_execution_time,
            "std_execution_time": std_execution_time,
            "avg_memory_usage": avg_memory_usage,
            "files_processed": 50,
            "questions_generated": results["total_questions"]
        }
        
        print("\n性能基准线:")
        print(f"平均执行时间: {avg_execution_time:.2f}s ± {std_execution_time:.2f}s")
        print(f"平均内存使用: {avg_memory_usage / 1024 / 1024:.1f} MB")
        print(f"处理文件数: {performance_baseline['files_processed']}")
        print(f"生成问题数: {performance_baseline['questions_generated']}")
        
        # 基准验证
        assert avg_execution_time < 10.0  # 50个文件应该在10秒内处理完成
        assert avg_memory_usage < 100 * 1024 * 1024  # 内存使用不应该超过100MB
        assert std_execution_time / avg_execution_time < 0.2  # 执行时间变异系数<20%
    
    def test_resource_cleanup_efficiency(self):
        """测试资源清理效率"""
        import gc
        
        process = psutil.Process()
        initial_memory = process.memory_info().rss
        initial_fds = process.num_fds() if hasattr(process, 'num_fds') else 0
        
        async def resource_test():
            # 创建临时资源
            temp_data = []
            for i in range(1000):
                temp_data.append({
                    "question": f"测试问题 {i}",
                    "metadata": {"score": 0.8, "keywords": ["test"]},
                    "large_data": "x" * 1000  # 模拟大数据
                })
            
            # 模拟处理过程
            await asyncio.sleep(0.1)
            
            # 清理资源
            temp_data.clear()
            gc.collect()
        
        # 运行资源测试
        asyncio.run(resource_test())
        
        # 强制垃圾回收
        gc.collect()
        time.sleep(0.1)
        
        final_memory = process.memory_info().rss
        final_fds = process.num_fds() if hasattr(process, 'num_fds') else 0
        
        memory_diff = final_memory - initial_memory
        fd_diff = final_fds - initial_fds
        
        print(f"\n资源清理效率:")
        print(f"内存变化: {memory_diff / 1024:.1f} KB")
        print(f"文件描述符变化: {fd_diff}")
        
        # 资源泄漏检查
        assert abs(memory_diff) < 10 * 1024 * 1024  # 内存变化应该<10MB
        assert abs(fd_diff) <= 2  # 文件描述符应该基本没有变化


if __name__ == "__main__":
    pytest.main([__file__, "-v", "-s"])