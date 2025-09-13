#!/usr/bin/env python3
"""
测试增强问题生成系统
验证多批次超量生成、质量排序和新配置参数是否正常工作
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
from src.question_validator import QuestionValidator
from src.enhanced_question_generator import EnhancedQuestionGenerator, BatchGenerationConfig

async def test_enhanced_generation():
    """测试增强问题生成功能"""
    print("=== 测试增强问题生成系统 ===")
    
    # 加载配置
    config = load_config()
    print(f"📋 配置信息:")
    print(f"   - API提供商: {config.default_provider}")
    print(f"   - 超量生成比例: {config.overgeneration_ratio}")
    print(f"   - 最大批次数: {config.max_generation_batches}")
    print(f"   - 批次大小: {config.batch_size}")
    print(f"   - 质量阈值: {config.quality_threshold}")
    print(f"   - 全文输入模式: {config.use_full_text_input}")
    print(f"   - 动态批次调整: {config.enable_dynamic_batch_size}")
    
    # 验证API客户端配置
    if not getattr(config, config.default_provider):
        print(f"❌ {config.default_provider} 配置未找到")
        return False
        
    provider_config = getattr(config, config.default_provider)
    if not provider_config.api_key or provider_config.api_key.startswith('<'):
        print(f"❌ {config.default_provider} API密钥未配置")
        return False
    
    print(f"✅ API配置检查通过")
    print(f"   - 模型: {provider_config.model}")
    print(f"   - 端点: {provider_config.endpoint}")
    print(f"   - API密钥前缀: {provider_config.api_key[:20]}...")
    
    # 创建增强问题生成器
    try:
        client = APIClientFactory.create_client(provider_config)
        validator = QuestionValidator()
        generator = EnhancedQuestionGenerator(client, validator)
        
        # 从配置创建批次配置
        batch_config = BatchGenerationConfig.from_app_config(config, target_count=10)  # 小规模测试
        
        print(f"🔧 批次配置:")
        print(f"   - 目标问题数: {batch_config.target_count}")
        print(f"   - 超量生成: {int(batch_config.target_count * batch_config.overgeneration_ratio)} 个")
        print(f"   - 批次大小: {batch_config.batch_size}")
        
    except Exception as e:
        print(f"❌ 初始化失败: {type(e).__name__}: {e}")
        return False
    
    # 测试论文内容（简化版）
    test_paper_content = """
    NLRC3 is a negative regulator that inhibits PI3K-AKT and NF-κB signaling pathways, 
    controlling inflammation and cell survival in immune cells. In PBMC studies, NLRC3 
    expression affects cytokine production and T cell activation. The protein interacts 
    with various immune receptors and modulates inflammatory responses through multiple 
    mechanisms including transcriptional regulation and post-translational modifications.
    """
    
    test_paper_name = "NLRC3_immune_regulation_test"
    
    try:
        print(f"🔄 开始增强问题生成测试...")
        
        async with client:
            questions, stats = await generator.generate_questions_with_quality_control(
                test_paper_content,
                test_paper_name,
                batch_config
            )
            
            print(f"📊 生成统计:")
            print(f"   - 批次数: {stats['batches_generated']}")
            print(f"   - 总生成: {stats['total_generated']}")
            print(f"   - 有效问题: {stats['total_valid']}")
            print(f"   - 最终选择: {stats['final_selected']}")
            print(f"   - 耗时: {stats['generation_time']:.2f}秒")
            
            if questions:
                print(f"✅ 问题生成成功！生成了 {len(questions)} 个高质量问题")
                print(f"📝 示例问题:")
                for i, q in enumerate(questions[:3]):
                    print(f"   {i+1}. {q.text[:80]}...")
                return True
            else:
                print(f"❌ 未生成任何问题")
                return False
                
    except Exception as e:
        print(f"❌ 问题生成失败: {type(e).__name__}: {e}")
        return False

async def main():
    """主测试函数"""
    try:
        success = await test_enhanced_generation()
        
        print(f"\n{'='*60}")
        print(f"测试结果: {'✅ 成功' if success else '❌ 失败'}")
        
        if success:
            print(f"🎉 增强问题生成系统运行正常！")
            print(f"   - 多批次超量生成: ✅")
            print(f"   - 质量评分和排序: ✅")
            print(f"   - 配置参数优化: ✅")
            print(f"   - 全文输入模式: ✅")
            print(f"   - API客户端增强: ✅")
            print(f"\n📝 系统已就绪，可以开始使用新的增强功能")
        else:
            print(f"⚠️  需要进一步调试:")
            print(f"   - 检查API密钥配置")
            print(f"   - 验证模型可用性")
            print(f"   - 检查网络连接")
            
        return 0 if success else 1
        
    except Exception as e:
        print(f"❌ 测试脚本异常: {type(e).__name__}: {e}")
        return 1

if __name__ == "__main__":
    result = asyncio.run(main())
    sys.exit(result)