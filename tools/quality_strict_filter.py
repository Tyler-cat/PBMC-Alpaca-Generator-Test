#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
严格质量筛选器 - 清洗训练数据，消除模板化样本

核心功能：
1. 识别并删除模板化、低质量样本
2. 保留"黄金标准"样本
3. 生成详细的质量分析报告
4. 支持批量数据清洗

Author: Claude Code Assistant  
Date: 2025-09-10
"""

import json
import re
import logging
from pathlib import Path
from typing import Dict, List, Any, Tuple, Set
from dataclasses import dataclass, asdict
from difflib import SequenceMatcher
import hashlib

@dataclass
class QualityMetrics:
    """质量评估指标"""
    
    # 基础指标
    think_length: int = 0
    answer_length: int = 0
    total_length: int = 0
    
    # 结构化推理指标
    has_problem_deconstruction: bool = False
    has_evidence_appraisal: bool = False
    has_mechanistic_reasoning: bool = False
    has_alternatives_tests: bool = False
    has_synthesis_limits: bool = False
    structured_reasoning_score: float = 0.0
    
    # 模板化检测指标
    template_violation_count: int = 0
    template_violations: List[str] = None
    is_template: bool = False
    
    # 内容质量指标
    medical_term_density: float = 0.0
    specific_entity_count: int = 0
    reasoning_coherence_score: float = 0.0
    
    # 关联性指标
    think_answer_coherence: float = 0.0
    question_relevance_score: float = 0.0
    
    # 最终评估
    overall_quality_score: float = 0.0
    quality_grade: str = "F"  # A, B, C, D, F
    is_acceptable: bool = False
    rejection_reasons: List[str] = None
    
    def __post_init__(self):
        if self.template_violations is None:
            self.template_violations = []
        if self.rejection_reasons is None:
            self.rejection_reasons = []

class QualityAnalyzer:
    """质量分析器"""
    
    def __init__(self):
        self.logger = self._setup_logger()
        
        # 模板化检测模式
        self.template_patterns = [
            # 英文模板化模式
            r"based on the general principles",
            r"this is a typical.*analysis",
            r"according to conventional understanding",
            r"following the standard approach",
            r"using the typical methodology",
            r"as commonly observed in.*studies",
            r"the standard response.*include",
            r"typical.*characteristics.*are",
            
            # 中文模板化模式  
            r"基于一般原理",
            r"这是一个典型的.*分析",
            r"根据常规理解",
            r"按照标准方法",
            r"采用典型的方法论",
            r"在.*研究中常见的",
            r"标准响应.*包括",
            r"典型的.*特征.*是",
            
            # 通用模板化模式
            r"(.{20,})\1{2,}",  # 重复内容检测
            r"step \d+:.*step \d+:.*step \d+:",  # 机械化步骤
        ]
        
        # 结构化推理关键词
        self.reasoning_keywords = {
            "problem_deconstruction": [
                "problem deconstruction", "问题拆解", "problem analysis", "问题分析",
                "break.*down.*problem", "decompose.*question"
            ],
            "evidence_appraisal": [
                "evidence appraisal", "证据评估", "evidence evaluation", "证据分析",
                "assess.*evidence", "evaluate.*data"
            ],
            "mechanistic_reasoning": [
                "mechanistic reasoning", "机制推理", "molecular mechanism", "分子机制",
                "pathway analysis", "通路分析", "causal relationship", "因果关系"
            ],
            "alternatives_tests": [
                "alternatives.*tests", "替代.*检验", "discriminating test", "区分性实验",
                "alternative explanation", "替代解释", "control experiment", "对照实验"
            ],
            "synthesis_limits": [
                "synthesis.*limits", "综合.*局限", "limitations", "局限性",
                "research limits", "研究局限", "acknowledge.*limitations", "承认局限"
            ]
        }
        
        # 医学术语词典
        self.medical_terms = [
            "pbmc", "cytokine", "inflammation", "immune", "pathway", "protein",
            "phosphorylation", "activation", "differentiation", "proliferation",
            "macrophage", "neutrophil", "lymphocyte", "monocyte", "dendritic",
            "il-1β", "il-6", "tnf", "nf-κb", "pi3k", "akt", "mtor", "stat3",
            "toll-like", "receptor", "ligand", "signaling", "transcription",
            "mrna", "expression", "regulation", "inhibitor", "biomarker"
        ]
    
    def _setup_logger(self):
        """设置日志系统"""
        logger = logging.getLogger("QualityAnalyzer")
        logger.setLevel(logging.INFO)
        
        if not logger.handlers:
            handler = logging.StreamHandler()
            formatter = logging.Formatter(
                '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
            )
            handler.setFormatter(formatter)
            logger.addHandler(handler)
            
        return logger
    
    def _extract_think_and_answer(self, output: str) -> Tuple[str, str]:
        """从output字段中提取think和answer部分"""
        
        # 提取<think>块
        think_match = re.search(r'<think>(.*?)</think>', output, re.DOTALL | re.IGNORECASE)
        think_content = think_match.group(1).strip() if think_match else ""
        
        # 提取answer部分（think块后的内容）
        answer_content = ""
        if think_match:
            # 获取think块之后的内容
            after_think = output[think_match.end():].strip()
            # 移除可能的"answer:"前缀
            answer_content = re.sub(r'^answer\s*:\s*', '', after_think, flags=re.IGNORECASE).strip()
        else:
            # 如果没有think块，整个output作为answer
            answer_content = output.strip()
        
        return think_content, answer_content
    
    def _detect_template_violations(self, text: str) -> Tuple[int, List[str]]:
        """检测模板化违规"""
        violations = []
        
        text_lower = text.lower()
        
        for pattern in self.template_patterns:
            matches = re.findall(pattern, text_lower, re.IGNORECASE)
            if matches:
                violations.extend([pattern] * len(matches))
        
        return len(violations), violations[:10]  # 限制返回数量
    
    def _analyze_structured_reasoning(self, think_content: str) -> Dict[str, Any]:
        """分析结构化推理质量"""
        
        results = {
            "has_problem_deconstruction": False,
            "has_evidence_appraisal": False, 
            "has_mechanistic_reasoning": False,
            "has_alternatives_tests": False,
            "has_synthesis_limits": False,
            "structured_reasoning_score": 0.0
        }
        
        think_lower = think_content.lower()
        
        # 检查每个结构化推理组件
        for component, keywords in self.reasoning_keywords.items():
            found = False
            for keyword in keywords:
                if re.search(keyword, think_lower):
                    found = True
                    break
            results[f"has_{component}"] = found
            if found:
                results["structured_reasoning_score"] += 0.2
        
        return results
    
    def _calculate_medical_term_density(self, text: str) -> float:
        """计算医学术语密度"""
        text_lower = text.lower()
        words = re.findall(r'\b\w+\b', text_lower)
        
        if not words:
            return 0.0
        
        medical_word_count = sum(1 for word in words if word in self.medical_terms)
        return medical_word_count / len(words)
    
    def _count_specific_entities(self, text: str) -> int:
        """计算具体实体数量"""
        text_lower = text.lower()
        
        # 具体实体模式
        entity_patterns = [
            r'\b[A-Z]{2,}\b',  # 大写缩写词
            r'\b\d+\.?\d*\s*(?:μg|mg|ml|mm|%|fold|times)\b',  # 数值+单位
            r'\bp\d+\b',  # 蛋白质位点
            r'\b\w+(?:-\d+[αβγδε]?)\b',  # 分子名称
        ]
        
        entity_count = 0
        for pattern in entity_patterns:
            matches = re.findall(pattern, text)
            entity_count += len(matches)
        
        return entity_count
    
    def _calculate_coherence(self, think_content: str, answer_content: str) -> float:
        """计算思考与答案的连贯性"""
        
        # 提取关键词
        think_words = set(re.findall(r'\b\w{4,}\b', think_content.lower()))
        answer_words = set(re.findall(r'\b\w{4,}\b', answer_content.lower()))
        
        if not think_words or not answer_words:
            return 0.0
        
        # 计算Jaccard相似度
        intersection = len(think_words.intersection(answer_words))
        union = len(think_words.union(answer_words))
        
        return intersection / union if union > 0 else 0.0
    
    def _calculate_question_relevance(self, question: str, output_content: str) -> float:
        """计算输出与问题的相关性"""
        
        # 提取问题中的关键实体
        question_entities = set(re.findall(r'\b[A-Z]+\b|PBMC|细胞|蛋白|基因', question))
        output_entities = set(re.findall(r'\b[A-Z]+\b|PBMC|细胞|蛋白|基因', output_content))
        
        if not question_entities:
            return 0.5  # 无法判断，给予中性分数
        
        overlap = len(question_entities.intersection(output_entities))
        return overlap / len(question_entities)
    
    def analyze_sample(self, sample: Dict[str, Any]) -> QualityMetrics:
        """分析单个样本的质量"""
        
        instruction = sample.get("instruction", "")
        output = sample.get("output", "")
        
        think_content, answer_content = self._extract_think_and_answer(output)
        
        metrics = QualityMetrics()
        
        # 基础指标
        metrics.think_length = len(think_content)
        metrics.answer_length = len(answer_content)
        metrics.total_length = len(output)
        
        # 模板化检测
        template_count, violations = self._detect_template_violations(output)
        metrics.template_violation_count = template_count
        metrics.template_violations = violations
        metrics.is_template = template_count > 0
        
        # 结构化推理分析
        reasoning_analysis = self._analyze_structured_reasoning(think_content)
        for key, value in reasoning_analysis.items():
            setattr(metrics, key, value)
        
        # 内容质量指标
        metrics.medical_term_density = self._calculate_medical_term_density(output)
        metrics.specific_entity_count = self._count_specific_entities(output)
        
        # 关联性指标
        metrics.think_answer_coherence = self._calculate_coherence(think_content, answer_content)
        metrics.question_relevance_score = self._calculate_question_relevance(instruction, output)
        
        # 计算最终质量分数
        self._calculate_overall_score(metrics)
        
        return metrics
    
    def _calculate_overall_score(self, metrics: QualityMetrics) -> None:
        """计算总体质量分数"""
        
        score = 0.0
        reasons = []
        
        # 长度检查 (20%)
        if metrics.think_length >= 800 and metrics.answer_length >= 200:
            score += 0.2
        elif metrics.think_length < 300 or metrics.answer_length < 100:
            reasons.append(f"内容过短: think={metrics.think_length}, answer={metrics.answer_length}")
        
        # 结构化推理 (30%)
        score += metrics.structured_reasoning_score * 0.3
        if metrics.structured_reasoning_score < 0.6:
            reasons.append(f"结构化推理不足: {metrics.structured_reasoning_score:.2f}/1.0")
        
        # 模板化检查 (20%) - 负分项
        if metrics.is_template:
            score -= 0.2
            reasons.append(f"检测到模板化: {metrics.template_violation_count}个违规")
        else:
            score += 0.2
        
        # 医学专业性 (15%)
        if metrics.medical_term_density >= 0.05 and metrics.specific_entity_count >= 3:
            score += 0.15
        elif metrics.medical_term_density < 0.02:
            reasons.append(f"医学术语密度过低: {metrics.medical_term_density:.3f}")
        
        # 连贯性 (15%)
        if metrics.think_answer_coherence >= 0.3 and metrics.question_relevance_score >= 0.5:
            score += 0.15
        elif metrics.think_answer_coherence < 0.2:
            reasons.append(f"思考与答案连贯性不足: {metrics.think_answer_coherence:.3f}")
        
        # 确保分数范围在[0, 1]
        score = max(0.0, min(1.0, score))
        
        metrics.overall_quality_score = score
        metrics.rejection_reasons = reasons
        
        # 质量等级
        if score >= 0.9:
            metrics.quality_grade = "A"
            metrics.is_acceptable = True
        elif score >= 0.8:
            metrics.quality_grade = "B" 
            metrics.is_acceptable = True
        elif score >= 0.7:
            metrics.quality_grade = "C"
            metrics.is_acceptable = True
        elif score >= 0.6:
            metrics.quality_grade = "D"
            metrics.is_acceptable = False  # D级不接受
        else:
            metrics.quality_grade = "F"
            metrics.is_acceptable = False

class QualityCleaner:
    """质量清洗器"""
    
    def __init__(self, quality_threshold: float = 0.7):
        self.analyzer = QualityAnalyzer()
        self.quality_threshold = quality_threshold
        self.logger = logging.getLogger("QualityCleaner")
    
    def clean_dataset(self, input_file: str, output_file: str, 
                     rejected_file: str = None) -> Dict[str, Any]:
        """清洗数据集"""
        
        self.logger.info(f"🧹 开始清洗数据集: {input_file}")
        
        accepted_samples = []
        rejected_samples = []
        quality_stats = {
            "total": 0,
            "accepted": 0,
            "rejected": 0,
            "grade_distribution": {"A": 0, "B": 0, "C": 0, "D": 0, "F": 0},
            "rejection_reasons": {}
        }
        
        # 读取并分析每个样本
        with open(input_file, 'r', encoding='utf-8') as f:
            for line_num, line in enumerate(f, 1):
                try:
                    sample = json.loads(line.strip())
                    quality_stats["total"] += 1
                    
                    # 质量分析
                    metrics = self.analyzer.analyze_sample(sample)
                    
                    # 添加质量信息到样本
                    sample_with_quality = sample.copy()
                    sample_with_quality["quality_metrics"] = asdict(metrics)
                    
                    # 统计
                    quality_stats["grade_distribution"][metrics.quality_grade] += 1
                    
                    if metrics.is_acceptable:
                        accepted_samples.append(sample_with_quality)
                        quality_stats["accepted"] += 1
                    else:
                        rejected_samples.append(sample_with_quality)
                        quality_stats["rejected"] += 1
                        
                        # 记录拒绝原因统计
                        for reason in metrics.rejection_reasons:
                            quality_stats["rejection_reasons"][reason] = quality_stats["rejection_reasons"].get(reason, 0) + 1
                    
                    if line_num % 100 == 0:
                        self.logger.info(f"已处理 {line_num} 个样本...")
                        
                except Exception as e:
                    self.logger.error(f"处理第{line_num}行失败: {e}")
                    quality_stats["rejected"] += 1
        
        # 保存清洗后的数据
        with open(output_file, 'w', encoding='utf-8') as f:
            for sample in accepted_samples:
                # 移除quality_metrics以保持原始格式
                clean_sample = {k: v for k, v in sample.items() if k != "quality_metrics"}
                json.dump(clean_sample, f, ensure_ascii=False)
                f.write('\n')
        
        # 保存被拒绝的样本（如果指定了文件）
        if rejected_file:
            with open(rejected_file, 'w', encoding='utf-8') as f:
                for sample in rejected_samples:
                    json.dump(sample, f, ensure_ascii=False)
                    f.write('\n')
        
        # 计算统计信息
        total = quality_stats["total"]
        if total > 0:
            quality_stats["acceptance_rate"] = quality_stats["accepted"] / total
            quality_stats["rejection_rate"] = quality_stats["rejected"] / total
        
        self.logger.info(f"✅ 数据清洗完成:")
        self.logger.info(f"   总数: {total}")
        self.logger.info(f"   接受: {quality_stats['accepted']} ({quality_stats.get('acceptance_rate', 0):.2%})")
        self.logger.info(f"   拒绝: {quality_stats['rejected']} ({quality_stats.get('rejection_rate', 0):.2%})")
        
        return {
            "statistics": quality_stats,
            "accepted_samples": len(accepted_samples),
            "rejected_samples": len(rejected_samples),
            "output_file": output_file,
            "rejected_file": rejected_file
        }
    
    def generate_quality_report(self, input_file: str, report_file: str) -> None:
        """生成详细的质量分析报告"""
        
        self.logger.info(f"📊 生成质量分析报告: {input_file}")
        
        samples_analysis = []
        overall_stats = {
            "total_samples": 0,
            "quality_distribution": {},
            "common_issues": {},
            "best_samples": [],
            "worst_samples": []
        }
        
        # 分析所有样本
        with open(input_file, 'r', encoding='utf-8') as f:
            for line_num, line in enumerate(f, 1):
                try:
                    sample = json.loads(line.strip())
                    metrics = self.analyzer.analyze_sample(sample)
                    
                    sample_analysis = {
                        "line_number": line_num,
                        "instruction": sample.get("instruction", "")[:100] + "...",
                        "quality_metrics": asdict(metrics)
                    }
                    samples_analysis.append(sample_analysis)
                    
                    overall_stats["total_samples"] += 1
                    
                    # 记录质量分布
                    grade = metrics.quality_grade
                    overall_stats["quality_distribution"][grade] = overall_stats["quality_distribution"].get(grade, 0) + 1
                    
                    # 记录常见问题
                    for reason in metrics.rejection_reasons:
                        overall_stats["common_issues"][reason] = overall_stats["common_issues"].get(reason, 0) + 1
                    
                except Exception as e:
                    self.logger.error(f"分析第{line_num}行失败: {e}")
        
        # 找出最佳和最差样本
        samples_analysis.sort(key=lambda x: x["quality_metrics"]["overall_quality_score"], reverse=True)
        overall_stats["best_samples"] = samples_analysis[:5]
        overall_stats["worst_samples"] = samples_analysis[-5:]
        
        # 生成报告
        report = {
            "generation_time": str(Path().cwd()),
            "overall_statistics": overall_stats,
            "detailed_analysis": samples_analysis
        }
        
        # 保存报告
        with open(report_file, 'w', encoding='utf-8') as f:
            json.dump(report, f, ensure_ascii=False, indent=2)
        
        self.logger.info(f"✅ 质量报告已生成: {report_file}")

def main():
    """主函数"""
    import argparse
    
    parser = argparse.ArgumentParser(description="严格质量筛选器")
    parser.add_argument("--input", required=True, help="输入文件")
    parser.add_argument("--output", help="清洗后输出文件")
    parser.add_argument("--rejected", help="被拒绝样本输出文件")
    parser.add_argument("--report", help="质量报告文件")
    parser.add_argument("--threshold", type=float, default=0.7, help="质量阈值")
    parser.add_argument("--mode", choices=["clean", "report", "both"], default="both", help="运行模式")
    
    args = parser.parse_args()
    
    cleaner = QualityCleaner(quality_threshold=args.threshold)
    
    if args.mode in ["clean", "both"]:
        if not args.output:
            args.output = args.input.replace('.jsonl', '_cleaned.jsonl')
        if not args.rejected:
            args.rejected = args.input.replace('.jsonl', '_rejected.jsonl')
        
        result = cleaner.clean_dataset(args.input, args.output, args.rejected)
        print(f"清洗完成: 接受{result['accepted_samples']}, 拒绝{result['rejected_samples']}")
    
    if args.mode in ["report", "both"]:
        if not args.report:
            args.report = args.input.replace('.jsonl', '_quality_report.json')
        
        cleaner.generate_quality_report(args.input, args.report)
        print(f"报告已生成: {args.report}")

if __name__ == "__main__":
    main()