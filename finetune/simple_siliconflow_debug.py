#!/usr/bin/env python3
"""
SiliconFlow API简化诊断脚本
不依赖外部包，直接手动解析.env文件
"""

import os
import json
import requests
import sys

def parse_env_file():
    """手动解析.env文件"""
    env_vars = {}
    try:
        with open('.env', 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith('#') and '=' in line:
                    key, value = line.split('=', 1)
                    env_vars[key.strip()] = value.strip()
    except FileNotFoundError:
        print("❌ .env文件未找到")
        return {}
    except Exception as e:
        print(f"❌ 读取.env文件失败: {e}")
        return {}
    
    return env_vars

def test_siliconflow_api():
    """测试SiliconFlow API连接和配置"""
    
    print("🔍 SiliconFlow API诊断开始")
    print("=" * 50)
    
    # 1. 读取环境变量
    env_vars = parse_env_file()
    
    api_key = env_vars.get('SILICONFLOW_API_KEY')
    model = env_vars.get('SILICONFLOW_MODEL')
    base_url = env_vars.get('SILICONFLOW_BASE_URL')
    timeout = int(env_vars.get('SILICONFLOW_REQUEST_TIMEOUT', 60))
    
    print("\n📋 配置信息检查:")
    print(f"API Key: {api_key[:10]}...{api_key[-4:] if api_key else 'None'}")
    print(f"Model: {model}")
    print(f"Base URL: {base_url}")
    print(f"Timeout: {timeout}秒")
    
    if not api_key:
        print("❌ 错误: API密钥未配置")
        return False
    
    if not model:
        print("❌ 错误: 模型名称未配置")
        return False
    
    api_url = f"{base_url}/chat/completions"
    print(f"完整API URL: {api_url}")
    
    # 2. 测试API连接性
    print("\n🌐 网络连接测试:")
    try:
        # 简单的HEAD请求测试连接
        test_response = requests.head(base_url, timeout=10)
        print(f"基础URL连接状态: {test_response.status_code}")
    except Exception as e:
        print(f"❌ 网络连接失败: {e}")
        return False
    
    # 3. 测试模型列表API（如果可用）
    print("\n🔍 尝试获取可用模型列表:")
    try:
        models_url = f"{base_url}/models"
        headers = {
            'Authorization': f'Bearer {api_key}',
            'Content-Type': 'application/json'
        }
        models_response = requests.get(models_url, headers=headers, timeout=timeout)
        print(f"模型列表API状态码: {models_response.status_code}")
        
        if models_response.status_code == 200:
            models_data = models_response.json()
            print(f"可用模型数量: {len(models_data.get('data', []))}")
            
            # 检查当前配置的模型是否在列表中
            available_models = [m.get('id', '') for m in models_data.get('data', [])]
            if model in available_models:
                print(f"✅ 当前模型 '{model}' 在可用列表中")
            else:
                print(f"❌ 当前模型 '{model}' 不在可用列表中")
                print("前10个可用模型:")
                for i, m in enumerate(available_models[:10]):
                    print(f"  {i+1}. {m}")
        else:
            print(f"模型列表API响应: {models_response.text[:200]}")
    except Exception as e:
        print(f"获取模型列表失败: {e}")
    
    # 4. 测试实际的聊天API调用
    print("\n💬 测试聊天API调用:")
    
    # 构建测试请求
    test_payload = {
        "model": model,
        "messages": [
            {
                "role": "user",
                "content": "测试消息，请简单回复"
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
    
    print(f"请求URL: {api_url}")
    print(f"请求头: {json.dumps({k: v for k, v in headers.items() if k != 'Authorization'}, indent=2)}")
    print(f"请求体: {json.dumps(test_payload, indent=2, ensure_ascii=False)}")
    
    try:
        print("\n🚀 发送API请求...")
        response = requests.post(api_url, json=test_payload, headers=headers, timeout=timeout)
        
        print(f"响应状态码: {response.status_code}")
        print(f"响应头: {json.dumps(dict(response.headers), indent=2)}")
        
        response_text = response.text
        print(f"响应内容长度: {len(response_text)}")
        print(f"响应内容预览: {response_text[:500]}")
        
        if response.status_code == 200:
            print("✅ API调用成功!")
            try:
                data = response.json()
                if 'choices' in data and data['choices']:
                    content = data['choices'][0]['message']['content']
                    print(f"生成内容: {content}")
                    print("✅ 响应格式正确")
                else:
                    print("❌ 响应格式异常: 缺少choices字段")
                    print(f"完整响应数据: {json.dumps(data, indent=2, ensure_ascii=False)}")
            except json.JSONDecodeError as je:
                print(f"❌ JSON解析失败: {je}")
        else:
            print(f"❌ API调用失败 - HTTP {response.status_code}")
            
            # 尝试解析错误信息
            try:
                error_data = response.json()
                print(f"错误详情: {json.dumps(error_data, indent=2, ensure_ascii=False)}")
                
                # 分析具体的错误类型
                if response.status_code == 400:
                    print("\n🔍 HTTP 400 错误分析:")
                    error_message = error_data.get('error', {}).get('message', '')
                    if 'model' in error_message.lower():
                        print("❌ 可能是模型名称错误")
                    elif 'auth' in error_message.lower() or 'key' in error_message.lower():
                        print("❌ 可能是API密钥问题")
                    elif 'format' in error_message.lower():
                        print("❌ 可能是请求格式问题")
                    else:
                        print(f"❌ 具体错误信息: {error_message}")
                
            except json.JSONDecodeError:
                print(f"纯文本错误响应: {response_text}")
        
        return response.status_code == 200
        
    except requests.exceptions.Timeout:
        print(f"❌ 请求超时 ({timeout}秒)")
        return False
    except requests.exceptions.ConnectionError as ce:
        print(f"❌ 连接错误: {ce}")
        return False
    except Exception as e:
        print(f"❌ 请求异常: {e}")
        return False

if __name__ == "__main__":
    print("SiliconFlow API诊断工具")
    print("正在加载配置...")
    
    success = test_siliconflow_api()
    
    print("\n" + "=" * 50)
    if success:
        print("✅ 诊断完成: API调用成功")
        sys.exit(0)
    else:
        print("❌ 诊断完成: 发现问题需要解决")
        sys.exit(1)