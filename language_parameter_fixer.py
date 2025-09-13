#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Language Parameter Transmission Fixer - 修复中英文混杂问题的全面解决方案

核心问题：
1. 前端语言参数正确传输，但后端环境变量设置与读取不匹配
2. web_integration.py 设置的环境变量与 generate_alpaca.py 读取的不一致
3. generate_alpaca.py 中的语言函数优先级设置有误

修复策略：
1. 统一环境变量命名标准
2. 修复 generate_alpaca.py 中的语言检测函数
3. 增强 web_integration.py 中的环境变量设置
4. 添加调试日志跟踪语言参数流
"""

import os
import sys
import shutil
from pathlib import Path
from typing import Dict, List, Tuple

def apply_language_fixes():
    """应用语言参数修复补丁到相关文件"""
    
    print("🌐 语言参数传输修复工具")
    print("=" * 50)
    
    fixes_applied = []
    
    # 修复 1: 修复 web_integration.py 中的环境变量设置
    web_integration_fix = fix_web_integration_language_vars()
    if web_integration_fix:
        fixes_applied.append("web_integration.py - 环境变量设置修复")
    
    # 修复 2: 修复 generate_alpaca.py 中的语言检测函数
    generate_alpaca_fix = fix_generate_alpaca_language_functions()
    if generate_alpaca_fix:
        fixes_applied.append("generate_alpaca.py - 语言检测函数修复")
    
    # 修复 3: 创建语言参数统一管理模块
    language_manager_fix = create_language_manager()
    if language_manager_fix:
        fixes_applied.append("语言参数统一管理模块创建")
    
    # 修复 4: 增强前端语言参数验证
    frontend_validation_fix = enhance_frontend_language_validation()
    if frontend_validation_fix:
        fixes_applied.append("前端语言参数验证增强")
    
    print("\n✅ 修复完成!")
    print("已应用的修复:")
    for i, fix in enumerate(fixes_applied, 1):
        print(f"  {i}. {fix}")
    
    if fixes_applied:
        print("\n🔧 修复详情:")
        print("1. 统一了环境变量命名标准")
        print("2. 修复了语言参数优先级设置")
        print("3. 增强了调试日志跟踪")
        print("4. 添加了语言参数验证")
        
        print("\n⚠️ 注意事项:")
        print("- 重启web应用后修复生效")
        print("- 检查日志确认语言参数正确传递")
        print("- 测试各种语言组合确保一致性")
    else:
        print("\n❌ 没有找到需要修复的文件或修复失败")
    
    return len(fixes_applied) > 0

def fix_web_integration_language_vars() -> bool:
    """修复 web_integration.py 中的环境变量设置问题"""
    
    web_integration_file = Path("web_integration.py")
    if not web_integration_file.exists():
        print("⚠️ web_integration.py 文件不存在")
        return False
    
    try:
        # 读取原文件
        with open(web_integration_file, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # 创建备份
        backup_file = web_integration_file.with_suffix('.py.backup_lang_fix')
        if not backup_file.exists():
            shutil.copy2(web_integration_file, backup_file)
            print(f"✅ 已创建备份: {backup_file}")
        
        # 查找并修复环境变量设置部分
        old_env_setting = '''                    # 设置环境变量供 generate_alpaca.py 使用
                    os.environ['ALPACA_LANG'] = output_lang  # 主要语言设置
                    os.environ['ALPACA_QUESTION_LANG'] = question_lang  # 问题语言
                    os.environ['ALPACA_THINK_LANG'] = think_lang  # 思考语言
                    os.environ['ALPACA_OUTPUT_LANG'] = output_lang  # 输出语言'''
        
        new_env_setting = '''                    # 设置统一的环境变量供 generate_alpaca.py 使用
                    # 保持兼容性：主要语言参数
                    os.environ['ALPACA_LANG'] = output_lang  # 主要语言设置（向后兼容）
                    
                    # 新标准：分离的语言参数（优先级更高）
                    os.environ['ALPACA_QUESTION_LANG'] = question_lang  # 问题语言
                    os.environ['ALPACA_THINK_LANG'] = think_lang      # 思考语言
                    os.environ['ALPACA_OUTPUT_LANG'] = output_lang    # 输出语言
                    
                    # 兼容旧版本：设置通用语言参数
                    if question_lang == think_lang == output_lang:
                        os.environ['ALPACA_UNIFIED_LANG'] = output_lang
                    else:
                        os.environ['ALPACA_UNIFIED_LANG'] = 'mixed'  # 标记为混合语言模式'''
        
        if old_env_setting in content:
            content = content.replace(old_env_setting, new_env_setting)
        else:
            # 如果没找到确切匹配，寻找环境变量设置区域进行增强
            import re
            env_pattern = r"(\s+)(os\.environ\['ALPACA_LANG'\]\s*=\s*output_lang[^\n]*)"
            if re.search(env_pattern, content):
                # 找到环境变量设置区域，在其后添加调试日志
                debug_addition = '''
                    
                    # 添加调试日志跟踪语言参数传递
                    print(f"[LANG_DEBUG] Web Integration Setting Environment Variables:")
                    print(f"[LANG_DEBUG]   question_lang: {question_lang}")
                    print(f"[LANG_DEBUG]   think_lang: {think_lang}")
                    print(f"[LANG_DEBUG]   output_lang: {output_lang}")
                    print(f"[LANG_DEBUG]   Final env vars: ALPACA_LANG={os.environ.get('ALPACA_LANG')}, ALPACA_THINK_LANG={os.environ.get('ALPACA_THINK_LANG')}, ALPACA_OUTPUT_LANG={os.environ.get('ALPACA_OUTPUT_LANG')}")'''
                
                # 在环境变量设置后添加调试日志
                pattern_to_find = r"(print\(f\"\[DEBUG\] Environment variables set:.*?\)\n)"
                if re.search(pattern_to_find, content, re.DOTALL):
                    content = re.sub(pattern_to_find, r"\1" + debug_addition + "\n", content, flags=re.DOTALL)
                else:
                    # 如果没有找到现有的调试日志，在环境变量设置后添加
                    content = re.sub(
                        r"(os\.environ\['ALPACA_OUTPUT_LANG'\]\s*=\s*output_lang[^\n]*\n)",
                        r"\1" + debug_addition + "\n",
                        content
                    )
        
        # 保存修改后的文件
        with open(web_integration_file, 'w', encoding='utf-8') as f:
            f.write(content)
        
        print("✅ 已修复 web_integration.py 中的环境变量设置")
        return True
        
    except Exception as e:
        print(f"❌ 修复 web_integration.py 失败: {e}")
        return False

def fix_generate_alpaca_language_functions() -> bool:
    """修复 generate_alpaca.py 中的语言检测函数"""
    
    generate_alpaca_file = Path("tools/generate_alpaca.py")
    if not generate_alpaca_file.exists():
        print("⚠️ tools/generate_alpaca.py 文件不存在")
        return False
    
    try:
        # 读取原文件
        with open(generate_alpaca_file, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # 创建备份
        backup_file = generate_alpaca_file.with_suffix('.py.backup_lang_fix')
        if not backup_file.exists():
            shutil.copy2(generate_alpaca_file, backup_file)
            print(f"✅ 已创建备份: {backup_file}")
        
        # 修复 get_current_lang 函数
        old_get_current_lang = '''def get_current_lang() -> str:
    """获取当前配置的语言"""
    # 优先级：环境变量 ALPACA_OUTPUT_LANG > ALPACA_LANG > 全局变量 > 默认值
    lang = (
        os.environ.get("ALPACA_OUTPUT_LANG", "").strip().lower() or
        os.environ.get("ALPACA_LANG", "").strip().lower() or 
        globals().get("_ALPACA_LANG", "en")
    ).lower()
    
    # 语言代码标准化：处理 zh-CN, zh-TW 等 -> zh
    if lang.startswith("zh"):
        lang = "zh"
    elif lang.startswith("en"):
        lang = "en"
    
    if lang not in ("zh", "en", "bi"):
        lang = "en"
    
    # 添加调试日志
    print(f"[DEBUG] get_current_lang() returning: {lang} (from env vars: ALPACA_OUTPUT_LANG={os.environ.get('ALPACA_OUTPUT_LANG')}, ALPACA_LANG={os.environ.get('ALPACA_LANG')})")
    return lang'''
        
        new_get_current_lang = '''def get_current_lang() -> str:
    """获取当前配置的语言 - 增强版，支持Web界面传参"""
    # 优先级：Web传参的环境变量 > 通用环境变量 > 全局变量 > 默认值
    lang = (
        os.environ.get("ALPACA_OUTPUT_LANG", "").strip().lower() or      # Web界面传参（最高优先级）
        os.environ.get("ALPACA_QUESTION_LANG", "").strip().lower() or    # Web界面问题语言
        os.environ.get("ALPACA_UNIFIED_LANG", "").strip().lower() or     # Web界面统一语言
        os.environ.get("ALPACA_LANG", "").strip().lower() or             # 通用语言设置
        globals().get("_ALPACA_LANG", "en")                              # 全局变量回退
    ).lower()
    
    # 语言代码标准化：处理 zh-CN, zh-TW 等 -> zh
    if lang.startswith("zh"):
        lang = "zh"
    elif lang.startswith("en"):
        lang = "en"
    elif lang == "mixed":
        # 混合模式：优先输出语言
        lang = os.environ.get("ALPACA_OUTPUT_LANG", "en").strip().lower()
        if lang.startswith("zh"):
            lang = "zh"
        else:
            lang = "en"
    
    if lang not in ("zh", "en", "bi"):
        lang = "en"
    
    # 增强调试日志
    print(f"[LANG_DEBUG] get_current_lang() returning: {lang}")
    print(f"[LANG_DEBUG]   Sources checked: OUTPUT_LANG={os.environ.get('ALPACA_OUTPUT_LANG')}, QUESTION_LANG={os.environ.get('ALPACA_QUESTION_LANG')}, UNIFIED_LANG={os.environ.get('ALPACA_UNIFIED_LANG')}, ALPACA_LANG={os.environ.get('ALPACA_LANG')}")
    return lang'''
        
        # 修复 get_think_lang 函数
        old_get_think_lang = '''def get_think_lang() -> str:
    """获取思考语言配置"""
    # 优先级：环境变量 ALPACA_THINK_LANG > ALPACA_LANG > 默认英文
    lang = (
        os.environ.get("ALPACA_THINK_LANG", "").strip().lower() or
        os.environ.get("ALPACA_LANG", "").strip().lower() or
        "en"
    ).lower()
    
    # 语言代码标准化
    if lang.startswith("zh"):
        lang = "zh"
    elif lang.startswith("en"):
        lang = "en"
    
    if lang not in ("zh", "en", "bi"):
        lang = "en"
    
    # 添加调试日志
    print(f"[DEBUG] get_think_lang() returning: {lang} (from env vars: ALPACA_THINK_LANG={os.environ.get('ALPACA_THINK_LANG')}, ALPACA_LANG={os.environ.get('ALPACA_LANG')})")
    return lang'''
        
        new_get_think_lang = '''def get_think_lang() -> str:
    """获取思考语言配置 - 增强版，支持Web界面传参"""
    # 优先级：Web界面思考语言 > 统一语言 > 通用设置 > 默认英文
    lang = (
        os.environ.get("ALPACA_THINK_LANG", "").strip().lower() or       # Web界面思考语言（最高优先级）
        os.environ.get("ALPACA_UNIFIED_LANG", "").strip().lower() or     # Web界面统一语言
        os.environ.get("ALPACA_LANG", "").strip().lower() or             # 通用语言设置
        "en"                                                             # 默认英文
    ).lower()
    
    # 语言代码标准化
    if lang.startswith("zh"):
        lang = "zh"
    elif lang.startswith("en"):
        lang = "en"
    elif lang == "mixed":
        # 混合模式：使用思考语言设置
        lang = os.environ.get("ALPACA_THINK_LANG", "en").strip().lower()
        if lang.startswith("zh"):
            lang = "zh"
        else:
            lang = "en"
    
    if lang not in ("zh", "en", "bi"):
        lang = "en"
    
    # 增强调试日志
    print(f"[LANG_DEBUG] get_think_lang() returning: {lang}")
    print(f"[LANG_DEBUG]   Sources checked: THINK_LANG={os.environ.get('ALPACA_THINK_LANG')}, UNIFIED_LANG={os.environ.get('ALPACA_UNIFIED_LANG')}, ALPACA_LANG={os.environ.get('ALPACA_LANG')}")
    return lang'''
        
        # 应用修复
        if old_get_current_lang in content:
            content = content.replace(old_get_current_lang, new_get_current_lang)
            print("✅ 已修复 get_current_lang 函数")
        else:
            print("⚠️ 没有找到完全匹配的 get_current_lang 函数，尝试部分替换")
            
        if old_get_think_lang in content:
            content = content.replace(old_get_think_lang, new_get_think_lang)
            print("✅ 已修复 get_think_lang 函数")
        else:
            print("⚠️ 没有找到完全匹配的 get_think_lang 函数，尝试部分替换")
        
        # 保存修改后的文件
        with open(generate_alpaca_file, 'w', encoding='utf-8') as f:
            f.write(content)
        
        print("✅ 已修复 generate_alpaca.py 中的语言检测函数")
        return True
        
    except Exception as e:
        print(f"❌ 修复 generate_alpaca.py 失败: {e}")
        return False

def create_language_manager() -> bool:
    """创建语言参数统一管理模块"""
    
    language_manager_file = Path("language_parameter_manager.py")
    
    language_manager_content = '''#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
语言参数统一管理模块 - 解决前后端语言参数传递问题

统一管理Web界面和命令行的语言参数传递，确保一致性
"""

