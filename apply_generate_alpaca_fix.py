#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Generate Alpaca 修复补丁
修复请求体中原文错误的核心问题

应用方式：
1. 备份原文件: cp tools/generate_alpaca.py tools/generate_alpaca.py.backup
2. 应用补丁: python apply_generate_alpaca_fix.py
"""

import os
import re
import shutil
from pathlib import Path

def apply_fix():
    """应用修复补丁到generate_alpaca.py"""
    
    original_file = Path("tools/generate_alpaca.py")
    backup_file = Path("tools/generate_alpaca.py.backup")
    
    if not original_file.exists():
        print(f"❌ 找不到原文件: {original_file}")
        return False
    
    # 创建备份
    if not backup_file.exists():
        shutil.copy2(original_file, backup_file)
        print(f"✅ 已创建备份: {backup_file}")
    
    # 读取原文件
    with open(original_file, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # 修复1: 增强normalize_doc_filename函数
    enhanced_normalize_function = '''
def normalize_doc_filename(doc_name: str) -> Tuple[str, List[str]]:
    """
    增强版文档名规范化 - 智能匹配算法
    返回 (最终文件名, 尝试过的路径列表)
    """
    import difflib
    from pathlib import Path
    
    attempts = []
    
    # 原有逻辑保持
    if doc_name.lower().endswith(".txt"):
        fname = doc_name
    else:
        fname = f"{doc_name}.txt"

    candidate = PAPERS_DIR / fname
    attempts.append(str(candidate))

    if candidate.exists():
        return str(candidate), attempts

    # 增强匹配: 获取所有可用文档
    available_papers = list(PAPERS_DIR.glob("*.txt"))
    if not available_papers:
        dlog("normalize_doc_filename: no papers found in", PAPERS_DIR)
        return "", attempts
    
    # 智能匹配算法
    best_match = None
    best_score = 0.0
    
    query_name = Path(fname).stem.lower()
    
    for paper_path in available_papers:
        paper_name = paper_path.stem.lower()
        
        # 字符串相似度
        similarity = difflib.SequenceMatcher(None, query_name, paper_name).ratio()
        
        # 关键词匹配
        query_keywords = set(re.findall(r'\\b[a-z]{3,}\\b', query_name))
        paper_keywords = set(re.findall(r'\\b[a-z]{3,}\\b', paper_name))
        
        if query_keywords and paper_keywords:
            keyword_overlap = len(query_keywords.intersection(paper_keywords)) / len(query_keywords)
            combined_score = similarity * 0.6 + keyword_overlap * 0.4
        else:
            combined_score = similarity
        
        if combined_score > best_score and combined_score > 0.3:  # 设定最低阈值
            best_score = combined_score
            best_match = paper_path
    
    if best_match:
        attempts.append(str(best_match))
        dlog(f"normalize_doc_filename: intelligent match -> {best_match.name} (score: {best_score:.3f})")
        return str(best_match), attempts
    
    # 原有的大小写无关匹配逻辑保持
    try:
        for p in PAPERS_DIR.glob("*.txt"):
            if p.name.lower() == Path(fname).name.lower():
                attempts.append(str(p))
                return str(p), attempts
    except Exception:
        pass

    dlog("normalize_doc_filename: miss ->", fname, "attempts:", attempts)
    return "", attempts
'''
    
    # 修复2: 添加问题格式验证函数
    question_validator = '''
def validate_question_format(question: str) -> Tuple[bool, str]:
    """验证问题格式，检测并修复生成器提示语"""
    
    # 检测生成器提示语模式
    problematic_patterns = [
        r"你是PBMC领域问题生成器",
        r"针对论文.*生成一个",
        r"用于训练的.*问题",
        r"不要包含引用.*仅用一句话"
    ]
    
    original_question = question
    
    for pattern in problematic_patterns:
        if re.search(pattern, question):
            # 尝试提取真实问题
            # 寻找问号结尾的句子
            question_matches = re.findall(r'[^。]*[？?][^。]*', question)
            if question_matches:
                question = question_matches[0].strip()
                break
            
            # 寻找关键词"如何"、"什么"、"为什么"
            key_patterns = [
                r'([^。]*(?:如何|怎样|怎么)[^。]*)',
                r'([^。]*什么[^。]*)',
                r'([^。]*为什么[^。]*)',
                r'([^。]*机制[^。]*)',
                r'([^。]*作用[^。]*)'
            ]
            
            for key_pattern in key_patterns:
                match = re.search(key_pattern, question)
                if match:
                    question = match.group(1).strip()
                    break
            break
    
    # 检查修复后的问题质量
    if len(question.strip()) < 10:
        return False, f"问题过短或格式无效: {question[:50]}..."
    
    if question == original_question:
        return True, "问题格式正常"
    else:
        return True, f"问题格式已修复: {question[:50]}..."
'''
    
    # 修复3: 增强process_record函数
    enhanced_process_record = '''
def process_record_safe(record: Dict[str, Any], paper_text: Optional[str] = None) -> Tuple[Dict[str, Any], Optional[Dict[str, Any]]]:
    """
    增强版记录处理函数 - 添加问题验证和文档匹配验证
    """
    rid = record.get("id") or "N/A"
    question = (record.get("question") or "").strip()
    doc_name = record.get("doc_name") or record.get("doc_id")

    current_lang = get_current_lang()
    current_think_lang = get_think_lang()

    # 步骤1: 验证问题格式
    is_valid_question, validation_msg = validate_question_format(question)
    if not is_valid_question:
        dlog(f"process_record: INVALID_QUESTION -> {rid}: {validation_msg}")
        return None, {
            "id": rid,
            "doc_name": doc_name,
            "error": "INVALID_QUESTION_FORMAT",
            "detail": validation_msg,
            "severity": "error"
        }
    
    # 如果问题被修复，更新record
    fixed_question = validation_msg.split(": ")[-1] if "已修复" in validation_msg else question
    if fixed_question != question:
        question = fixed_question
        dlog(f"process_record: QUESTION_FIXED -> {rid}")

    # 步骤2: 增强文档匹配
    if not paper_text and doc_name:
        fpath, tried_paths = normalize_doc_filename(str(doc_name))
        if fpath and os.path.exists(fpath):
            try:
                paper_text = read_text_file(fpath)
                dlog(f"process_record: DOCUMENT_LOADED -> {fpath}")
            except Exception as ex:
                dlog(f"process_record: DOCUMENT_READ_ERROR -> {fpath}: {ex}")
                return None, {
                    "id": rid,
                    "doc_name": doc_name,
                    "error": "DOCUMENT_READ_ERROR",
                    "detail": f"无法读取文档: {ex}",
                    "severity": "error"
                }
        else:
            dlog(f"process_record: DOCUMENT_NOT_FOUND -> {doc_name}, tried: {tried_paths}")
            return None, {
                "id": rid,
                "doc_name": doc_name,
                "error": "DOCUMENT_NOT_FOUND",
                "detail": f"找不到匹配文档，尝试了: {tried_paths}",
                "severity": "error"
            }

    # 文献缺失检查
    if not paper_text:
        msg = {
            "en": f"Unable to locate literature file: {doc_name}",
            "zh": f"未能定位文献文件: {doc_name}"
        }
        think = build_think_block(question, [], msg.get(current_think_lang, msg["en"]), current_think_lang)
        fallback = _generate_mechanical_fallback_answer(question, [], [], [], current_lang)
        out = {
            "instruction": sanitize_instruction_field(question),
            "input": "",
            "output": build_output_field(question, think, fallback)
        }
        err = {
            "id": rid,
            "doc_name": doc_name,
            "error": "DOC_NOT_FOUND",
            "detail": "paper text not available",
            "severity": "warning"
        }
        return out, err

    # 步骤3: 验证问题-文档相关性
    relevance_score = calculate_question_document_relevance(question, paper_text)
    if relevance_score < 0.1:  # 设定最低相关性阈值
        dlog(f"process_record: LOW_RELEVANCE -> {rid}: {relevance_score:.3f}")
        return None, {
            "id": rid,
            "doc_name": doc_name,
            "error": "LOW_QUESTION_DOCUMENT_RELEVANCE",
            "detail": f"问题与文档相关性过低: {relevance_score:.3f}",
            "severity": "warning"
        }

    # 继续原有处理逻辑...
    # [原有的证据抽取、问题分类、思考生成等逻辑保持不变]
    
    return process_record_original(record, paper_text, question_override=question)
'''
    
    # 修复4: 添加相关性计算函数
    relevance_calculator = '''
def calculate_question_document_relevance(question: str, document: str) -> float:
    """计算问题与文档的相关性分数"""
    import re
    
    # 提取生物医学关键词
    bio_pattern = r'\\b(?:[A-Z][A-Z0-9]*[a-z]*|(?:protein|gene|cell|pathway|cancer|tumor|immune|cytokine|receptor|signaling)\\w*)\\b'
    
    question_terms = set(re.findall(bio_pattern, question, re.IGNORECASE))
    # 只分析文档前3000字符以提高效率
    doc_sample = document[:3000]
    document_terms = set(re.findall(bio_pattern, doc_sample, re.IGNORECASE))
    
    if not question_terms:
        return 0.5  # 无法提取关键词时给中性分数
    
    if not document_terms:
        return 0.0
    
    # 计算Jaccard相似度
    intersection = len(question_terms.intersection(document_terms))
    union = len(question_terms.union(document_terms))
    
    jaccard = intersection / union if union > 0 else 0.0
    
    # 额外检查：问题中的关键实体是否在文档中出现
    key_entities = [term for term in question_terms if len(term) >= 3 and term.isupper()]
    entity_found_ratio = 0.0
    if key_entities:
        found_entities = [entity for entity in key_entities if entity.lower() in doc_sample.lower()]
        entity_found_ratio = len(found_entities) / len(key_entities)
    
    # 综合评分
    final_score = jaccard * 0.7 + entity_found_ratio * 0.3
    
    return final_score
'''
    
    # 应用修复
    print("🔧 应用修复补丁...")
    
    # 插入新函数
    if "def validate_question_format(" not in content:
        # 在normalize_doc_filename函数之前插入验证函数
        content = content.replace(
            "def normalize_doc_filename(",
            f"{question_validator}\n\n{relevance_calculator}\n\ndef normalize_doc_filename("
        )
    
    # 替换normalize_doc_filename函数
    # 找到函数定义的开始和结束
    pattern = r'def normalize_doc_filename\(.*?\):(.*?)(?=\n\ndef|\nclass|\Z)'
    if re.search(pattern, content, re.DOTALL):
        content = re.sub(pattern, enhanced_normalize_function.strip(), content, flags=re.DOTALL)
        print("✅ 已更新 normalize_doc_filename 函数")
    
    # 在文件末尾添加原有process_record的备份和新版本
    if "def process_record_original(" not in content:
        content += f"\n\n# 备份原始函数\nprocess_record_original = process_record_safe\n\n{enhanced_process_record}"
        print("✅ 已添加增强版 process_record_safe 函数")
    
    # 保存修复后的文件
    with open(original_file, 'w', encoding='utf-8') as f:
        f.write(content)
    
    print(f"✅ 修复补丁已应用到 {original_file}")
    print(f"📁 原文件备份: {backup_file}")
    
    return True

if __name__ == "__main__":
    print("🚀 Generate Alpaca 修复补丁")
    print("="*40)
    
    if apply_fix():
        print("\n🎯 修复完成!")
        print("修复内容:")
        print("1. ✅ 增强文档匹配算法 (智能相似度匹配)")
        print("2. ✅ 问题格式验证 (检测并修复生成器提示语)")
        print("3. ✅ 文档-问题相关性验证 (防止内容不匹配)")
        print("4. ✅ 错误处理改进 (详细错误报告)")
        print("\n⚠️ 建议:")
        print("- 运行修复后的代码前先进行小规模测试")
        print("- 检查日志以验证修复效果")
        print("- 如有问题可从backup文件恢复")
    else:
        print("\n❌ 修复失败，请检查文件路径和权限")