import json
from pathlib import Path
import pytest

# 模块级跳过，原因：历史编码损坏（GBK/UTF-8 混用）导致字符串常量解析失败
pytest.skip("暂时跳过：tests/test_errors_schema.py 文件历史编码损坏，待UTF-8重写恢复", allow_module_level=True)
