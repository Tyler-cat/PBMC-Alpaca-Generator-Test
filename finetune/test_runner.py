#!/usr/bin/env python3
"""
测试运行脚本
提供不同的测试运行选项
"""
import os
import sys
import subprocess
from pathlib import Path


def run_command(command, description):
    """运行命令并显示结果"""
    print(f"\n{'='*60}")
    print(f"执行: {description}")
    print(f"命令: {command}")
    print('='*60)
    
    result = subprocess.run(command, shell=True, capture_output=True, text=True)
    
    if result.stdout:
        print("输出:")
        print(result.stdout)
    
    if result.stderr:
        print("错误:")
        print(result.stderr)
    
    if result.returncode != 0:
        print(f"命令执行失败，返回码: {result.returncode}")
        return False
    
    return True


def main():
    """主函数"""
    # 确保在项目根目录运行
    project_root = Path(__file__).parent
    os.chdir(project_root)
    
    # 检查依赖
    print("检查测试依赖...")
    requirements_file = project_root / "requirements.txt"
    if requirements_file.exists():
        run_command("pip install -r requirements.txt", "安装项目依赖")
    
    # 安装测试依赖
    test_deps = ["pytest", "pytest-asyncio", "pytest-mock", "pytest-cov"]
    for dep in test_deps:
        run_command(f"pip install {dep}", f"安装测试依赖: {dep}")
    
    if len(sys.argv) > 1:
        test_type = sys.argv[1]
    else:
        print("""
请选择测试类型:
1. all - 运行所有测试
2. unit - 运行单元测试
3. integration - 运行集成测试
4. performance - 运行性能测试
5. quick - 运行快速测试（排除性能测试）
6. coverage - 运行测试并生成覆盖率报告
7. verbose - 运行详细测试
        """)
        test_type = input("请输入选项 (1-7) 或测试类型: ").strip()
    
    # 测试命令映射
    commands = {
        "1": "pytest tests/ -v",
        "all": "pytest tests/ -v",
        
        "2": "pytest tests/test_core_modules.py tests/test_api_clients.py -v",
        "unit": "pytest tests/test_core_modules.py tests/test_api_clients.py -v",
        
        "3": "pytest tests/test_integration.py -v",
        "integration": "pytest tests/test_integration.py -v",
        
        "4": "pytest tests/test_performance.py -v -s",
        "performance": "pytest tests/test_performance.py -v -s",
        
        "5": "pytest tests/ -v -m 'not performance'",
        "quick": "pytest tests/ -v -m 'not performance'",
        
        "6": "pytest tests/ --cov=src --cov-report=html --cov-report=term",
        "coverage": "pytest tests/ --cov=src --cov-report=html --cov-report=term",
        
        "7": "pytest tests/ -v -s --tb=long",
        "verbose": "pytest tests/ -v -s --tb=long",
    }
    
    if test_type not in commands:
        print(f"未知的测试类型: {test_type}")
        return
    
    command = commands[test_type]
    
    # 运行测试
    success = run_command(command, f"运行{test_type}测试")
    
    if success:
        print(f"\n✅ {test_type}测试运行成功！")
        
        # 如果是覆盖率测试，显示额外信息
        if test_type in ["6", "coverage"]:
            print("\n📊 覆盖率报告已生成:")
            print("- HTML报告: htmlcov/index.html")
            print("- 终端报告: 见上方输出")
    else:
        print(f"\n❌ {test_type}测试运行失败！")
        sys.exit(1)


if __name__ == "__main__":
    main()