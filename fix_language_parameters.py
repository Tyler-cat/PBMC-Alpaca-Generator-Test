#!/usr/bin/env python3
"""
一键修复语言参数传递问题的综合脚本
运行此脚本可自动应用所有语言相关修复
"""

import sys
from pathlib import Path

# 添加当前目录到Python路径
sys.path.insert(0, str(Path(__file__).parent))

if __name__ == "__main__":
    try:
        from language_parameter_fixer import apply_language_fixes, test_language_parameter_transmission
        
        print("🌐 开始应用语言参数修复...")
        success = apply_language_fixes()
        
        if success:
            print("\n🧪 运行语言参数传递测试...")
            test_language_parameter_transmission()
            
            print("\n✅ 所有修复和测试完成！")
            print("\n📋 后续步骤:")
            print("1. 重启web应用: 停止并重新运行 python web_app.py")
            print("2. 测试前端语言选择功能")
            print("3. 检查生成的训练数据语言一致性")
            print("4. 查看日志确认语言参数正确传递")
        else:
            print("\n❌ 修复失败，请检查错误信息并手动修复")
            sys.exit(1)
            
    except ImportError as e:
        print(f"❌ 无法导入修复模块: {e}")
        print("请确保 language_parameter_fixer.py 文件存在且可访问")
        sys.exit(1)
    except Exception as e:
        print(f"❌ 修复过程中发生错误: {e}")
        sys.exit(1)
