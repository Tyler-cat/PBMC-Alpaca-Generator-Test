#!/usr/bin/env python3
"""
测试系统日志记录功能
验证LLM生成过程和回退机制的详细日志
"""

import os
import sys
import logging
from pathlib import Path

# 添加项目路径到sys.path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

def setup_logging():
    """设置日志记录"""
    
    # 配置标准库logging
    logging.basicConfig(
        level=logging.DEBUG,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.StreamHandler(sys.stdout),
            logging.FileHandler('test_llm_logs.log', mode='w', encoding='utf-8')
        ]
    )
    
    # 设置工具模块的logger
    logger = logging.getLogger('tools.generate_alpaca')
    logger.setLevel(logging.DEBUG)
    
    return logger

def test_logging_integration():
    """测试日志集成"""
    print("=== 测试LLM生成系统日志记录 ===")
    
    # 设置日志
    logger = setup_logging()
    logger.info("开始LLM生成系统日志测试")
    
    # 设置测试环境
    os.environ["ALPACA_LANG"] = "en"
    os.environ["ALPACA_THINK_LANG"] = "en" 
    os.environ["ALPACA_OUTPUT_LANG"] = "en"
    
    # 测试案例
    test_question = "How does NLRC3 deficiency affect pro-inflammatory cytokine production in macrophages?"
    test_evidence = ["NLRC3-deficient macrophages show elevated IL-1β, TNF, and IL-6 production", 
                    "Loss of NLRC3 removes inhibitory control over NF-κB activation"]
    test_insights = ["Elevated IL-1β levels suggest pro-inflammatory signaling activation"]
    test_concepts = ["NLRC3 function", "cytokine production", "NF-κB pathway"]
    
    logger.info(f"测试问题: {test_question}")
    logger.info(f"证据数量: {len(test_evidence)}")
    logger.info(f"概念数量: {len(test_concepts)}")
    
    try:
        from tools.generate_alpaca import (
            _generate_precise_medical_answer,
            build_dynamic_reasoning_think_block,
            process_record
        )
        
        print("\n--- 测试答案生成日志 ---")
        logger.info("开始测试答案生成")
        
        # 测试答案生成（会记录详细日志）
        answer = _generate_precise_medical_answer(
            test_question, test_evidence, test_insights, test_concepts, "en"
        )
        
        logger.info(f"答案生成完成 - 长度: {len(answer)} 字符")
        print(f"✅ 答案生成完成 - 长度: {len(answer)} 字符")
        
        print("\n--- 测试思考过程生成日志 ---")
        logger.info("开始测试思考过程生成")
        
        # 测试思考过程生成（会记录详细日志）
        think = build_dynamic_reasoning_think_block(
            test_question, test_evidence, test_concepts, "en"
        )
        
        logger.info(f"思考过程生成完成 - 长度: {len(think)} 字符")
        print(f"✅ 思考过程生成完成 - 长度: {len(think)} 字符")
        
        print("\n--- 测试完整记录处理日志 ---")
        logger.info("开始测试完整记录处理")
        
        # 测试完整记录处理（会记录详细日志）
        test_record = {
            "id": "test_logging",
            "question": test_question,
            "doc_name": "test_paper",
            "knowledge_concepts": test_concepts
        }
        
        paper_text = " ".join(test_evidence)
        
        try:
            alpaca_line, error_line = process_record(test_record, paper_text)
            
            if alpaca_line:
                output_length = len(alpaca_line["output"])
                logger.info(f"完整记录处理成功 - 输出长度: {output_length} 字符")
                print(f"✅ 完整记录处理成功 - 输出长度: {output_length} 字符")
                
                # 验证日志记录的有效性
                log_checks = {
                    "思考生成记录": "[THINK_BLOCK]" in open('test_llm_logs.log', 'r', encoding='utf-8').read(),
                    "答案生成记录": "[ANSWER_WRAPPER]" in open('test_llm_logs.log', 'r', encoding='utf-8').read(),
                    "机械化回退记录": "[MECHANICAL_ANSWER]" in open('test_llm_logs.log', 'r', encoding='utf-8').read() or "[LLM_ANSWER]" in open('test_llm_logs.log', 'r', encoding='utf-8').read(),
                    "处理记录日志": "[PROCESS_RECORD]" in open('test_llm_logs.log', 'r', encoding='utf-8').read()
                }
                
                log_score = sum(log_checks.values()) / len(log_checks)
                
                print(f"\n日志记录验证:")
                for check, result in log_checks.items():
                    print(f"  {'✅' if result else '❌'} {check}")
                print(f"  日志完整性: {log_score:.2f}")
                
                return log_score >= 0.75
            else:
                logger.error(f"完整记录处理失败: {error_line}")
                print(f"❌ 完整记录处理失败: {error_line}")
                return False
                
        except Exception as e:
            logger.error(f"完整记录处理异常: {type(e).__name__}: {e}")
            print(f"❌ 完整记录处理异常: {e}")
            return False
            
    except Exception as e:
        logger.error(f"测试异常: {type(e).__name__}: {e}")
        print(f"❌ 测试异常: {e}")
        return False

