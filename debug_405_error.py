#!/usr/bin/env python3
"""
诊断HTTP 405 Method Not Allowed错误
"""

import asyncio
import aiohttp
import json
import os
from dotenv import load_dotenv

async def test_api_request():
    """测试API请求格式"""
    load_dotenv()
    
    # 获取配置
    api_url = "http://ucas.blsc.cn/v1/chat/completions"
    api_key = os.getenv("SILICONFLOW_API_KEY")
    model = os.getenv("SILICONFLOW_MODEL", "GLM-4.5-Flash")
    
    print(f"🔧 测试API请求...")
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
    
    headers = {
        'Content-Type': 'application/json',
        'Authorization': f'Bearer {api_key}'
    }
    
    print(f"\n📋 请求详情:")
    print(f"   • Headers: {json.dumps({k: v for k, v in headers.items() if k != 'Authorization'}, indent=2)}")
    print(f"   • Authorization: Bearer {api_key[:10]}...")
    print(f"   • Payload keys: {list(payload.keys())}")
    
    async with aiohttp.ClientSession() as session:
        try:
            print(f"\n🚀 发送请求...")
            async with session.post(api_url, json=payload, headers=headers) as response:
                response_text = await response.text()
                
                print(f"\n📊 响应结果:")
                print(f"   • 状态码: {response.status}")
                print(f"   • 响应头: {json.dumps(dict(response.headers), indent=2)}")
                print(f"   • 响应内容: {response_text}")
                
                if response.status != 200:
                    print(f"\n🔍 错误分析:")
                    if response.status == 405:
                        print(f"   • HTTP 405 Method Not Allowed")
                        print(f"   • 允许的方法: {response.headers.get('Allow', '未指定')}")
                        print(f"   • 可能原因:")
                        print(f"     - URL路径不正确")
                        print(f"     - 服务器期望不同的请求格式")
                        print(f"     - 需要不同的认证方式")
                    elif response.status == 401:
                        print(f"   • HTTP 401 Unauthorized - API密钥可能无效")
                    elif response.status == 404:
                        print(f"   • HTTP 404 Not Found - 端点路径可能不存在")
                
        except Exception as e:
            print(f"\n❌ 请求失败: {e}")

async def test_different_endpoints():
    """测试不同的端点路径"""
    load_dotenv()
    api_key = os.getenv("SILICONFLOW_API_KEY")
    
    # 尝试不同的端点
    endpoints = [
        "http://ucas.blsc.cn/v1/chat/completions",
        "http://ucas.blsc.cn/chat/completions", 
        "http://ucas.blsc.cn/v1/completions",
        "http://ucas.blsc.cn/api/v1/chat/completions"
    ]
    
    print(f"\n🔍 测试不同端点路径...")
    
    async with aiohttp.ClientSession() as session:
        for endpoint in endpoints:
            try:
                print(f"\n📍 测试端点: {endpoint}")
                async with session.get(endpoint) as response:
                    print(f"   • 状态码: {response.status}")
                    if response.status == 405:
                        print(f"   • 允许的方法: {response.headers.get('Allow', '未指定')}")
                    elif response.status == 404:
                        print(f"   • 端点不存在")
                    elif response.status == 401:
                        print(f"   • 需要认证")
                    else:
                        print(f"   • 可能是有效端点")
            except Exception as e:
                print(f"   • 连接错误: {e}")

async def main():
    """主函数"""
    print("=" * 60)
    print("🚨 HTTP 405错误诊断工具")
    print("=" * 60)
    
    await test_api_request()
    await test_different_endpoints()
    
    print(f"\n" + "=" * 60)
    print("💡 建议解决方案:")
    print("1. 检查API服务器文档，确认正确的端点路径")
    print("2. 验证请求格式是否符合服务器期望")
    print("3. 确认API密钥格式和认证方式")
    print("4. 联系API服务提供商确认接口规范")

if __name__ == "__main__":
    asyncio.run(main())