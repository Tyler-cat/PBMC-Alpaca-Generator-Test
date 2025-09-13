#!/usr/bin/env python
"""
PBMC问题生成器启动脚本
提供简化的启动接口和常用配置预设
"""

import sys
import subprocess
from pathlib import Path


def check_environment():
    """检查运行环境"""
    print("检查运行环境...")
    
    # 检查Python版本
    if sys.version_info < (3, 8):
        print("❌ 错误：需要Python 3.8或更高版本")
        print(f"   当前版本：{sys.version}")
        return False
    
    print(f"✅ Python版本：{sys.version.split()[0]}")
    
    # 检查依赖包
    try:
        import requests
        import pydantic
        import loguru
        import tenacity
        import rich
        import click
        import psutil
        print("✅ 依赖包检查通过")
    except ImportError as e:
        print(f"❌ 缺少依赖包：{e}")
        print("请运行：pip install -r requirements.txt")
        return False
    
    # 检查配置文件
    if not Path(".env").exists():
        print("⚠️  警告：未找到.env配置文件")
        if Path(".env.example").exists():
            print("请复制.env.example为.env并配置API密钥")
        else:
            print("请创建.env配置文件")
        return False
    
    print("✅ 配置文件存在")
    return True


def show_usage():
    """显示使用说明"""
    print("""
🧬 PBMC问题生成器
================

快速启动：
  python run.py --input papers/ --output questions/

配置预设：
  python run.py --preset high-performance --input papers/
  python run.py --preset high-quality --input papers/
  python run.py --preset economy --input papers/

更多选项请使用：
  python run.py --help
    """)


def get_preset_args(preset: str) -> list:
    """获取预设配置参数"""
    presets = {
        "high-performance": [
            "--max-concurrent", "20",
            "--api-provider", "openrouter",
            "--log-level", "INFO"
        ],
        "high-quality": [
            "--max-concurrent", "5", 
            "--api-provider", "gemini",
            "--log-level", "DEBUG",
            "--verbose"
        ],
        "economy": [
            "--max-concurrent", "10",
            "--api-provider", "openrouter",
            "--log-level", "WARNING"
        ],
        "china": [
            "--max-concurrent", "15",
            "--api-provider", "siliconflow",
            "--log-level", "INFO"
        ]
    }
    
    return presets.get(preset, [])


def main():
    """主函数"""
    import argparse
    
    parser = argparse.ArgumentParser(
        description="PBMC问题生成器启动脚本",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
配置预设说明：
  high-performance  高性能模式（20并发，OpenRouter）
  high-quality      高质量模式（5并发，Gemini，详细日志）
  economy          经济模式（10并发，免费模型）
  china            中国网络模式（15并发，SiliconFlow）

示例：
  python run.py --input ./papers --output ./questions
  python run.py --preset high-quality --input ./papers
  python run.py --check  # 检查环境
        """
    )
    
    parser.add_argument("--check", action="store_true", help="检查运行环境")
    parser.add_argument("--input", "-i", help="输入目录")
    parser.add_argument("--output", "-o", default="output", help="输出目录")
    parser.add_argument("--preset", choices=["high-performance", "high-quality", "economy", "china"], help="配置预设")
    parser.add_argument("--dry-run", action="store_true", help="干跑模式")
    parser.add_argument("--verbose", "-v", action="store_true", help="详细输出")
    
    args, unknown_args = parser.parse_known_args()
    
    # 检查环境
    if args.check:
        success = check_environment()
        sys.exit(0 if success else 1)
    
    # 显示使用说明
    if not args.input and not args.check:
        show_usage()
        return
    
    # 检查环境（如果不是仅显示帮助）
    if not check_environment():
        sys.exit(1)
    
    # 构建命令参数
    cmd_args = ["python", "-m", "src.main"]
    
    # 添加输入输出目录
    if args.input:
        cmd_args.extend(["--input-dir", args.input])
    cmd_args.extend(["--output-dir", args.output])
    
    # 添加预设配置
    if args.preset:
        preset_args = get_preset_args(args.preset)
        cmd_args.extend(preset_args)
        print(f"使用预设配置：{args.preset}")
    
    # 添加其他参数
    if args.dry_run:
        cmd_args.append("--dry-run")
    
    if args.verbose:
        cmd_args.append("--verbose")
    
    # 添加未识别的参数（直接传递给主程序）
    cmd_args.extend(unknown_args)
    
    # 显示将要执行的命令
    print(f"执行命令：{' '.join(cmd_args)}")
    print("-" * 50)
    
    # 执行主程序
    try:
        subprocess.run(cmd_args, check=True)
    except subprocess.CalledProcessError as e:
        print(f"\n程序执行失败，退出码：{e.returncode}")
        sys.exit(e.returncode)
    except KeyboardInterrupt:
        print("\n用户中断程序")
        sys.exit(130)


if __name__ == "__main__":
    main()