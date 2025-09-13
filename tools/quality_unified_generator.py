#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
统一高质量Alpaca生成器 - 消除质量分化问题

核心原则：
1. 强制使用LLM生成，彻底消除机械回退
2. 严格的质量阈值，宁缺毋滥
3. 智能重试机制，确保API调用成功
4. 多维度质量评估，过滤低质量输出

Author: Claude Code Assistant
Date: 2025-09-10
"""

import os
import sys
import json
import asyncio
import logging
from pathlib import Path
from typing import Dict, Any, List, Optional, Tuple
from dataclasses import dataclass

# 质量控制配置
@dataclass
class QualityConfig:
    """质量控制配置"""
    min_think_length: int = 800      # <think>块最小长度（字符）
    min_answer_length: int = 200     # 答案最小长度（字符）
    max_retries: int = 5             # API调用最大重试次数
    quality_score_threshold: float = 0.8  # 质量评分阈值
    mandatory_keywords: List[str] = None  # 必须包含的关键词
    forbidden_patterns: List[str] = None  # 禁止的模板化模式
    
    def __post_init__(self):
        if self.mandatory_keywords is None:
            self.mandatory_keywords = [
                "Problem Deconstruction", "Evidence Appraisal", "Mechanistic Reasoning",
                "Alternatives & Discriminating Tests", "Synthesis & Limits"
            ]
        if self.forbidden_patterns is None:
            self.forbidden_patterns = [
                "Based on the general principles",
                "This is a typical",
                "According to conventional understanding",
                "基于一般原理",
                "这是一个典型的",
                "根据常规理解"
            ]

class QualityUnifiedGenerator:
    """统一高质量生成器"""
    
    def __init__(self, config: QualityConfig = None):
        self.config = config or QualityConfig()
        self.logger = self._setup_logger()
        self.api_client = None
        self.failed_samples = []  # 记录失败样本用于分析
        
    def _setup_logger(self) -> logging.Logger:
        """设置日志系统"""
        logger = logging.getLogger("QualityUnifiedGenerator")
        logger.setLevel(logging.INFO)
        
        if not logger.handlers:
            handler = logging.StreamHandler()
            formatter = logging.Formatter(
                '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
            )
            handler.setFormatter(formatter)
            logger.addHandler(handler)
            
        return logger
    
    async def _initialize_api_client(self):
        """初始化API客户端 - 确保连接稳定"""
        try:
            from src.api_client import APIClientFactory
            from src.config import load_config
            
            config = load_config()
            self.api_client = APIClientFactory.create_client(config.provider_config)
            
            # 连接测试
            test_result = await self._test_api_connection()
            if not test_result:
                raise Exception("API连接测试失败")
                
            self.logger.info("✅ API客户端初始化成功")
            return True
            
        except Exception as e:
            self.logger.error(f"❌ API客户端初始化失败: {e}")
            return False
    
    async def _test_api_connection(self) -> bool:
        """测试API连接"""
        try:
            test_prompt = "Test connection: respond with 'OK'"
            response = await self.api_client.generate_questions(test_prompt)
            return response is not None
        except Exception as e:
            self.logger.error(f"API连接测试失败: {e}")
            return False
    
    async def _robust_llm_generate(self, prompt: str, max_retries: int = None) -> Optional[str]:
        """强健的LLM生成 - 多次重试确保成功"""
        max_retries = max_retries or self.config.max_retries
        
        for attempt in range(1, max_retries + 1):
            try:
                self.logger.info(f"🔄 LLM生成尝试 {attempt}/{max_retries}")
                
                # 使用API客户端生成
                result = await self.api_client.generate_questions(prompt)
                
                if result and len(result.strip()) > 50:
                    self.logger.info(f"✅ LLM生成成功 - 长度: {len(result)} 字符")
                    return result.strip()
                else:
                    self.logger.warning(f"⚠️ 生成结果质量不足: 长度 {len(result) if result else 0}")
                    
            except Exception as e:
                self.logger.warning(f"⚠️ LLM生成尝试 {attempt} 失败: {type(e).__name__}: {e}")
                
                # 指数退避重试
                if attempt < max_retries:
                    wait_time = (2 ** attempt)
                    self.logger.info(f"⏳ 等待 {wait_time} 秒后重试...")
                    await asyncio.sleep(wait_time)
        
        self.logger.error(f"❌ LLM生成彻底失败，{max_retries} 次尝试均失败")
        return None
    
    def _evaluate_quality(self, think_block: str, answer: str, question: str) -> Dict[str, Any]:
        """多维度质量评估"""
        
        quality_metrics = {
            "length_check": False,
            "keyword_check": False,
            "template_check": False,
            "coherence_check": False,
            "total_score": 0.0,
            "detailed_feedback": []
        }
        
        # 1. 长度检查
        think_len = len(think_block)
        answer_len = len(answer)
        
        if think_len >= self.config.min_think_length and answer_len >= self.config.min_answer_length:
            quality_metrics["length_check"] = True
            quality_metrics["total_score"] += 0.3
        else:
            quality_metrics["detailed_feedback"].append(
                f"长度不足: think={think_len}(需要≥{self.config.min_think_length}), "
                f"answer={answer_len}(需要≥{self.config.min_answer_length})"
            )
        
        # 2. 关键词检查（确保有结构化推理）
        found_keywords = []
        for keyword in self.config.mandatory_keywords:
            if keyword.lower() in think_block.lower():
                found_keywords.append(keyword)
        
        if len(found_keywords) >= 3:  # 至少包含3个结构化推理关键词
            quality_metrics["keyword_check"] = True
            quality_metrics["total_score"] += 0.3
        else:
            quality_metrics["detailed_feedback"].append(
                f"结构化推理关键词不足: 找到{len(found_keywords)}/5个 {found_keywords}"
            )
        
        # 3. 模板化检查（确保非模板化）
        template_violations = []
        for pattern in self.config.forbidden_patterns:
            if pattern.lower() in think_block.lower() or pattern.lower() in answer.lower():
                template_violations.append(pattern)
        
        if len(template_violations) == 0:
            quality_metrics["template_check"] = True
            quality_metrics["total_score"] += 0.2
        else:
            quality_metrics["detailed_feedback"].append(
                f"发现模板化模式: {template_violations}"
            )
        
        # 4. 连贯性检查（think和answer的相关性）
        # 简化版：检查answer是否引用了think中的关键内容
        think_keywords = set(think_block.lower().split())
        answer_keywords = set(answer.lower().split())
        overlap = len(think_keywords.intersection(answer_keywords))
        
        if overlap > 20:  # 至少20个共同词汇
            quality_metrics["coherence_check"] = True
            quality_metrics["total_score"] += 0.2
        else:
            quality_metrics["detailed_feedback"].append(
                f"思考与答案关联度不足: 共同词汇仅{overlap}个"
            )
        
        # 计算最终得分
        quality_metrics["passed"] = quality_metrics["total_score"] >= self.config.quality_score_threshold
        
        return quality_metrics
    
    def _build_premium_think_prompt(self, question: str, evidence: List[str], 
                                   knowledge_concepts: List[str], lang: str = "en") -> str:
        """构建高级思考过程生成prompt"""
        
        evidence_text = "\n".join([f"Evidence {i+1}: {ev}" for i, ev in enumerate(evidence[:5])])
        concepts_text = ", ".join(knowledge_concepts[:10]) if knowledge_concepts else "N/A"
        
        if lang == "zh":
            prompt = f"""
