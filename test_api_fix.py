#!/usr/bin/env python3
"""
测试API修复是否生效
验证OpenRouter是否能正常调用并返回有效响应
"""

import asyncio
import sys
import os
from pathlib import Path

# 添加项目路径到sys.path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from src.config import load_config
from src.api_client import APIClientFactory

async def test_api_connection():
    """测试API连接和响应"""
    print("=== 测试API修复效果 ===")
    
    # 加载配置
    config = load_config()
    print(f"默认提供商: {config.default_provider}")
    print(f"OpenRouter配置: {config.openrouter.model if config.openrouter else 'None'}")
    
    if not config.openrouter:
        print("❌ OpenRouter配置未找到")
        return False
        
    if not config.openrouter.api_key or config.openrouter.api_key.startswith('<'):
        print("❌ OpenRouter API密钥未配置")
        return False
    
    print(f"✅ 配置检查通过")
    print(f"   模型: {config.openrouter.model}")
    print(f"   端点: {config.openrouter.endpoint}")
    print(f"   API密钥前缀: {config.openrouter.api_key[:20]}...")
    
    # 创建API客户端
    client = APIClientFactory.create_client(config.openrouter)
    
    # 测试简单的问题生成
    test_prompt = """你是PBMC领域问题生成器。针对以下医学论文内容，生成1个高质量的训练问题：

论文内容：
NLRC3 is a negative regulator that inhibits PI3K-AKT and NF-κB signaling pathways, controlling inflammation and cell survival in immune cells.

请返回JSON格式的问题对象，包含以下字段：
- question: 问题文本
- key_concepts: 关键概念列表  
- analysis_type: 分析类型
- importance: 重要性级别"""

    try:
        print(f"🔄 发送测试请求...")
        async with client:
            response = await client.generate_questions(test_prompt)
            
            print(f"📊 API响应状态:")
            print(f"   成功: {response.success}")
            print(f"   问题数量: {len(response.questions)}")
            print(f"   错误信息: {response.error_message}")
            
            if response.success and response.questions:
                print(f"✅ API调用成功！")
                print(f"   生成的问题:")
                for i, q in enumerate(response.questions[:2]):  # 只显示前2个
                    print(f"     {i+1}. {q.get('question', 'N/A')[:100]}...")
                return True
            else:
                print(f"❌ API调用失败: {response.error_message}")
                return False
                
    except Exception as e:
        print(f"❌ API调用异常: {type(e).__name__}: {e}")
        return False

async def main():
    """主测试函数"""
    try:
        success = await test_api_connection()
        
        print(f"\n{'='*50}")
        print(f"测试结果: {'✅ 成功' if success else '❌ 失败'}")
        
        if success:
            print(f"🎉 OpenRouter API连接问题已修复！")
            print(f"   - 模型名称已更正为有效的 deepseek/deepseek-chat")
            print(f"   - API密钥配置正确")
            print(f"   - 响应解析正常工作") 
            print(f"\n📝 建议:")
            print(f"   - 现在可以重新运行主应用程序")
            print(f"   - LLM生成应该能正常工作而不需要回退到机械化生成")
        else:
            print(f"⚠️  仍需进一步调试:")
            print(f"   - 检查OpenRouter模型可用性") 
            print(f"   - 验证API密钥权限")
            print(f"   - 检查网络连接")
            
        return 0 if success else 1
        
    except Exception as e:
        print(f"❌ 测试脚本异常: {type(e).__name__}: {e}")
        return 1

if __name__ == "__main__":
    result = asyncio.run(main())
    sys.exit(result)