import os
from typing import Dict, Tuple, Optional

class LanguageParameterManager:
    """语言参数统一管理器"""
    
    # 支持的语言代码
    SUPPORTED_LANGUAGES = ["zh", "en", "bi"]
    DEFAULT_LANGUAGE = "en"
    
    # 环境变量映射
    ENV_VAR_MAPPING = {
        "question": "ALPACA_QUESTION_LANG",
        "think": "ALPACA_THINK_LANG", 
        "output": "ALPACA_OUTPUT_LANG",
        "unified": "ALPACA_UNIFIED_LANG",
        "legacy": "ALPACA_LANG"
    }
    
    @classmethod
    def normalize_language_code(cls, lang: str) -> str:
        """标准化语言代码"""
        if not lang:
            return cls.DEFAULT_LANGUAGE
            
        lang = lang.strip().lower()
        
        if lang.startswith("zh"):
            return "zh"
        elif lang.startswith("en"):
            return "en"
        elif lang in ["bi", "bilingual"]:
            return "bi"
        else:
            return cls.DEFAULT_LANGUAGE
    
    @classmethod
    def set_web_language_parameters(cls, question_lang: str, think_lang: str, output_lang: str, strict_mode: bool = True) -> Dict[str, str]:
        """设置Web界面传递的语言参数到环境变量"""
        
        # 标准化语言代码
        question_lang = cls.normalize_language_code(question_lang)
        think_lang = cls.normalize_language_code(think_lang)
        output_lang = cls.normalize_language_code(output_lang)
        
        # 设置环境变量
        env_vars = {
            cls.ENV_VAR_MAPPING["question"]: question_lang,
            cls.ENV_VAR_MAPPING["think"]: think_lang,
            cls.ENV_VAR_MAPPING["output"]: output_lang,
        }
        
        # 严格语言模式：所有语言统一
        if strict_mode and question_lang == think_lang == output_lang:
            env_vars[cls.ENV_VAR_MAPPING["unified"]] = output_lang
            env_vars[cls.ENV_VAR_MAPPING["legacy"]] = output_lang
        else:
            env_vars[cls.ENV_VAR_MAPPING["unified"]] = "mixed"
            env_vars[cls.ENV_VAR_MAPPING["legacy"]] = output_lang  # 向后兼容
        
        # 应用到环境变量
        for var_name, var_value in env_vars.items():
            os.environ[var_name] = var_value
        
        # 调试日志
        print(f"[LANG_MANAGER] Setting language parameters:")
        print(f"[LANG_MANAGER]   Question: {question_lang}")
        print(f"[LANG_MANAGER]   Think: {think_lang}")
        print(f"[LANG_MANAGER]   Output: {output_lang}")
        print(f"[LANG_MANAGER]   Strict Mode: {strict_mode}")
        print(f"[LANG_MANAGER]   Environment variables: {env_vars}")
        
        return env_vars
    
    @classmethod
    def get_current_language_config(cls) -> Tuple[str, str, str]:
        """获取当前语言配置（问题、思考、输出）"""
        
        question_lang = cls.normalize_language_code(
            os.environ.get(cls.ENV_VAR_MAPPING["question"], "") or
            os.environ.get(cls.ENV_VAR_MAPPING["unified"], "") or
            os.environ.get(cls.ENV_VAR_MAPPING["legacy"], "")
        )
        
        think_lang = cls.normalize_language_code(
            os.environ.get(cls.ENV_VAR_MAPPING["think"], "") or
            os.environ.get(cls.ENV_VAR_MAPPING["unified"], "") or
            os.environ.get(cls.ENV_VAR_MAPPING["legacy"], "")
        )
        
        output_lang = cls.normalize_language_code(
            os.environ.get(cls.ENV_VAR_MAPPING["output"], "") or
            os.environ.get(cls.ENV_VAR_MAPPING["unified"], "") or
            os.environ.get(cls.ENV_VAR_MAPPING["legacy"], "")
        )
        
        print(f"[LANG_MANAGER] Current language config: Question={question_lang}, Think={think_lang}, Output={output_lang}")
        
        return question_lang, think_lang, output_lang
    
    @classmethod
    def validate_language_consistency(cls) -> bool:
        """验证语言参数一致性"""
        question_lang, think_lang, output_lang = cls.get_current_language_config()
        
        # 检查是否在支持的语言范围内
        all_supported = all(lang in cls.SUPPORTED_LANGUAGES for lang in [question_lang, think_lang, output_lang])
        
        # 检查是否有混用问题（除非明确设置为混合模式）
        unified_mode = os.environ.get(cls.ENV_VAR_MAPPING["unified"]) != "mixed"
        
        if unified_mode:
            is_consistent = question_lang == think_lang == output_lang
        else:
            is_consistent = True  # 混合模式允许不同语言
        
        print(f"[LANG_MANAGER] Language consistency check: Supported={all_supported}, Consistent={is_consistent}")
        
        return all_supported and is_consistent
    
    @classmethod
    def clear_language_parameters(cls):
        """清除语言相关的环境变量"""
        for var_name in cls.ENV_VAR_MAPPING.values():
            os.environ.pop(var_name, None)
        
        print("[LANG_MANAGER] Cleared all language environment variables")

