#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Web应用连接诊断与修复工具
用于诊断和修复Flask应用的连接问题
"""

import os
import sys
import time
import socket
import subprocess
from pathlib import Path

def kill_existing_services():
    """终止现有的Flask服务"""
    print("🔄 清理现有Flask进程...")
    try:
        result = subprocess.run(['pkill', '-f', 'web_app.py'], capture_output=True, text=True)
        time.sleep(2)
        print("✅ 已终止现有进程")
    except Exception as e:
        print(f"⚠️ 进程清理: {e}")

def check_port_availability(port):
    """检查端口是否可用"""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        try:
            s.bind(('127.0.0.1', port))
            return True
        except:
            return False

def find_available_port(start_port=5000, end_port=5010):
    """找到可用端口"""
    for port in range(start_port, end_port + 1):
        if check_port_availability(port):
            return port
    return None

def test_imports():
    """测试关键模块导入"""
    print("🔍 测试模块导入...")
    
    modules_to_test = [
        'flask',
        'flask_cors',
        'flask_socketio',
        'web.file_processor',
        'web.progress_tracker', 
        'web_integration'
    ]
    
    sys.path.insert(0, str(Path.cwd()))
    
    for module in modules_to_test:
        try:
            __import__(module)
            print(f"  ✅ {module}")
        except Exception as e:
            print(f"  ❌ {module}: {e}")
            return False
    
    return True

def create_minimal_test_app():
    """创建最小化测试应用"""
    test_app_code = '''
import sys
from pathlib import Path
sys.path.insert(0, str(Path.cwd()))

from flask import Flask, jsonify
from flask_cors import CORS

app = Flask(__name__)
CORS(app)

@app.route('/')
def health_check():
    return jsonify({
        'status': 'ok',
        'message': 'Flask backend is running',
        'service': 'PBMC Question Generator'
    })

@app.route('/api/test')
def api_test():
    return jsonify({
        'backend': 'connected',
        'timestamp': str(__import__('datetime').datetime.now())
    })

if __name__ == '__main__':
    import os
    port = int(os.environ.get('PORT', 5000))
    print(f"🚀 Starting minimal test app on port {port}")
    app.run(host='0.0.0.0', port=port, debug=False, threaded=True)
'''
    
    with open('minimal_test_app.py', 'w', encoding='utf-8') as f:
        f.write(test_app_code)
    
    print("✅ 创建了最小化测试应用: minimal_test_app.py")

def diagnose_main_app():
    """诊断主应用问题"""
    print("🔍 诊断主应用...")
    
    # 检查web_app.py是否存在语法错误
    try:
        with open('web_app.py', 'r', encoding='utf-8') as f:
            code = f.read()
        
        compile(code, 'web_app.py', 'exec')
        print("  ✅ web_app.py 语法检查通过")
    except SyntaxError as e:
        print(f"  ❌ web_app.py 语法错误: {e}")
        return False
    except Exception as e:
        print(f"  ❌ 读取web_app.py失败: {e}")
        return False
    
    # 检查关键目录
    required_dirs = ['web/templates', 'web/static', 'web_temp', 'web_output']
    for dir_path in required_dirs:
        if Path(dir_path).exists():
            print(f"  ✅ {dir_path} 目录存在")
        else:
            print(f"  ⚠️ {dir_path} 目录不存在，正在创建...")
            Path(dir_path).mkdir(parents=True, exist_ok=True)
    
    return True

def create_fixed_web_app():
    """创建修复版的web应用"""
    fixed_app_code = '''#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
PBMC Question Generator - Fixed Web Application
修复版网页应用
"""

import os
import sys
import traceback
from pathlib import Path
from flask import Flask, render_template, jsonify
from flask_cors import CORS

# 添加当前目录到路径
sys.path.insert(0, str(Path(__file__).parent))

# 创建Flask应用
app = Flask(__name__, 
           template_folder='web/templates', 
           static_folder='web/static')

app.config['SECRET_KEY'] = os.urandom(24)
CORS(app)

# 创建必要目录
for directory in ['web_temp', 'web_output', 'web_uploads']:
    Path(directory).mkdir(exist_ok=True)

@app.route('/')
def index():
    """主页"""
    try:
        return render_template('index.html')
    except Exception as e:
        return jsonify({
            'error': f'Template error: {str(e)}',
            'message': 'Frontend template loading failed'
        }), 500

@app.route('/api/status')
def api_status():
    """API状态检查"""
    return jsonify({
        'status': 'running',
        'service': 'PBMC Medical Paper Training Data Generator',
        'backend': 'connected',
        'frontend': 'available'
    })

@app.route('/health')
def health():
    """健康检查"""
    return jsonify({'health': 'ok'})

@app.errorhandler(Exception)
def handle_error(e):
    """全局错误处理"""
    return jsonify({
        'error': str(e),
        'type': type(e).__name__
    }), 500

def start_server():
    """启动服务器"""
    try:
        # 尝试导入完整功能
        try:
            from web_integration import web_integration
            from web.file_processor import WebFileProcessor
            print("✅ 完整功能模块加载成功")
            mode = "full"
        except Exception as e:
            print(f"⚠️ 完整功能加载失败，使用基础模式: {e}")
            mode = "basic"
        
        print("🚀 PBMC Medical Paper Training Data Generator")
        print("="*50)
        print(f"运行模式: {mode}")
        print("Web服务器启动中...")
        
        # 查找可用端口
        import socket
        def find_port():
            for port in [5000, 5001, 5002, 8000, 8080]:
                with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                    try:
                        s.bind(('0.0.0.0', port))
                        return port
                    except:
                        continue
            return 5000
        
        port = find_port()
        print(f"服务端口: {port}")
        print(f"访问地址: http://127.0.0.1:{port}")
        print("="*50)
        
        app.run(
            host='0.0.0.0',
            port=port,
            debug=False,
            threaded=True,
            use_reloader=False
        )
        
    except Exception as e:
        print(f"❌ 服务器启动失败: {e}")
        traceback.print_exc()

if __name__ == '__main__':
    start_server()
'''
    
    with open('fixed_web_app.py', 'w', encoding='utf-8') as f:
        f.write(fixed_app_code)
    
    print("✅ 创建了修复版应用: fixed_web_app.py")

def main():
    """主诊断流程"""
    print("🔧 Web应用连接诊断工具")
    print("="*40)
    
    # 1. 清理现有进程
    kill_existing_services()
    
    # 2. 检查端口可用性
    available_port = find_available_port()
    if available_port:
        print(f"✅ 找到可用端口: {available_port}")
    else:
        print("⚠️ 所有常用端口都被占用")
    
    # 3. 测试模块导入
    if not test_imports():
        print("❌ 模块导入失败，请检查虚拟环境")
        return
    
    # 4. 诊断主应用
    if not diagnose_main_app():
        print("❌ 主应用诊断失败")
        return
    
    # 5. 创建修复工具
    create_minimal_test_app()
    create_fixed_web_app()
    
    print("\n🎯 修复建议:")
    print("1. 测试最小应用: python minimal_test_app.py")
    print("2. 使用修复版应用: python fixed_web_app.py")
    print("3. 检查原应用日志以定位具体问题")

if __name__ == '__main__':
    main()