您是一位顶级的医学研究专家，专门从事PBMC和免疫细胞研究。请针对以下问题进行深度专业分析。

问题: {question}

可用证据:
{evidence_text}

相关概念: {concepts_text}

要求: 请生成一个完整的<think>推理过程块，必须包含以下5个结构化步骤：

1. **Problem Deconstruction**: 将问题拆解为具体的研究要点
2. **Evidence Appraisal**: 仔细评估每个证据的可靠性和相关性
3. **Mechanistic Reasoning**: 基于分子机制进行逻辑推导
4. **Alternatives & Discriminating Tests**: 考虑替代解释和区分性实验
5. **Synthesis & Limits**: 综合分析并指出研究局限性

每个步骤都必须：
- 基于具体证据进行分析
- 体现专业的医学和分子生物学知识
- 逻辑严谨，避免空泛的模板语言
- 长度充分，详细论证（总长度应≥800字符）

请直接输出<think>块内容，不要有任何前缀：
"""
        else:
            prompt = f"""
You are a top-tier medical research expert specializing in PBMC and immune cell research. Please provide an in-depth professional analysis for the following question.

Question: {question}

Available Evidence:
{evidence_text}

Related Concepts: {concepts_text}

Requirement: Generate a complete <think> reasoning block that MUST include these 5 structured steps:

