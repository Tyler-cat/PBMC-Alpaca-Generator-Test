#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
文档映射修复工具 - 解决请求体原文错误问题

核心问题：
1. doc_name与实际文件不匹配
2. 问题格式错误（包含生成器提示语而非真实问题）
3. 证据提取基于错误文档

修复策略：
1. 增强文档匹配算法
2. 修复问题数据格式
3. 添加文档-问题相关性验证
"""

import json
import os
import re
from pathlib import Path
from typing import Dict, List, Tuple, Optional
from difflib import SequenceMatcher
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class DocumentMappingFixer:
    """文档映射修复器"""
    
    def __init__(self, papers_dir: str = "./papers", questions_dir: str = "./questions"):
        self.papers_dir = Path(papers_dir)
        self.questions_dir = Path(questions_dir)
        self.available_papers = self._scan_available_papers()
        
    def _scan_available_papers(self) -> Dict[str, str]:
        """扫描可用的论文文件"""
        papers = {}
        if self.papers_dir.exists():
            for paper_file in self.papers_dir.glob("*.txt"):
                papers[paper_file.stem] = str(paper_file)
                papers[paper_file.name] = str(paper_file)
        logger.info(f"找到 {len(papers)} 个论文文件")
        return papers
    
    def _extract_key_terms(self, filename: str) -> List[str]:
        """从文件名中提取关键术语"""
        # 移除常见前缀和后缀
        clean_name = filename
        prefixes_to_remove = ["Nature_", "PMC-", "Science_", "Cell_"]
        for prefix in prefixes_to_remove:
            clean_name = clean_name.replace(prefix, "")
        
        # 移除日期和ID模式
        clean_name = re.sub(r'_\d{8}_.*', '', clean_name)
        clean_name = re.sub(r'_PMC-\d{4}-.*', '', clean_name)
        
        # 分割并提取关键词
        terms = []
        parts = clean_name.replace('-', ' ').replace('_', ' ').split()
        for part in parts:
            if len(part) >= 3 and not part.isdigit():
                terms.append(part.lower())
        
        return terms
    
    def _calculate_content_similarity(self, question: str, paper_path: str) -> float:
        """计算问题与论文内容的相似度"""
        try:
            with open(paper_path, 'r', encoding='utf-8') as f:
                paper_content = f.read()[:2000]  # 只读前2000字符
            
            # 提取问题和论文中的关键生物学术语
            bio_terms_pattern = r'\b[A-Z][A-Z0-9]+[a-z]*\b|(?:protein|gene|cell|pathway|cancer|tumor|immune)\w*'
            
            question_terms = set(re.findall(bio_terms_pattern, question, re.IGNORECASE))
            paper_terms = set(re.findall(bio_terms_pattern, paper_content, re.IGNORECASE))
            
            if not question_terms or not paper_terms:
                return 0.0
            
            # 计算Jaccard相似度
            intersection = len(question_terms.intersection(paper_terms))
            union = len(question_terms.union(paper_terms))
            
            return intersection / union if union > 0 else 0.0
            
        except Exception as e:
            logger.warning(f"无法读取论文 {paper_path}: {e}")
            return 0.0
    
    def find_best_matching_paper(self, doc_name: str, question: str = "") -> Tuple[Optional[str], float]:
        """找到最匹配的论文文件"""
        
        # 第一步：精确匹配
        if doc_name in self.available_papers:
            similarity = self._calculate_content_similarity(question, self.available_papers[doc_name]) if question else 1.0
            return self.available_papers[doc_name], similarity
        
        # 第二步：基于文件名相似度匹配
        best_match = None
        best_score = 0.0
        
        query_terms = self._extract_key_terms(doc_name)
        
        for paper_name, paper_path in self.available_papers.items():
            paper_terms = self._extract_key_terms(paper_name)
            
            # 字符串相似度
            str_similarity = SequenceMatcher(None, doc_name.lower(), paper_name.lower()).ratio()
            
            # 术语重叠度
            if query_terms and paper_terms:
                term_overlap = len(set(query_terms).intersection(set(paper_terms))) / len(set(query_terms).union(set(paper_terms)))
            else:
                term_overlap = 0.0
            
            # 内容相似度
            content_similarity = self._calculate_content_similarity(question, paper_path) if question else 0.0
            
            # 综合得分
            combined_score = str_similarity * 0.3 + term_overlap * 0.3 + content_similarity * 0.4
            
            if combined_score > best_score:
                best_score = combined_score
                best_match = paper_path
        
        logger.info(f"文档 '{doc_name}' 最佳匹配: {best_match} (得分: {best_score:.3f})")
        return best_match, best_score
    
    def fix_question_format(self, question_text: str) -> str:
        """修复问题格式，提取真实问题"""
        
        # 移除生成器提示语
        patterns_to_remove = [
            r"你是PBMC领域问题生成器[^。]*。",
            r"针对论文[^，]*，",
            r"生成一个用于训练的[^，]*，",
            r"不要包含引用[^。]*。",
            r"仅用一句话[^。]*。"
        ]
        
        cleaned = question_text
        for pattern in patterns_to_remove:
            cleaned = re.sub(pattern, "", cleaned)
        
        cleaned = cleaned.strip()
        
        # 如果清理后为空或太短，尝试从原文中提取实际问题
        if len(cleaned) < 10:
            # 寻找可能的问题模式
            question_patterns = [
                r"([^。]*如何[^。]*？)",
                r"([^。]*什么[^。]*？)",
                r"([^。]*为什么[^。]*？)",
                r"([^。]*作用[^。]*？)",
                r"([^。]*机制[^。]*？)"
            ]
            
            for pattern in question_patterns:
                match = re.search(pattern, question_text)
                if match:
                    cleaned = match.group(1).strip()
                    break
        
        return cleaned if cleaned else "问题格式需要人工修正"
    
    def validate_document_question_relevance(self, question: str, paper_path: str, 
                                           threshold: float = 0.2) -> Tuple[bool, str]:
        """验证文档与问题的相关性"""
        similarity = self._calculate_content_similarity(question, paper_path)
        
        if similarity >= threshold:
            return True, f"相关性验证通过 (相似度: {similarity:.3f})"
        else:
            return False, f"相关性验证失败 (相似度: {similarity:.3f} < 阈值: {threshold})"
    
    def fix_questions_file(self, input_file: str, output_file: str = None) -> Dict[str, int]:
        """修复问题文件中的文档映射和格式问题"""
        
        if not output_file:
            output_file = input_file.replace('.jsonl', '_fixed.jsonl')
        
        stats = {
            "total": 0,
            "fixed_mapping": 0,
            "fixed_format": 0,
            "validation_failed": 0,
            "errors": 0
        }
        
        fixed_records = []
        
        with open(input_file, 'r', encoding='utf-8') as f:
            for line_num, line in enumerate(f, 1):
                try:
                    record = json.loads(line.strip())
                    stats["total"] += 1
                    
                    original_doc_name = record.get("doc_name", "")
                    original_question = record.get("question", "")
                    
                    # 修复问题格式
                    fixed_question = self.fix_question_format(original_question)
                    if fixed_question != original_question:
                        record["question"] = fixed_question
                        record["original_question"] = original_question  # 保留原始问题用于调试
                        stats["fixed_format"] += 1
                    
                    # 查找最佳匹配文档
                    best_paper, similarity = self.find_best_matching_paper(original_doc_name, fixed_question)
                    
                    if best_paper:
                        new_doc_name = Path(best_paper).name
                        if new_doc_name != original_doc_name:
                            record["doc_name"] = new_doc_name
                            record["original_doc_name"] = original_doc_name  # 保留原始文档名
                            record["mapping_similarity"] = similarity
                            stats["fixed_mapping"] += 1
                        
                        # 验证相关性
                        is_relevant, relevance_msg = self.validate_document_question_relevance(
                            fixed_question, best_paper
                        )
                        
                        record["relevance_check"] = {
                            "passed": is_relevant,
                            "message": relevance_msg,
                            "similarity_score": similarity
                        }
                        
                        if not is_relevant:
                            stats["validation_failed"] += 1
                            logger.warning(f"第{line_num}行相关性验证失败: {relevance_msg}")
                    
                    fixed_records.append(record)
                    
                except Exception as e:
                    logger.error(f"处理第{line_num}行时出错: {e}")
                    stats["errors"] += 1
        
        # 保存修复后的文件
        with open(output_file, 'w', encoding='utf-8') as f:
            for record in fixed_records:
                json.dump(record, f, ensure_ascii=False)
                f.write('\n')
        
        logger.info(f"修复完成:")
        logger.info(f"  总计: {stats['total']}")
        logger.info(f"  文档映射修复: {stats['fixed_mapping']}")
        logger.info(f"  问题格式修复: {stats['fixed_format']}")
        logger.info(f"  相关性验证失败: {stats['validation_failed']}")
        logger.info(f"  错误: {stats['errors']}")
        logger.info(f"  输出文件: {output_file}")
        
        return stats

def enhanced_normalize_doc_filename(doc_name: str, papers_dir: str = "./papers") -> Tuple[str, float]:
    """增强版文档名标准化函数，替代原版本"""
    
    fixer = DocumentMappingFixer(papers_dir)
    best_match, similarity = fixer.find_best_matching_paper(doc_name)
    
    if best_match and similarity > 0.3:  # 设定最低相似度阈值
        return best_match, similarity
    else:
        return "", 0.0

def create_fixed_generate_alpaca():
    """创建修复版的generate_alpaca.py"""
    
    fixed_code = '''
# 在generate_alpaca.py中添加以下修复代码

def enhanced_process_record_safe(record: Dict[str, Any], paper_text: Optional[str] = None) -> Tuple[Dict[str, Any], Optional[Dict[str, Any]]]:
    """增强版process_record_safe，添加文档-问题相关性检查"""
    
    # 原有逻辑保持不变，但添加验证步骤
    rid = record.get("id") or "N/A"
    question = (record.get("question") or "").strip()
    doc_name = record.get("doc_name") or record.get("doc_id")
    
    # 检查问题格式是否为生成器提示语
    if "你是PBMC领域问题生成器" in question or "生成一个用于训练" in question:
        logger.warning(f"检测到错误问题格式: {rid}")
        return None, {
            "id": rid,
            "error": "INVALID_QUESTION_FORMAT",
            "detail": "问题包含生成器提示语，非真实研究问题",
            "severity": "error"
        }
    
    # 使用增强版文档匹配
    if doc_name and not paper_text:
        best_match, similarity = enhanced_normalize_doc_filename(doc_name)
        if best_match and similarity > 0.3:
            try:
                paper_text = read_text_file(best_match)
                logger.info(f"使用增强匹配找到文档: {best_match} (相似度: {similarity:.3f})")
            except Exception as e:
                logger.error(f"读取匹配文档失败: {e}")
                return None, {
                    "id": rid,
                    "error": "DOCUMENT_READ_ERROR", 
                    "detail": f"无法读取匹配文档: {e}",
                    "severity": "error"
                }
        else:
            logger.warning(f"无法找到合适的文档匹配: {doc_name}")
            return None, {
                "id": rid,
                "error": "DOCUMENT_NOT_MATCHED",
                "detail": f"无法为问题找到匹配文档 (最高相似度: {similarity:.3f})",
                "severity": "error"
            }
    
    # 继续原有的处理逻辑...
    return process_record_safe(record, paper_text)

# 替换原有的处理函数
process_record_safe = enhanced_process_record_safe
'''
    
    with open('generate_alpaca_fixed.py.txt', 'w', encoding='utf-8') as f:
        f.write(fixed_code)
    
    logger.info("已创建修复版代码片段: generate_alpaca_fixed.py.txt")

def main():
    """主修复流程"""
    
    print("🔧 文档映射修复工具")
    print("="*50)
    
    # 初始化修复器
    fixer = DocumentMappingFixer()
    
    # 修复问题文件
    question_files = list(Path("./questions").glob("*.jsonl"))
    
    for question_file in question_files:
        print(f"\n修复文件: {question_file}")
        stats = fixer.fix_questions_file(str(question_file))
        
        if stats["validation_failed"] > 0:
            print(f"⚠️ 警告: {stats['validation_failed']} 个问题相关性验证失败")
    
    # 创建修复版代码
    create_fixed_generate_alpaca()
    
    print(f"\n✅ 修复完成!")
    print("建议:")
    print("1. 检查 *_fixed.jsonl 文件中的修复结果")
    print("2. 对相关性验证失败的问题进行人工审查")
    print("3. 应用 generate_alpaca_fixed.py.txt 中的代码修复")

if __name__ == "__main__":
    main()