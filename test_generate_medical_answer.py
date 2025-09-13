#!/usr/bin/env python3
"""
真实API调用测试 - 测试generate_medical_answer功能
"""

import os
import sys
import asyncio
from pathlib import Path

# 添加src路径到Python路径
sys.path.insert(0, str(Path(__file__).parent / "src"))

from src.config import load_config, get_available_providers  
from src.api_client import APIClientFactory

async def test_generate_medical_answer():
    """测试generate_medical_answer方法"""
    
    print("🧪 开始测试generate_medical_answer...")
    
    # 加载配置
    config = load_config()
    available_providers = get_available_providers(config)
    
    provider_name = config.default_provider
    provider_config = available_providers.get(provider_name)
    
    if not provider_config:
        print(f"❌ 提供商配置不可用: {provider_name}")
        return
    
    print(f"🔧 使用提供商: {provider_name}")
    print(f"🤖 使用模型: {provider_config.model}")
    
    # 创建API客户端
    try:
        client = APIClientFactory.create_client(provider_config)
        await client.initialize()
        print(f"✅ API客户端初始化成功")
        
        # 测试prompt
        test_prompt = """作为医学专家，请回答以下问题：

问题: NLRC3缺失如何影响PBMC中的细胞因子产生？

相关证据:
- NLRC3是负调节因子，抑制PI3K-AKT和NF-κB信号通路
- 缺失NLRC3导致炎症通路过度激活
- IL-1β和TNF等促炎细胞因子水平显著升高

请用中文简洁回答（50-100字）："""

        print(f"📝 测试prompt长度: {len(test_prompt)} 字符")
        
        # 调用generate_medical_answer
        print("🚀 开始调用generate_medical_answer...")
        
        try:
            result = await client.generate_medical_answer(test_prompt, lang="zh")
            
            if result:
                print("✅ API调用成功!")
                print(f"📄 返回结果长度: {len(result)} 字符")
                print(f"📄 返回内容: {result[:200]}..." if len(result) > 200 else f"📄 返回内容: {result}")
            else:
                print("⚠️ API调用成功但返回空结果")
                
        except Exception as api_error:
            print(f"❌ API调用失败: {type(api_error).__name__}: {api_error}")
            import traceback
            traceback.print_exc()
            
        finally:
            await client.cleanup()
            print("🧹 API客户端清理完成")
            
    except Exception as e:
        print(f"❌ API客户端创建/初始化失败: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(test_generate_medical_answer())