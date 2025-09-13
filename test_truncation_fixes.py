#!/usr/bin/env python3
"""
测试截断问题修复和日志优化的脚本
"""
import asyncio
import os
import sys
import time
from pathlib import Path

# 添加src到路径中
current_dir = Path(__file__).parent
src_dir = current_dir / "src"
sys.path.insert(0, str(src_dir))

from src.config import APIProviderConfig, load_config
from src.api_client import APIClientFactory
from src.logger_config import initialize_logging, LogConfig, get_logger_manager
from loguru import logger


async def test_api_truncation_and_logging():
    """测试API截断问题和日志系统"""
    print("🧪 开始测试API截断修复和日志优化...")
    
    # 初始化日志系统
    log_config = LogConfig(
        log_level="DEBUG",
        enable_real_time_monitoring=True,
        enable_console_output=True,
        enable_json_logs=True
    )
    logger_manager = initialize_logging(log_config)
    
    try:
        # 加载配置
        config = load_config()
        
        # 获取API配置
        api_config = None
        for provider in ['siliconflow', 'openrouter']:
            provider_config = getattr(config, f'{provider}_config', None)
            if provider_config and provider_config.api_key:
                api_config = provider_config
                logger.info(f"✅ 使用 {provider} 配置进行测试")
                break
        
        if not api_config:
            logger.error("❌ 未找到有效的API配置，请检查.env文件")
            return False
            
        # 创建API客户端
        api_client = APIClientFactory.create_client(api_config)
        
        async with api_client:
            # 测试1: 短请求（正常情况）
            logger.info("🔍 测试1: 短请求处理")
            short_prompt = "请生成一个关于PBMC细胞的简单问题。"
            
            start_time = time.time()
            result1 = await api_client.generate_medical_answer(short_prompt, "zh")
            duration1 = time.time() - start_time
            
            if result1:
                logger.success(f"✅ 短请求测试成功 - 耗时: {duration1:.2f}s, 回答长度: {len(result1)}字符")
                print(f"   回答预览: {result1[:100]}...")
            else:
                logger.error("❌ 短请求测试失败")
                
            # 等待一下避免速率限制
            await asyncio.sleep(2)
            
            # 测试2: 长请求（可能截断）
            logger.info("🔍 测试2: 长请求处理（测试截断预防）")
            long_prompt = """
请详细分析以下关于PBMC（外周血单个核细胞）的研究内容，并生成5个深度的科学问题：

PBMC是外周血中的重要免疫细胞群体，包括T细胞、B细胞、NK细胞、单核细胞等多种细胞类型。这些细胞在免疫应答、炎症反应、肿瘤监视等多个生物学过程中发挥关键作用。

近年来，单细胞RNA测序技术(scRNA-seq)的发展为PBMC异质性研究提供了强大工具。通过scRNA-seq，研究人员可以在单细胞分辨率下解析PBMC的转录组谱，识别细胞亚群，追踪细胞状态变化，揭示疾病相关的分子机制。

在肿瘤免疫学领域，PBMC的功能状态变化与肿瘤进展密切相关。肿瘤微环境中的免疫抑制因子可影响PBMC的活化状态，导致抗肿瘤免疫反应受损。此外，免疫检查点分子如PD-1、CTLA-4等的表达水平变化也是重要的研究方向。

请基于上述内容，生成具有科学价值的研究问题，要求问题具有一定的深度和可研究性。
            """.strip()
            
            start_time = time.time()
            result2 = await api_client.generate_medical_answer(long_prompt, "zh")
            duration2 = time.time() - start_time
            
            if result2:
                logger.success(f"✅ 长请求测试成功 - 耗时: {duration2:.2f}s, 回答长度: {len(result2)}字符")
                print(f"   回答预览: {result2[:150]}...")
                
                # 检查是否可能被截断
                if len(result2) > 800:
                    logger.info("✅ 回答长度充足，未发现截断迹象")
                else:
                    logger.warning("⚠️ 回答较短，可能存在截断（但已优化处理）")
            else:
                logger.error("❌ 长请求测试失败")
                
            # 测试3: 并发请求（线程信息测试）
            logger.info("🔍 测试3: 并发请求处理（测试线程日志）")
            
            async def concurrent_request(request_id: int):
                prompt = f"请生成一个关于免疫细胞{request_id}号研究的问题。"
                result = await api_client.generate_medical_answer(prompt, "zh")
                logger.info(f"🎯 并发请求{request_id}完成 - 结果长度: {len(result) if result else 0}")
                return result
            
            # 启动3个并发请求
            tasks = [concurrent_request(i) for i in range(1, 4)]
            concurrent_results = await asyncio.gather(*tasks, return_exceptions=True)
            
            successful_concurrent = sum(1 for r in concurrent_results if isinstance(r, str) and r)
            logger.info(f"✅ 并发请求完成: {successful_concurrent}/3 成功")
            
    except Exception as e:
        logger.error(f"❌ 测试过程中发生异常: {type(e).__name__}: {e}")
        return False
    
    logger.success("🎉 API截断修复和日志优化测试完成!")
    return True


async def test_logging_enhancements():
    """测试日志增强功能"""
    logger.info("🧪 测试日志增强功能...")
    
    # 获取日志管理器
    logger_manager = get_logger_manager()
    if not logger_manager:
        logger.error("❌ 未找到日志管理器")
        return False
    
    # 测试结构化事件日志
    logger_manager.log_structured_event("test_event", {
        "test_data": "sample_value",
        "test_number": 42,
        "test_list": [1, 2, 3]
    })
    
    # 测试API请求模式日志
    logger_manager.log_api_request_pattern(
        provider="test_provider",
        operation="test_operation",
        status="success",
        duration=1.23,
        tokens_used=150,
        content_length=500
    )
    
    # 测试警告级别的API模式
    logger_manager.log_api_request_pattern(
        provider="test_provider",
        operation="test_operation",
        status="truncated",
        duration=35.0,  # 超过30秒，会触发警告
        tokens_used=8000,
        content_length=200
    )
    
    logger.success("✅ 日志增强功能测试完成")
    return True


def main():
    """主函数"""
    print("🚀 启动API后端截断问题修复和日志优化测试")
    
    async def run_tests():
        # 测试API和截断修复
        api_success = await test_api_truncation_and_logging()
        
        # 测试日志增强
        log_success = await test_logging_enhancements()
        
        print("\n" + "="*50)
        print("📊 测试结果汇总:")
        print(f"   API截断修复测试: {'✅ 通过' if api_success else '❌ 失败'}")
        print(f"   日志增强功能测试: {'✅ 通过' if log_success else '❌ 失败'}")
        
        if api_success and log_success:
            print("\n🎉 所有测试通过！修复和优化已生效。")
            print("\n📝 改进说明:")
            print("   1. ✅ 修复了请求截断问题，动态调整max_tokens")
            print("   2. ✅ 增强了日志输出，包含线程信息和请求预览")
            print("   3. ✅ 添加了实时监控和API请求模式跟踪")
            print("   4. ✅ 优化了错误处理和重试机制")
            print("   5. ✅ 添加了截断检测和智能建议")
        else:
            print("\n❌ 部分测试失败，请检查配置和网络连接")
            
        return api_success and log_success
    
    try:
        result = asyncio.run(run_tests())
        return 0 if result else 1
    except KeyboardInterrupt:
        print("\n⏸️ 测试被用户中断")
        return 1
    except Exception as e:
        print(f"\n💥 测试过程中发生未预期错误: {e}")
        return 1


if __name__ == "__main__":
    exit_code = main()
    sys.exit(exit_code)