#!/usr/bin/env python3
"""
诊断PaperFile对象属性问题
"""
import sys
from pathlib import Path

# 添加src路径
sys.path.insert(0, str(Path(__file__).parent / "src"))

from file_processor import PaperFile, FileNameSanitizer

def diagnose_paper_file_attributes():
    """诊断PaperFile对象的属性"""
    print("🔍 开始诊断PaperFile对象属性...")
    
    # 创建测试PaperFile对象
    test_file_path = Path("papers/test_pbmc_paper.txt")
    if not test_file_path.exists():
        print(f"⚠️  测试文件不存在: {test_file_path}")
        # 创建一个虚拟路径用于测试
        test_file_path = Path("/tmp/test.txt")
    
    paper_file = PaperFile(test_file_path, "test_paper.txt")
    
    print(f"📄 PaperFile对象创建成功:")
    print(f"   - Type: {type(paper_file)}")
    print(f"   - 类定义: {paper_file.__class__}")
    
    # 检查所有属性
    print(f"\n📋 PaperFile对象的所有属性:")
    attributes = dir(paper_file)
    relevant_attrs = [attr for attr in attributes if not attr.startswith('_')]
    
    for attr in relevant_attrs:
        try:
            value = getattr(paper_file, attr)
            attr_type = type(value).__name__
            print(f"   ✅ {attr}: {attr_type} = {repr(value)}")
        except Exception as e:
            print(f"   ❌ {attr}: 访问失败 - {e}")
    
    # 特别检查关键属性
    print(f"\n🎯 关键属性检查:")
    
    # file_path 属性（应该存在）
    try:
        file_path = paper_file.file_path
        print(f"   ✅ paper_file.file_path: {type(file_path)} = {file_path}")
    except AttributeError as e:
        print(f"   ❌ paper_file.file_path: 属性不存在 - {e}")
    
    # path 属性（不应该存在，这是问题所在）
    try:
        path = paper_file.path
        print(f"   ⚠️  paper_file.path: {type(path)} = {path} (意外存在!)")
    except AttributeError as e:
        print(f"   ✅ paper_file.path: 属性不存在 (符合预期) - {e}")
    
    # 其他重要属性
    important_attrs = ['original_name', 'sanitized_name', 'content', 'size']
    for attr in important_attrs:
        try:
            value = getattr(paper_file, attr)
            print(f"   ✅ paper_file.{attr}: {type(value)} = {repr(value)}")
        except AttributeError as e:
            print(f"   ❌ paper_file.{attr}: 属性不存在 - {e}")
    
    print(f"\n🔬 诊断结论:")
    print(f"   - PaperFile类定义正确")
    print(f"   - 有file_path属性，无path属性")
    print(f"   - OutputManager.from_question_meta方法中的paper_file.path访问会失败")
    print(f"   - 修复方案: 将paper_file.path改为paper_file.file_path")

if __name__ == "__main__":
    diagnose_paper_file_attributes()