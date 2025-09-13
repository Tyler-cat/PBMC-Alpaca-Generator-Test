#!/usr/bin/env python3
"""
快速测试Web应用的启动和基本功能
"""
import sys
import os

def test_imports():
    """测试关键模块导入"""
    print("🧪 测试模块导入...")
    
    try:
        import flask
        print("✅ Flask导入成功")
    except ImportError as e:
        print(f"❌ Flask导入失败: {e}")
        return False
    
    try:
        import flask_socketio
        print("✅ Flask-SocketIO导入成功")
    except ImportError as e:
        print(f"❌ Flask-SocketIO导入失败: {e}")
        return False
    
    try:
        from web_integration import web_integration
        print("✅ Web集成模块导入成功")
    except ImportError as e:
        print(f"❌ Web集成模块导入失败: {e}")
        return False
    
    return True

def test_directories():
    """测试目录创建"""
    print("🧪 测试目录结构...")
    
    required_dirs = ['web_temp', 'web_output', 'web', 'src']
    for dir_name in required_dirs:
        if os.path.exists(dir_name):
            print(f"✅ 目录存在: {dir_name}")
        else:
            print(f"❌ 目录不存在: {dir_name}")
            return False
    
    return True

def test_config():
    """测试配置文件"""
    print("🧪 测试配置...")
    
    if os.path.exists('.env'):
        print("✅ .env配置文件存在")
        return True
    elif os.path.exists('.env.example'):
        print("⚠️ .env不存在，但有.env.example模板")
        return True
    else:
        print("❌ 配置文件不存在")
        return False

def main():
    print("=" * 50)
    print("🧬 PBMC Web应用 - 快速诊断")
    print("=" * 50)
    
    all_passed = True
    
    all_passed &= test_directories()
    print()
    all_passed &= test_config()
    print()
    all_passed &= test_imports()
    print()
    
    if all_passed:
        print("🎉 所有测试通过！Web应用应该可以正常启动。")
        print("💡 运行建议:")
        print("   - 使用 start_web.bat 启动应用")
        print("   - 或者直接运行 python web_app.py")
        return 0
    else:
        print("❌ 部分测试失败，请检查上述错误信息。")
        return 1

if __name__ == '__main__':
    sys.exit(main())