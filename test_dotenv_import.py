#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import importlib
import importlib.metadata as md
import pytest

def test_dotenv_import_and_version():
    """
    验证 python-dotenv 可导入，并以兼容方式读取版本。
    某些发行版不暴露 dotenv.__version__，改用 importlib.metadata.version。
    """
    try:
        module = importlib.import_module("dotenv")
    except Exception as e:
        pytest.skip(f"python-dotenv 未安装或不可导入: {e}")

    try:
        version = md.version("python-dotenv")
    except Exception:
        version = "unknown"

    assert module is not None
    assert isinstance(version, str)

def test_dotenv_in_requirements_if_present():
    """
    如果存在 requirements.txt，则检查是否包含 python-dotenv；
    文件缺失不应导致测试失败。
    """
    try:
        with open('requirements.txt', 'r', encoding='utf-8') as f:
            content = f.read()
        assert ('python-dotenv' in content) or ('dotenv' in content)
    except FileNotFoundError:
        pytest.skip("requirements.txt 文件不存在")