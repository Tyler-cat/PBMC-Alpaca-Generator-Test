#!/usr/bin/env python3
"""
启动PBMC医学论文训练数据生成器Web应用的脚本
"""

import sys
import os
import logging
import warnings
from pathlib import Path

# 抑制Werkzeug开发服务器警告 - 使用更安全的方法
warnings.filterwarnings('ignore', message='.*development server.*')
logging.getLogger('werkzeug').setLevel(logging.ERROR)

# 添加项目根目录到Python路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

# 检测是否在虚拟环境中
def is_venv():
    """检测是否在虚拟环境中运行"""
    return hasattr(sys, 'real_prefix') or (hasattr(sys, 'base_prefix') and sys.base_prefix != sys.prefix)

# 检查并安装依赖
def check_dependencies():
    """检查Web应用所需的依赖"""
    required_packages = {
        'flask': 'Flask',
        'flask_socketio': 'Flask-SocketIO', 
        'flask_cors': 'Flask-CORS',
        'werkzeug': 'Werkzeug'
    }
    
    missing_packages = []
    available_packages = []
    
    for import_name, package_name in required_packages.items():
        try:
            __import__(import_name)
            available_packages.append(package_name)
        except ImportError:
            missing_packages.append(package_name)
    
    print(f"✅ 可用依赖: {', '.join(available_packages)}")
    
    if missing_packages:
        print("❌ 缺少以下依赖包:")
        for package in missing_packages:
            print(f"   - {package}")
        
        if not is_venv():
            print("\n⚠️  建议:")
            print("   1. 使用 start_web.bat 自动设置虚拟环境")
            print("   2. 或手动创建虚拟环境:")
            print("      python -m venv venv")
            print("      venv\\Scripts\\activate  # Windows")
            print("      source venv/bin/activate  # Linux/Mac")
        
        print(f"\n📦 安装命令:")
        print(f"   pip install {' '.join(missing_packages)}")
        return False
    
    return True

# 创建必要目录
def create_directories():
    """创建必要的目录"""
    dirs = [
        'web_temp',
        'web_output', 
        'web_uploads',
        'logs'
    ]
    
    created_dirs = []
    for dir_name in dirs:
        dir_path = project_root / dir_name
        if not dir_path.exists():
            dir_path.mkdir(exist_ok=True)
            created_dirs.append(dir_name)
    
    if created_dirs:
        print(f"📁 创建目录: {', '.join(created_dirs)}")
    else:
        print("📁 所需目录已存在")

def show_startup_info():
    """显示启动信息"""
    print("🧬 PBMC医学论文训练数据生成器 Web应用")
    print("=" * 50)
    
    # 显示环境信息
    if is_venv():
        venv_path = os.environ.get('VIRTUAL_ENV', sys.prefix)
        print(f"🔧 虚拟环境: {Path(venv_path).name}")
    else:
        print("🔧 运行环境: 系统Python")
    
    print(f"🐍 Python版本: {sys.version.split()[0]}")
    print(f"📂 工作目录: {project_root.name}")
    
    # 检查配置文件
    env_file = project_root / '.env'
    if env_file.exists():
        print("⚙️  配置文件: .env (已加载)")
    else:
        print("⚙️  配置文件: 默认配置")
    
    print("=" * 50)

def main():
    """主函数"""
    show_startup_info()
    
    # 检查依赖
    print("\n📦 检查依赖...")
    if not check_dependencies():
        print("\n❌ 依赖检查失败")
        if not is_venv():
            print("\n💡 推荐使用 start_web.bat 一键启动（自动处理虚拟环境和依赖）")
        sys.exit(1)
    
    print("✅ 依赖检查完成")
    
    # 创建目录
    create_directories()
    
    # 启动Web应用
    print("\n🚀 启动Web应用...")
    print("📍 访问地址: http://localhost:5000")
    print("🛑 按 Ctrl+C 停止服务器")
    print("-" * 50)
    
    try:
        # 导入并启动应用
        from web_app import app, socketio
        
        # 进一步抑制Werkzeug警告 - 仅使用日志级别设置
        import warnings
        warnings.filterwarnings('ignore', message='.*development server.*')
        logging.getLogger('werkzeug').setLevel(logging.ERROR)
        
        socketio.run(app, host='0.0.0.0', port=5000, debug=False, allow_unsafe_werkzeug=True)
    except KeyboardInterrupt:
        print("\n\n🔄 服务器已停止")
    except Exception as e:
        print(f"\n❌ 启动失败: {e}")
        print("\n🔍 故障排除:")
        print("  1. 确保已安装所有必需的依赖包")
        print("  2. 检查端口5000是否被其他程序占用")
        print("  3. 验证Python环境配置正确")
        
        if not is_venv():
            print("  4. 建议使用虚拟环境: python -m venv venv")
        
        sys.exit(1)

if __name__ == '__main__':
    main()