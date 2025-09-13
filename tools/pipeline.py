#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
一键流水线：从论文到 Alpaca 格式训练数据

功能概述
- 扫描 ./papers/*.txt，按每篇论文生成最小问题集（questions/minimal_questions.jsonl）
- 调用 tools/generate_alpaca.py 生成 Alpaca 输出与 summary/errors
- 结束后打印摘要、Alpaca 末尾若干行以及错误文件头部（如有）

语言控制
- 仅影响叙述性模板文本；证据原文保持论文语言不变
- CLI --lang 选项与环境变量 ALPACA_LANG（环境变量优先）

用法示例
- python tools/pipeline.py --lang zh --force --regen-questions --tail 2
- python tools/pipeline.py --lang en --tail 5
- ALPACA_LANG=bi python tools/pipeline.py --force
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import re
import unicodedata
from pathlib import Path
from typing import Dict, List, Tuple, Optional
import subprocess
from difflib import SequenceMatcher
import asyncio


# 目录与文件常量
ROOT_DIR = Path(__file__).resolve().parents[1]
# 为了能够直接导入仓库内的 src.* 模块（例如 src.config、src.api_client），
# 将仓库根目录加入 sys.path（使用仓库根目录的 .env）
# 这样在直接运行 tools/pipeline.py 时不会出现 "No module named 'src'" 错误。
sys.path.insert(0, str(ROOT_DIR))

from src.config import load_config
from src.main import PBMCQuestionGenerator
from tools.generate_alpaca import convert_questions_to_alpaca, merge_and_convert_to_alpaca

TOOLS_DIR = ROOT_DIR / "tools"
PAPERS_DIR = ROOT_DIR / "papers"
QUESTIONS_DIR = ROOT_DIR / "questions"
MIN_QUESTIONS = QUESTIONS_DIR / "minimal_questions.jsonl"

# 训练数据与校验文件位置的可能约定（尽量与 generate_alpaca.py 默认保持一致）
TRAINING_DIR = ROOT_DIR / "TRANING_DATA"
DEFAULT_ALPACA_OUTPUT = None  # 留空，运行后动态探测最新的 *.jsonl
SUMMARY_JSON = ROOT_DIR / "test_output" / "summary.json"
ERRORS_JSONL = ROOT_DIR / "test_output" / "errors.jsonl"


def _read_lines_tail(path: Path, n: int) -> List[str]:
    """读取文件末尾 n 行，若文件不存在或为空返回空列表。UTF-8 无 BOM 兼容。"""
    if not path.exists() or n <= 0:
        return []
    try:
        # 小文件直接读；训练数据通常可承受
        with path.open("r", encoding="utf-8") as f:
            lines = f.readlines()
        return [l.rstrip("\n") for l in lines[-n:]]
    except UnicodeDecodeError:
        # 兜底尝试不指定编码
        with path.open("r", errors="ignore") as f:
            lines = f.readlines()
        return [l.rstrip("\n") for l in lines[-n:]]
    except Exception:
        return []


def _read_head(path: Path, n: int) -> List[str]:
    """读取文件头部 n 行。"""
    if not path.exists() or n <= 0:
        return []
    try:
        out: List[str] = []
        with path.open("r", encoding="utf-8") as f:
            for i, line in enumerate(f):
                if i >= n:
                    break
                out.append(line.rstrip("\n"))
        return out
    except UnicodeDecodeError:
        out = []
        with path.open("r", errors="ignore") as f:
            for i, line in enumerate(f):
                if i >= n:
                    break
                out.append(line.rstrip("\n"))
        return out
    except Exception:
        return []


def _ensure_questions_dir() -> None:
    QUESTIONS_DIR.mkdir(parents=True, exist_ok=True)


def _list_papers(papers_dir: Path) -> List[Path]:
    return sorted(papers_dir.glob("*.txt"))


# ===== (所有桩代码与旧逻辑已移除) =====

async def main() -> None:
    """
    执行完整的端到端流水线：
    1. 加载配置
    2. 初始化 PBMCQuestionGenerator
    3. 处理 ./papers 目录中的所有论文
    4. 打印摘要
    """
    # 尝试将 stdout/stderr 设置为 UTF-8 输出
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        try:
            import io
            sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace", line_buffering=True)
            sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", errors="replace", line_buffering=True)
        except Exception:
            pass
            
    args = _parse_args()
    
    print("[pipeline] 正在加载配置...")
    config = load_config()

    # 从命令行参数覆盖 force 选项
    # 这允许 `python tools/pipeline.py --force` 生效
    if args.force:
        print("[pipeline] 检测到 --force 标志，强制重新生成。")
        config.force_regenerate = True
        
    generator = PBMCQuestionGenerator(
        config=config,
        think_lang=args.think_lang,
        output_lang=args.output_lang
    )

    try:
        print("[pipeline] 正在初始化生成器...")
        await generator.initialize()
        
        print(f"[pipeline] 正在处理目录: {PAPERS_DIR}")
        results = await generator.process_papers(input_directory=str(PAPERS_DIR))
        
        print("\n" + "="*80)
        print("====== 生成流程完成 ======")
        print("="*80 + "\n")

        generator.print_summary(results)

        # 在生成问题后，为每个生成的问题文件调用 Alpaca 转换脚本
        if generator.generated_question_files:
            print("\n" + "="*80)
            print("====== 开始执行 Alpaca 数据转换 ======")
            print("="*80 + "\n")
            
            force_regen = config.force_regenerate
            # 优先使用命令行参数，然后环境变量，最后默认值
            lang = args.output_lang or os.environ.get("ALPACA_LANG", "en").strip().lower() or "en"
            
            # 语言代码标准化：处理 zh-CN, zh-TW 等 -> zh
            if lang.startswith("zh"):
                lang = "zh"
            elif lang.startswith("en"):
                lang = "en"
            
            # 确保语言代码有效
            if lang not in ("zh", "en", "bi"):
                lang = "en"
            
            loop = asyncio.get_running_loop()

            # 根据 --merge-output 决定是合并处理还是分文件处理
            if args.merge_output:
                print("\n[pipeline] --merge-output 已启用，将合并处理所有问题文件...")
                q_files = generator.generated_question_files
                try:
                    await loop.run_in_executor(
                        None,
                        merge_and_convert_to_alpaca,
                        q_files,
                        force_regen,
                        lang
                    )
                except Exception as alpaca_err:
                    print(f"\n[pipeline] 合并转换 Alpaca 数据时发生错误: {alpaca_err}", file=sys.stderr)
            else:
                print("\n[pipeline] --merge-output 未启用，将为每个问题文件生成单独的 Alpaca 输出。")
                for question_file in generator.generated_question_files:
                    print(f"[pipeline] 正在转换文件: {question_file}")
                    try:
                        await loop.run_in_executor(
                            None,
                            convert_questions_to_alpaca,
                            question_file,
                            force_regen,
                            lang
                        )
                    except Exception as alpaca_err:
                        print(f"\n[pipeline] 转换文件 {question_file} 时发生错误: {alpaca_err}", file=sys.stderr)

            print("\n[pipeline] 所有 Alpaca 数据转换任务已提交。")
        else:
            print("\n[pipeline] 未找到任何生成的问题文件，跳过 Alpaca 转换步骤。")

    except Exception as e:
        print(f"\n[pipeline] 发生未处理的异常: {e}", file=sys.stderr)
        import traceback
        traceback.print_exc()
    finally:
        print("\n[pipeline] 正在清理资源...")
        await generator.cleanup()
        print("[pipeline] 清理完成。")

def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="从论文到 Alpaca 数据的一键流水线")
    # --force 标志现在直接控制 config.force_regenerate
    parser.add_argument("--force", action="store_true", help="强制覆盖现有输出，重新生成所有问题。")
    # 语言控制参数
    parser.add_argument("--think-lang", type=str, default="en", help="控制 <think> 标签内思考过程的语言。")
    parser.add_argument("--output-lang", type=str, default="en", help="控制最终答案输出的语言。")
    parser.add_argument('--merge-output', action='store_true', help='将所有 Alpaca 输出合并到一个文件中。')

    # 旧的、已弃用的参数
    parser.add_argument("--lang", choices=["zh", "en", "bi"], default="zh", help="（已弃用，请使用 --think-lang 和 --output-lang）")
    parser.add_argument("--tail", type=int, default=2, help="（已弃用）")
    return parser.parse_args()


if __name__ == "__main__":
    # 使用 asyncio.run() 来启动异步的 main 函数
    asyncio.run(main())