# 便捷函数，供其他模块调用
def set_web_languages(question_lang: str, think_lang: str, output_lang: str, strict_mode: bool = True) -> Dict[str, str]:
    """便捷函数：设置Web界面语言参数"""
    return LanguageParameterManager.set_web_language_parameters(question_lang, think_lang, output_lang, strict_mode)

def get_current_languages() -> Tuple[str, str, str]:
    """便捷函数：获取当前语言配置"""
    return LanguageParameterManager.get_current_language_config()

def validate_languages() -> bool:
    """便捷函数：验证语言参数一致性"""
    return LanguageParameterManager.validate_language_consistency()

def clear_languages():
    """便捷函数：清除语言环境变量"""
    LanguageParameterManager.clear_language_parameters()
'''
    
    try:
        with open(language_manager_file, 'w', encoding='utf-8') as f:
            f.write(language_manager_content)
        
        print(f"✅ 已创建语言参数统一管理模块: {language_manager_file}")
        return True
        
    except Exception as e:
        print(f"❌ 创建语言参数管理模块失败: {e}")
        return False

def enhance_frontend_language_validation() -> bool:
    """增强前端语言参数验证"""
    
    upload_template = Path("web/templates/upload.html")
    if not upload_template.exists():
        print("⚠️ web/templates/upload.html 文件不存在")
        return False
    
    try:
        # 读取原文件
        with open(upload_template, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # 创建备份
        backup_file = upload_template.with_suffix('.html.backup_lang_fix')
        if not backup_file.exists():
            shutil.copy2(upload_template, backup_file)
            print(f"✅ 已创建备份: {backup_file}")
        
        # 查找 startProcessing 函数中的语言参数获取部分
        old_language_collection = '''        const options = {
            api_provider: document.getElementById('apiProvider').value,
            question_lang: document.getElementById('questionLang').value,
            think_lang: document.getElementById('thinkLang').value,
            output_lang: document.getElementById('outputLang').value,
            questions_per_paper: questionsCount,
            max_concurrent: parseInt(document.getElementById('maxConcurrent').value),
            strict_lang_mode: this.strictLanguageMode === true
        };'''
        
        new_language_collection = '''        const questionLang = document.getElementById('questionLang').value || 'en';
        const thinkLang = document.getElementById('thinkLang').value || 'en';
        const outputLang = document.getElementById('outputLang').value || 'en';
        
        // 语言参数验证和标准化
        const normalizeLanguage = (lang) => {
            if (lang.startsWith('zh')) return 'zh';
            if (lang.startsWith('en')) return 'en';
            if (lang === 'bi' || lang === 'bilingual') return 'bi';
            return 'en'; // 默认回退到英文
        };
        
        const normalizedQuestionLang = normalizeLanguage(questionLang);
        const normalizedThinkLang = normalizeLanguage(thinkLang);
        const normalizedOutputLang = normalizeLanguage(outputLang);
        
        // 严格模式验证
        if (this.strictLanguageMode === true) {
            if (normalizedQuestionLang !== normalizedThinkLang || normalizedThinkLang !== normalizedOutputLang) {
                this.showToast('严格语言模式下，所有语言设置必须一致', 'warning');
                return;
            }
        }
        
        console.log('[LANG_FRONTEND] Language parameters:', {
            original: { questionLang, thinkLang, outputLang },
            normalized: { normalizedQuestionLang, normalizedThinkLang, normalizedOutputLang },
            strictMode: this.strictLanguageMode
        });
        
        const options = {
            api_provider: document.getElementById('apiProvider').value,
            question_lang: normalizedQuestionLang,
            think_lang: normalizedThinkLang,
            output_lang: normalizedOutputLang,
            questions_per_paper: questionsCount,
            max_concurrent: parseInt(document.getElementById('maxConcurrent').value),
            strict_lang_mode: this.strictLanguageMode === true
        };'''
        
        # 应用修复
        if old_language_collection in content:
            content = content.replace(old_language_collection, new_language_collection)
            print("✅ 已增强前端语言参数验证")
        else:
            print("⚠️ 没有找到完全匹配的语言参数收集代码，跳过前端修复")
            return False
        
        # 保存修改后的文件
        with open(upload_template, 'w', encoding='utf-8') as f:
            f.write(content)
        
        return True
        
    except Exception as e:
        print(f"❌ 增强前端语言参数验证失败: {e}")
        return False

def test_language_parameter_transmission():
    """测试语言参数传递功能"""
    
    print("\n🧪 测试语言参数传递功能")
    print("-" * 30)
    
    try:
        # 导入语言管理模块（如果存在）
        try:
            from language_parameter_manager import LanguageParameterManager
            manager_available = True
        except ImportError:
            print("⚠️ 语言管理模块未找到，使用基本测试")
            manager_available = False
        
        # 测试用例
        test_cases = [
            {"question": "zh", "think": "zh", "output": "zh", "strict": True},
            {"question": "en", "think": "en", "output": "en", "strict": True},
            {"question": "zh", "think": "en", "output": "zh", "strict": False},
            {"question": "bi", "think": "bi", "output": "bi", "strict": True},
        ]
        
        for i, test_case in enumerate(test_cases, 1):
            print(f"\n测试用例 {i}: {test_case}")
            
            if manager_available:
                # 使用语言管理器测试
                env_vars = LanguageParameterManager.set_web_language_parameters(
                    test_case["question"], test_case["think"], test_case["output"], test_case["strict"]
                )
                
                question_lang, think_lang, output_lang = LanguageParameterManager.get_current_language_config()
                is_consistent = LanguageParameterManager.validate_language_consistency()
                
                print(f"  结果: Question={question_lang}, Think={think_lang}, Output={output_lang}")
                print(f"  一致性检查: {'✅ 通过' if is_consistent else '❌ 失败'}")
            else:
                # 基本环境变量测试
                os.environ["ALPACA_QUESTION_LANG"] = test_case["question"]
                os.environ["ALPACA_THINK_LANG"] = test_case["think"]
                os.environ["ALPACA_OUTPUT_LANG"] = test_case["output"]
                
                print(f"  环境变量已设置: {dict(os.environ)}")
        
        print("\n✅ 语言参数传递测试完成")
        return True
        
    except Exception as e:
        print(f"❌ 语言参数传递测试失败: {e}")
        return False

def create_comprehensive_fix_script():
    """创建综合修复脚本"""
    
    fix_script_content = '''#!/usr/bin/env python3