1. **Problem Deconstruction**: Break down the question into specific research points
2. **Evidence Appraisal**: Carefully evaluate the reliability and relevance of each evidence
3. **Mechanistic Reasoning**: Perform logical deduction based on molecular mechanisms
4. **Alternatives & Discriminating Tests**: Consider alternative explanations and discriminating experiments
5. **Synthesis & Limits**: Synthesize analysis and indicate research limitations

Each step must:
- Analyze based on specific evidence
- Demonstrate professional medical and molecular biology knowledge
- Be logically rigorous, avoiding generic template language
- Be sufficiently detailed with thorough argumentation (total length should be ≥800 characters)

Please output the <think> block content directly without any prefix:
"""
        return prompt
    
    def _build_premium_answer_prompt(self, question: str, think_block: str, 
                                   evidence: List[str], lang: str = "en") -> str:
        """构建高级答案生成prompt"""
        
        if lang == "zh":
            prompt = f"""
基于以下深度思考过程，请生成一个专业、全面的最终答案。

问题: {question}

思考过程:
{think_block}

要求:
1. 答案必须严格基于上述思考过程的结论
2. 结构化呈现，包含：
   - 核心发现/结论
   - 支持证据
   - 机制解释
   - 实验建议（如适用）
   - 临床意义（如适用）
3. 使用专业医学术语，避免模板化语言
4. 长度充分（≥200字符），信息量丰富
5. 可以包含表格、图表描述或结构化数据

请直接输出答案内容：
"""
        else:
            prompt = f"""
Based on the following in-depth thinking process, please generate a professional, comprehensive final answer.

Question: {question}

Thinking Process:
{think_block}

Requirements:
1. Answer MUST be strictly based on conclusions from the above thinking process
2. Structured presentation including:
   - Core findings/conclusions
   - Supporting evidence
   - Mechanistic explanations
   - Experimental suggestions (if applicable)
   - Clinical implications (if applicable)
3. Use professional medical terminology, avoid template language
4. Sufficient length (≥200 characters) with rich information content
5. May include tables, chart descriptions, or structured data

