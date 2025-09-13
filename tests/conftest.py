"""
pytest配置文件
定义测试装置和配置
"""
import pytest
import tempfile
import shutil
import asyncio
from pathlib import Path

import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.config import AppConfig, APIProviderConfig


@pytest.fixture
def temp_directory():
    """创建临时目录装置"""
    temp_dir = tempfile.mkdtemp()
    yield Path(temp_dir)
    shutil.rmtree(temp_dir, ignore_errors=True)


@pytest.fixture
def sample_papers(temp_directory):
    """创建示例论文文件装置"""
    papers = {
        "pbmc_study.txt": """
Title: PBMC Analysis in Immune Response
This study investigates peripheral blood mononuclear cells (PBMC) 
and their role in immune system activation. We analyzed T cells, 
B cells, and NK cells using flow cytometry techniques.
        """,
        "immunology_paper.txt": """
Title: T Cell Activation Mechanisms
Research on CD4+ and CD8+ T cell activation in PBMC populations.
Single-cell RNA sequencing revealed differential gene expression
patterns during immune cell activation.
        """,
        "irrelevant_paper.txt": """
Title: Plant Biology Research
This paper focuses on photosynthesis and plant cell biology,
which is not related to immune system or PBMC research.
        """
    }
    
    for filename, content in papers.items():
        (temp_directory / filename).write_text(content.strip(), encoding='utf-8')
    
    return temp_directory


@pytest.fixture
def mock_api_config():
    """创建Mock API配置装置"""
    return APIProviderConfig(
        provider_type="openrouter",
        api_key="test-api-key",
        model_name="test-model"
    )


@pytest.fixture
def mock_app_config(mock_api_config, temp_directory):
    """创建Mock应用配置装置"""
    output_dir = temp_directory / "output"
    output_dir.mkdir()
    
    return AppConfig(
        api_provider_config=mock_api_config,
        output_directory=str(output_dir),
        max_concurrent_requests=5,
        log_level="DEBUG"
    )


@pytest.fixture
def event_loop():
    """创建事件循环装置"""
    loop = asyncio.new_event_loop()
    yield loop
    loop.close()


@pytest.fixture
def mock_api_response():
    """创建Mock API响应装置"""
    return {
        "questions": [
            "什么是PBMC？",
            "PBMC在免疫反应中起什么作用？",
            "如何分离和培养PBMC？"
        ],
        "usage": {
            "total_tokens": 120
        }
    }


# 测试配置
def pytest_configure(config):
    """pytest配置"""
    config.addinivalue_line(
        "markers", "slow: marks tests as slow (deselect with '-m \"not slow\"')"
    )
    config.addinivalue_line(
        "markers", "integration: marks tests as integration tests"
    )
    config.addinivalue_line(
        "markers", "performance: marks tests as performance tests"
    )


def pytest_collection_modifyitems(config, items):
    """修改测试收集"""
    for item in items:
        # 为包含特定关键词的测试添加标记
        if "integration" in item.nodeid:
            item.add_marker(pytest.mark.integration)
        if "performance" in item.nodeid:
            item.add_marker(pytest.mark.performance)
        if "slow" in item.name or "large" in item.name:
            item.add_marker(pytest.mark.slow)


# 异步测试支持
@pytest.fixture(scope="session")
def anyio_backend():
    return "asyncio"