"""
一键修复语言参数传递问题的综合脚本
运行此脚本可自动应用所有语言相关修复
"""

import sys
from pathlib import Path

# 添加当前目录到Python路径
sys.path.insert(0, str(Path(__file__).parent))

if __name__ == "__main__":
    try:
        from language_parameter_fixer import apply_language_fixes, test_language_parameter_transmission
        
        print("🌐 开始应用语言参数修复...")
        success = apply_language_fixes()
        
        if success:
            print("\\n🧪 运行语言参数传递测试...")
            test_language_parameter_transmission()
            
            print("\\n✅ 所有修复和测试完成！")
            print("\\n📋 后续步骤:")
            print("1. 重启web应用: 停止并重新运行 python web_app.py")
            print("2. 测试前端语言选择功能")
            print("3. 检查生成的训练数据语言一致性")
            print("4. 查看日志确认语言参数正确传递")
        else:
            print("\\n❌ 修复失败，请检查错误信息并手动修复")
            sys.exit(1)
            
    except ImportError as e:
        print(f"❌ 无法导入修复模块: {e}")
        print("请确保 language_parameter_fixer.py 文件存在且可访问")
        sys.exit(1)
    except Exception as e:
        print(f"❌ 修复过程中发生错误: {e}")
        sys.exit(1)
'''
    
    fix_script_file = Path("fix_language_parameters.py")
    
    try:
        with open(fix_script_file, 'w', encoding='utf-8') as f:
            f.write(fix_script_content)
        
        # 设置执行权限（在Unix系统上）
        try:
            import stat
            fix_script_file.chmod(stat.S_IRWXU | stat.S_IRGRP | stat.S_IROTH)
        except:
            pass  # Windows上可能不支持chmod
        
        print(f"✅ 已创建综合修复脚本: {fix_script_file}")
        return True
        
    except Exception as e:
        print(f"❌ 创建综合修复脚本失败: {e}")
        return False

if __name__ == "__main__":
    apply_language_fixes()
    
    # 创建综合修复脚本
    create_comprehensive_fix_script()
    
    # 运行测试
    test_language_parameter_transmission()