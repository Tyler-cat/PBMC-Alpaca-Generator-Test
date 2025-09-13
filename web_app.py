#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
PBMC Question Generator - Web Application
美观的网页应用，支持论文上传、多格式处理、在线查看和Alpaca数据生成下载
"""

import os
import sys
import asyncio
import uuid
import json
import traceback
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Any
from threading import Thread
import time
import logging
import warnings

# 抑制Werkzeug开发服务器警告 - 使用更安全的方法
warnings.filterwarnings('ignore', message='.*development server.*')
logging.getLogger('werkzeug').setLevel(logging.ERROR)

from flask import Flask, render_template, request, jsonify, send_file, redirect, url_for, session
from flask_cors import CORS
from flask_socketio import SocketIO, emit
from werkzeug.utils import secure_filename
from werkzeug.exceptions import RequestEntityTooLarge

# Import existing modules
sys.path.insert(0, str(Path(__file__).parent))
from web.file_processor import WebFileProcessor
from web.progress_tracker import ProgressTracker

# Import web integration
from web_integration import web_integration, WebJobConfig

# 创建一个自定义的logger来完全抑制Werkzeug警告
class SuppressWarningFilter(logging.Filter):
    def filter(self, record):
        # 过滤掉包含"development server"的警告信息
        return not ('development server' in record.getMessage() or 
                   'production deployment' in record.getMessage() or
                   'Use a production WSGI server' in record.getMessage())

# 应用过滤器到根logger和werkzeug logger
logging.getLogger().addFilter(SuppressWarningFilter())
logging.getLogger('werkzeug').addFilter(SuppressWarningFilter())

app = Flask(__name__, template_folder='web/templates', static_folder='web/static')
app.config['SECRET_KEY'] = os.urandom(24)
app.config['MAX_CONTENT_LENGTH'] = 100 * 1024 * 1024  # 100MB max file size

CORS(app)
socketio = SocketIO(app, cors_allowed_origins="*", async_mode='threading')

# Configure upload settings
UPLOAD_FOLDER = Path('web_uploads')
UPLOAD_FOLDER.mkdir(exist_ok=True)
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

# Global instances
file_processor = WebFileProcessor()
progress_tracker = ProgressTracker()

@app.route('/')
def index():
    """主页"""
    return render_template('index.html')

@app.route('/upload', methods=['GET', 'POST'])
def upload_file():
    """文件上传处理"""
    if request.method == 'GET':
        return render_template('upload.html')
    
    try:
        if 'files' not in request.files:
            return jsonify({'error': '没有选择文件'}), 400
        
        files = request.files.getlist('files')
        if not files or all(f.filename == '' for f in files):
            return jsonify({'error': '没有选择有效文件'}), 400
        
        # Generate job ID
        job_id = str(uuid.uuid4())
        session['job_id'] = job_id
        
        # Collect file data
        uploaded_files = []
        for file in files:
            if file and file.filename:
                # Security check
                filename = secure_filename(file.filename)
                if not filename:
                    continue
                
                # Check file extension
                if not file_processor.is_supported_format(filename):
                    continue
                
                # Read file data
                file_data = file.read()
                uploaded_files.append((filename, file_data))
        
        if not uploaded_files:
            return jsonify({'error': '没有支持的文件格式'}), 400
        
        # Create job using web integration
        config = WebJobConfig(job_id=job_id)
        created_job_id = web_integration.create_job(uploaded_files, config)
        
        job_info = web_integration.get_job_status(created_job_id)
        
        return jsonify({
            'success': True,
            'job_id': created_job_id,
            'files': job_info['files'],
            'message': f'成功上传 {len(uploaded_files)} 个文件'
        })
        
    except RequestEntityTooLarge:
        return jsonify({'error': '文件太大，请上传小于100MB的文件'}), 413
    except Exception as e:
        app.logger.error(f"File upload error: {str(e)}")
        return jsonify({'error': f'上传失败: {str(e)}'}), 500

@app.route('/jobs/<job_id>')
def job_status(job_id):
    """获取任务状态"""
    job = web_integration.get_job_status(job_id)
    if not job:
        return jsonify({'error': '任务不存在'}), 404
    
    return jsonify(job)

@app.route('/jobs/<job_id>/preview/<int:file_index>')
def preview_file(job_id, file_index):
    """预览文件内容"""
    result = web_integration.preview_file(job_id, file_index, max_chars=5000)
    
    if result['success']:
        return jsonify(result)
    else:
        return jsonify({'error': result['error']}), 500

@app.route('/jobs/<job_id>/process', methods=['POST'])
def process_job(job_id):
    """开始处理任务"""
    job = web_integration.get_job_status(job_id)
    if not job:
        return jsonify({'error': '任务不存在'}), 404
    
    if job['status'] != 'created':
        return jsonify({'error': '任务状态无效'}), 400
    
    # Get processing options
    options = request.get_json() or {}
    api_provider = options.get('api_provider', 'openrouter')
    question_lang = options.get('question_lang', 'en')
    think_lang = options.get('think_lang', 'en')
    output_lang = options.get('output_lang', 'en')
    questions_per_paper = options.get('questions_per_paper', 35)
    max_concurrent = options.get('max_concurrent', 5)
    strict_lang_mode = bool(options.get('strict_lang_mode', True))

    # Normalize language codes early to ensure backend consistency
    def normalize_lang_code(lang: str) -> str:
        """Normalize various language inputs to standard codes."""
        if not lang:
            return 'en'
        lang = str(lang).lower()
        if lang.startswith('zh'):
            return 'zh'
        if lang.startswith('en'):
            return 'en'
        if lang.startswith('bi'):
            return 'bi'
        return 'en'

    question_lang = normalize_lang_code(question_lang)
    think_lang = normalize_lang_code(think_lang)
    output_lang = normalize_lang_code(output_lang)

    # 严格语言模式：统一三项语言
    if strict_lang_mode:
        base_lang = (question_lang or 'en')
        question_lang = think_lang = output_lang = base_lang
    
    # 验证问题数量范围
    try:
        questions_per_paper = int(questions_per_paper)
        if questions_per_paper < 1:
            questions_per_paper = 1
        elif questions_per_paper > 500:
            questions_per_paper = 500
    except (ValueError, TypeError):
        questions_per_paper = 35
    
    # 验证并发数范围
    try:
        max_concurrent = int(max_concurrent)
        if max_concurrent < 1:
            max_concurrent = 1
        elif max_concurrent > 20:
            max_concurrent = 20
    except (ValueError, TypeError):
        max_concurrent = 5
    
    # 添加调试日志
    app.logger.info(f"Processing job {job_id} with languages: question={question_lang}, think={think_lang}, output={output_lang}, strict={strict_lang_mode}")
    
    # Start background processing
    def progress_callback(data):
        """Progress callback for Socket.IO emission"""
        socketio.emit('progress', data)
    
    thread = Thread(target=process_job_background, 
                   args=(job_id, api_provider, question_lang, think_lang, output_lang, 
                         questions_per_paper, max_concurrent, progress_callback))
    thread.daemon = True
    thread.start()
    
    return jsonify({
        'success': True,
        'message': '开始处理任务',
        'job_id': job_id
    })

def process_job_background(job_id: str, api_provider: str, question_lang: str, 
                         think_lang: str, output_lang: str, questions_per_paper: int, 
                         max_concurrent: int, progress_callback):
    """后台处理任务"""
    try:
        # Create async event loop for this thread
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        
        # Update job config with processing options
        job = web_integration.get_job_status(job_id)
        config = WebJobConfig(
            job_id=job_id,
            question_lang=question_lang,
            think_lang=think_lang,
            output_lang=output_lang,
            questions_per_paper=questions_per_paper,
            max_concurrent=max_concurrent
        )
        
        # Override API provider in environment temporarily
        original_provider = os.environ.get('API_PROVIDER')
        os.environ['API_PROVIDER'] = api_provider
        
        try:
            # Process the job
            result = loop.run_until_complete(
                web_integration.process_job_async(job_id, progress_callback)
            )
            
            if result.success:
                app.logger.info(f"Job {job_id} completed successfully")
            else:
                app.logger.error(f"Job {job_id} failed: {result.error}")
        finally:
            # Restore original API provider
            if original_provider:
                os.environ['API_PROVIDER'] = original_provider
            elif 'API_PROVIDER' in os.environ:
                del os.environ['API_PROVIDER']
            
    except Exception as e:
        app.logger.error(f"Job processing error: {str(e)}")
        app.logger.error(traceback.format_exc())
        
        # Emit failure event
        progress_callback({
            'job_id': job_id,
            'stage': 'failed',
            'progress': 0,
            'message': f'处理失败: {str(e)}',
            'error': str(e)
        })
    finally:
        # Clean up the event loop
        try:
            loop.close()
        except:
            pass

@app.route('/download/<job_id>/<file_type>')
def download_file(job_id, file_type):
    """下载生成的文件"""
    file_path = web_integration.get_download_file(job_id, file_type)
    
    if not file_path:
        return jsonify({'error': '文件不存在'}), 404
    
    if not file_path.exists():
        return jsonify({'error': '文件不存在'}), 404
    
    return send_file(file_path, as_attachment=True)

@app.route('/download/<job_id>/alpaca/<int:index>')
def download_specific_alpaca(job_id, index):
    """下载指定序号的 Alpaca 文件"""
    file_path = web_integration.get_alpaca_file_by_index(job_id, index)
    if not file_path:
        return jsonify({'error': '文件不存在'}), 404
    if not file_path.exists():
        return jsonify({'error': '文件不存在'}), 404
    return send_file(file_path, as_attachment=True)

@app.route('/jobs', methods=['GET'])
def list_jobs():
    """列出所有任务"""
    jobs_list = web_integration.get_all_jobs()
    return render_template('jobs.html', jobs=jobs_list)

@app.route('/jobs/<job_id>', methods=['DELETE'])
def delete_job(job_id):
    """删除任务"""
    if web_integration.delete_job(job_id):
        return jsonify({'success': True})
    else:
        return jsonify({'error': '无法删除任务'}), 400

@app.errorhandler(413)
def too_large(e):
    return jsonify({'error': '文件太大，请上传小于100MB的文件'}), 413

@app.errorhandler(500)
def internal_error(error):
    return jsonify({'error': '服务器内部错误'}), 500

# Socket.IO events
@socketio.on('connect')
def handle_connect():
    print(f'Client connected: {request.sid}')

@socketio.on('disconnect')
def handle_disconnect():
    print(f'Client disconnected: {request.sid}')

def test_socket_binding(host, port):
    """Test if we can bind to a specific host:port combination"""
    import socket
    try:
        test_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        test_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        test_socket.bind((host, port))
        test_socket.close()
        return True
    except Exception:
        return False

if __name__ == '__main__':
    print("🧬 PBMC Medical Paper Training Data Generator Web Application")
    print("=" * 50)
    print("Starting Web Server...")
    print(f"Web temp directory: {web_integration.temp_base.absolute()}")
    print(f"Web output directory: {web_integration.output_base.absolute()}")
    print("=" * 50)
    
    # Test different host configurations for Windows compatibility
    host_configs = [
        ('127.0.0.1', 'localhost (IPv4)'),
        ('0.0.0.0', 'all interfaces'),
        ('::1', 'localhost (IPv6)')
    ]
    
    ports = [5000, 5001, 5002, 8080, 8081]
    server_started = False
    
    for host, host_desc in host_configs:
        if server_started:
            break
            
        for port in ports:
            # Test socket binding first
            if not test_socket_binding(host, port):
                continue
                
            try:
                print(f"Trying to start on {host_desc} port {port}...")
                print(f"Access URL: http://{host if host != '0.0.0.0' else 'localhost'}:{port}")
                
                # Run the application with Windows-optimized settings
                # 抑制Werkzeug开发服务器警告 - 仅设置日志级别
                werkzeug_logger = logging.getLogger('werkzeug')
                werkzeug_logger.setLevel(logging.ERROR)
                
                socketio.run(
                    app, 
                    host=host, 
                    port=port, 
                    debug=False, 
                    allow_unsafe_werkzeug=True
                )
                server_started = True
                break
                
            except OSError as e:
                error_msg = str(e).lower()
                if any(keyword in error_msg for keyword in [
                    "address already in use", "访问权限", "winerror 10013", 
                    "permission denied", "access denied", "bind failed"
                ]):
                    print(f"Port {port} on {host_desc} unavailable, trying next...")
                    continue
                else:
                    print(f"Failed to start on {host_desc}:{port} - {e}")
                    continue
                    
            except Exception as e:
                print(f"Startup failed on {host_desc}:{port} - {e}")
                continue
    
    if not server_started:
        print("\n" + "=" * 50)
        print("ERROR: Unable to start web server on any port!")
        print("=" * 50)
        print("Troubleshooting steps:")
        print("1. Run as Administrator")
        print("2. Check Windows Firewall settings")
        print("3. Run: netsh winsock reset")
        print("4. Restart computer")
        print("5. Try: clear_ports.bat as Administrator")
        print("=" * 50)
        input("Press Enter to exit...")
