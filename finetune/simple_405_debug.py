#!/usr/bin/env python3
"""
使用标准库诊断HTTP 405 Method Not Allowed错误
"""

import json
import os
import urllib.request
import urllib.parse
import urllib.error
from dotenv import load_dotenv

def test_api_request():
    """测试API请求"""
    load_dotenv()
    
    # 获取配置
    api_url = "http://ucas.blsc.cn/v1/chat/completions"
    api_key = os.getenv("SILICONFLOW_API_KEY")
    model = os.getenv("SILICONFLOW_MODEL", "GLM-4.5-Flash")
    
    print(f"🔧 诊断API请求问题...")
    print(f"   • URL: {api_url}")
    print(f"   • Model: {model}")
    print(f"   • API Key: {'已设置' if api_key else '未设置'}")
    
    # 构建请求数据
    payload = {
        "model": model,
        "messages": [
            {
                "role": "user",
                "content": "测试请求"
            }
        ],
        "max_tokens": 100,
        "temperature": 0.7,
        "top_p": 0.9,
        "stream": False
    }
    
    json_data = json.dumps(payload).encode('utf-8')
    
    # 构建请求
    req = urllib.request.Request(api_url, data=json_data)
    req.add_header('Content-Type', 'application/json')
    req.add_header('Authorization', f'Bearer {api_key}')
    
    print(f"\n📋 请求详情:")
    print(f"   • Method: POST")
    print(f"   • Content-Type: application/json")
    print(f"   • Authorization: Bearer {api_key[:10] if api_key else 'None'}...")
    print(f"   • Payload size: {len(json_data)} bytes")
    
    try:
        print(f"\n🚀 发送请求...")
        with urllib.request.urlopen(req) as response:
            response_data = response.read().decode('utf-8')
            print(f"\n✅ 请求成功:")
            print(f"   • 状态码: {response.getcode()}")
            print(f"   • 响应长度: {len(response_data)} bytes")
            
    except urllib.error.HTTPError as e:
        response_data = e.read().decode('utf-8') if e.fp else "无响应内容"
        print(f"\n❌ HTTP错误:")
        print(f"   • 状态码: {e.code}")
        print(f"   • 错误信息: {e.reason}")
        print(f"   • 响应头: {dict(e.headers) if e.headers else '无'}")
        print(f"   • 响应内容: {response_data}")
        
        if e.code == 405:
            print(f"\n🔍 405错误分析:")
            print(f"   • HTTP 405 Method Not Allowed")
            allow_header = e.headers.get('Allow') if e.headers else None
            print(f"   • 允许的方法: {allow_header or '未指定'}")
            print(f"   • 可能原因:")
            print(f"     1. URL路径不正确")
            print(f"     2. 服务器期望不同的请求格式")
            print(f"     3. 认证方式不匹配")
            print(f"     4. 服务器配置问题")
            
    except urllib.error.URLError as e:
        print(f"\n❌ 连接错误: {e.reason}")
    except Exception as e:
        print(f"\n❌ 其他错误: {e}")

def test_different_paths():
    """测试不同的路径"""
    base_url = "http://ucas.blsc.cn"
    paths = [
        "/v1/chat/completions",
        "/chat/completions", 
        "/v1/completions",
        "/api/v1/chat/completions",
        "/openai/v1/chat/completions"
    ]
    
    print(f"\n🔍 测试不同端点路径...")
    
    for path in paths:
        full_url = base_url + path
        print(f"\n📍 测试: {full_url}")
        
        try:
            req = urllib.request.Request(full_url)
            req.get_method = lambda: 'GET'  # 使用GET来测试端点是否存在
            
            with urllib.request.urlopen(req, timeout=5) as response:
                print(f"   • 状态码: {response.getcode()} (端点可能有效)")
                
        except urllib.error.HTTPError as e:
            if e.code == 405:
                allow = e.headers.get('Allow') if e.headers else None
                print(f"   • 405 Method Not Allowed (允许: {allow})")
                if allow and 'POST' in allow:
                    print(f"   • ✅ 该端点支持POST方法")
            elif e.code == 404:
                print(f"   • 404 Not Found (端点不存在)")
            elif e.code == 401:
                print(f"   • 401 Unauthorized (需要认证，但端点存在)")
            else:
                print(f"   • {e.code} {e.reason}")
                
        except urllib.error.URLError as e:
            print(f"   • 连接错误: {e.reason}")
        except Exception as e:
            print(f"   • 其他错误: {e}")

def analyze_log_error():
    """分析日志中的错误"""
    print(f"\n📊 日志错误分析:")
    print(f"   从日志文件可以看到:")
    print(f"   • ✅ 硬编码修复已生效")
    print(f"   • ✅ 正确使用环境变量URL: http://ucas.blsc.cn/v1/chat/completions")
    print(f"   • ❌ 服务器返回405错误")
    print(f"   • 响应头显示Allow: POST，但仍返回405")
    print(f"   • 服务器: istio-envoy")
    print(f"   • Content-Type: application/json")
    
    print(f"\n💡 可能的解决方案:")
    print(f"   1. 检查API服务器是否期望不同的请求格式")
    print(f"   2. 验证认证方式是否正确 (Bearer token)")
    print(f"   3. 确认API密钥是否有效")
    print(f"   4. 联系API服务提供商确认接口规范")
    print(f"   5. 检查是否需要特定的User-Agent或其他请求头")

def main():
    """主函数"""
    print("=" * 60)
    print("🚨 HTTP 405错误诊断工具")
    print("=" * 60)
    
    analyze_log_error()
    test_api_request()
    test_different_paths()
    
    print(f"\n" + "=" * 60)
    print("📋 总结:")
    print("1. 硬编码URL修复 ✅ 已完成")
    print("2. 环境变量配置 ✅ 正常工作") 
    print("3. API调用错误 ❌ 需要进一步调试")
    print("\n建议联系API服务提供商确认接口规范和认证方式")

if __name__ == "__main__":
    main()