Please output the answer content directly:
"""
        return prompt
    
    async def generate_high_quality_sample(self, question: str, evidence: List[str],
                                         knowledge_concepts: List[str] = None,
                                         doc_name: str = "", lang: str = "en") -> Optional[Dict[str, Any]]:
        """生成高质量样本 - 核心方法"""
        
        self.logger.info(f"🚀 开始生成高质量样本: {question[:50]}...")
        
        if not self.api_client:
            if not await self._initialize_api_client():
                self.logger.error("❌ 无法初始化API客户端，跳过此样本")
                return None
        
        # 1. 生成思考过程
        think_prompt = self._build_premium_think_prompt(question, evidence, knowledge_concepts or [], lang)
        think_block = await self._robust_llm_generate(think_prompt)
        
        if not think_block:
            self.logger.error("❌ 思考过程生成失败")
            return None
        
        # 2. 生成答案
        answer_prompt = self._build_premium_answer_prompt(question, think_block, evidence, lang)
        answer = await self._robust_llm_generate(answer_prompt)
        
        if not answer:
            self.logger.error("❌ 答案生成失败") 
            return None
        
        # 3. 质量评估
        quality_metrics = self._evaluate_quality(think_block, answer, question)
        
        if not quality_metrics["passed"]:
            self.logger.warning(f"⚠️ 质量检查失败: {quality_metrics['detailed_feedback']}")
            
            # 记录失败样本用于分析
            failed_sample = {
                "question": question,
                "doc_name": doc_name,
                "think_block": think_block,
                "answer": answer,
                "quality_metrics": quality_metrics,
                "timestamp": str(asyncio.get_event_loop().time())
            }
            self.failed_samples.append(failed_sample)
            
            return None
        
        # 4. 构建最终输出
        output_field = f"question: {question}\n<think>{think_block}</think>\nanswer: {answer}"
        
        result = {
            "instruction": question.strip(),
            "input": "",
            "output": output_field,
            "quality_metrics": quality_metrics,
            "doc_name": doc_name,
            "generation_method": "unified_high_quality"
        }
        
        self.logger.info(f"✅ 高质量样本生成成功 (质量得分: {quality_metrics['total_score']:.2f})")
        return result

# 配置导出
def create_quality_config() -> QualityConfig:
    """创建质量配置"""
    return QualityConfig(
        min_think_length=800,
        min_answer_length=200,
        max_retries=5,
        quality_score_threshold=0.8
    )

# 主要接口
async def generate_quality_unified_alpaca(questions_file: str, output_file: str, 
                                        config: QualityConfig = None) -> Dict[str, Any]:
    """统一高质量Alpaca生成的主接口"""
    
    generator = QualityUnifiedGenerator(config)
    results = []
    failed_count = 0
    
    # 读取问题文件
    with open(questions_file, 'r', encoding='utf-8') as f:
        for line_num, line in enumerate(f, 1):
            try:
                record = json.loads(line.strip())
                question = record.get("question", "")
                evidence = record.get("evidence", [])
                knowledge_concepts = record.get("knowledge_concepts", [])
                doc_name = record.get("doc_name", f"unknown_{line_num}")
                
                result = await generator.generate_high_quality_sample(
                    question, evidence, knowledge_concepts, doc_name
                )
                
                if result:
                    results.append(result)
                else:
                    failed_count += 1
                    
            except Exception as e:
                logging.error(f"处理第{line_num}行失败: {e}")
                failed_count += 1
    
    # 保存结果
    with open(output_file, 'w', encoding='utf-8') as f:
        for result in results:
            json.dump(result, f, ensure_ascii=False)
            f.write('\n')
    
    # 保存失败样本分析
    failed_file = output_file.replace('.jsonl', '_failed_analysis.json')
    with open(failed_file, 'w', encoding='utf-8') as f:
        json.dump({
            "total_processed": len(results) + failed_count,
            "successful": len(results),
            "failed": failed_count,
            "success_rate": len(results) / (len(results) + failed_count) if (len(results) + failed_count) > 0 else 0,
            "failed_samples": generator.failed_samples
        }, f, ensure_ascii=False, indent=2)
    
    return {
        "successful": len(results),
        "failed": failed_count,
        "output_file": output_file,
        "failed_analysis_file": failed_file
    }

if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="统一高质量Alpaca生成器")
    parser.add_argument("--input", required=True, help="输入问题文件")
    parser.add_argument("--output", required=True, help="输出文件")
    parser.add_argument("--lang", default="en", choices=["en", "zh"], help="生成语言")
    
    args = parser.parse_args()
    
    config = create_quality_config()
    result = asyncio.run(generate_quality_unified_alpaca(args.input, args.output, config))
    
    print(f"✅ 生成完成:")
    print(f"   成功: {result['successful']}")
    print(f"   失败: {result['failed']}")  
    print(f"   输出文件: {result['output_file']}")
    print(f"   失败分析: {result['failed_analysis_file']}")