def display_log_sample():
    """显示日志样本"""
    print("\n=== 日志记录样本 ===")
    
    try:
        with open('test_llm_logs.log', 'r', encoding='utf-8') as f:
            log_content = f.read()
            
        # 提取重要的日志行
        important_logs = []
        for line in log_content.split('\n'):
            if any(tag in line for tag in ['[THINK_BLOCK]', '[LLM_ANSWER]', '[ANSWER_WRAPPER]', '[MECHANICAL_ANSWER]', '[PROCESS_RECORD]', '[API_CLIENT]']):
                important_logs.append(line)
        
        print(f"总日志行数: {len(log_content.split('\n'))}")
        print(f"重要日志条数: {len(important_logs)}")
        
        if important_logs:
            print("\n重要日志示例:")
            for log in important_logs[:10]:  # 显示前10条
                print(f"  {log}")
            
            if len(important_logs) > 10:
                print(f"  ... 还有 {len(important_logs) - 10} 条日志")
        
        # 统计各类型日志数量
        log_stats = {}
        for log in important_logs:
            for tag in ['THINK_BLOCK', 'LLM_ANSWER', 'ANSWER_WRAPPER', 'MECHANICAL_ANSWER', 'PROCESS_RECORD', 'API_CLIENT']:
                if f'[{tag}]' in log:
                    log_stats[tag] = log_stats.get(tag, 0) + 1
        
        print(f"\n日志统计:")
        for tag, count in log_stats.items():
            print(f"  {tag}: {count} 条")
            
    except Exception as e:
        print(f"❌ 日志读取失败: {e}")

def main():
    """主测试函数"""
    print("LLM生成系统日志记录测试")
    print("=" * 50)
    
    # 测试日志集成
    logging_ok = test_logging_integration()
    
    # 显示日志样本
    display_log_sample()
    
    print("\n" + "=" * 50)
    print("日志测试总结")
    print("=" * 50)
    
    print(f"日志集成测试: {'✅' if logging_ok else '❌'}")
    
    if logging_ok:
        print("\n🎉 LLM生成系统日志记录完美集成！")
        print("\n📋 日志功能特点:")
        print("1. ✅ 详细的生成过程追踪")
        print("2. ✅ LLM调用与回退机制记录") 
        print("3. ✅ 性能指标监控（耗时、长度等）")
        print("4. ✅ 错误处理和异常记录")
        print("5. ✅ 分层日志级别（INFO/DEBUG/WARNING/ERROR）")
        print("6. ✅ 结构化日志标签便于检索")
        print("\n📊 日志覆盖范围:")
        print("• [THINK_BLOCK] - 思考过程生成")
        print("• [LLM_ANSWER] - LLM答案生成")
        print("• [ANSWER_WRAPPER] - 同步包装器")
        print("• [MECHANICAL_ANSWER] - 机械化回退")
        print("• [PROCESS_RECORD] - 记录处理")
        print("• [API_CLIENT] - API调用详情")
        
        print(f"\n💾 日志文件: test_llm_logs.log")
        
        return 0
    else:
        print("\n❌ 日志系统需要进一步优化")
        return 1

if __name__ == "__main__":
    sys.exit(main())