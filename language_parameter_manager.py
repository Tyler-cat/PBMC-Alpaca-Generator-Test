#!/usr/bin/env python3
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
