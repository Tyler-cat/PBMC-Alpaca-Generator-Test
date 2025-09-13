from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, List, Optional, Tuple

from .file_utils import FileNameSanitizer


@dataclass
class PaperFile:
    """简单的论文文件描述，用于保持与 output_manager 等模块的接口兼容"""
    path: Path
    name: str
    original_name: str
    sanitized_name: str

    @property
    def stem(self) -> str:
        return self.path.stem


class FileProcessor:
    """
    最小可用 FileProcessor，满足 independent_test 的基本扫描与输出契约。
    - 支持无参构造，默认输入目录 questions，输出目录 TRANING_DATA
    - 扫描输入目录中的文件（默认 *.jsonl 与 *.txt 均可），返回规范化后的文件名与路径
    - 提供简单的写出方法，确保输出目录存在
    """

    def __init__(
        self,
        input_folder: str | Path = "questions",
        output_folder: str | Path = "TRANING_DATA",
        patterns: Optional[Iterable[str]] = None,
        max_name_length: int = 255,
        think_lang: str = 'en',
        output_lang: str = 'zh-CN',
    ) -> None:
        self.input_folder = Path(input_folder)
        self.output_folder = Path(output_folder)
        self.input_folder.mkdir(parents=True, exist_ok=True)
        self.output_folder.mkdir(parents=True, exist_ok=True)

        # 默认扫描 patterns：jsonl 与 txt
        self.patterns = list(patterns) if patterns else ["*.jsonl", "*.txt"]
        self.name_sanitizer = FileNameSanitizer(max_length=max_name_length)
        self.think_lang = think_lang
        self.output_lang = output_lang

    def scan(self) -> List[Path]:
        """
        扫描输入目录，返回匹配到的文件列表（绝对/相对路径均可，这里返回相对工程根的 Path）
        """
        files: List[Path] = []
        for pattern in self.patterns:
            files.extend(sorted(self.input_folder.glob(pattern)))
        return files

    def iter_with_sanitized(self) -> Iterable[Tuple[str, Path]]:
        """
        迭代输入目录文件，返回 (清洗后的文件名, 原始路径)
        - 清洗只针对文件名，不改变磁盘上的真实文件名
        """
        for p in self.scan():
            sanitized = self.name_sanitizer.sanitize(p.name)
            yield sanitized, p

    def ensure_output_subdir(self, name: str) -> Path:
        """
        在输出目录下创建子目录（清洗后的名称），并返回该路径
        """
        safe_name = self.name_sanitizer.sanitize(name) or "untitled"
        subdir = self.output_folder / safe_name
        subdir.mkdir(parents=True, exist_ok=True)
        return subdir

    def write_text(self, relative_path: str, content: str, encoding: str = "utf-8") -> Path:
        """
        写文本文件到输出目录，确保中间目录存在，返回最终路径
        """
        # 拆分出目录与文件名，均做清洗
        rel = Path(relative_path)
        parts = [self.name_sanitizer.sanitize(part) for part in rel.parts]
        safe_rel = Path(*parts)
        out_path = self.output_folder / safe_rel
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(content, encoding=encoding)
        return out_path