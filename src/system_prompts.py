"""
系统提示词管理
集中管理用于答案生成等场景的 system prompt，便于统一调整与复用
"""

from typing import Literal

OutputLang = Literal["en", "zh", "bi"]


def get_answer_system_prompt(output_lang: OutputLang = "en", forbid_cot: bool = True) -> str:
    """获取答案生成的系统提示词

    参数:
      - output_lang: 期望输出语言，默认英文
      - forbid_cot: 是否禁止泄露链式思维细节
    """
    lang_line = {
        "en": "Answer MUST be in English only.",
        "zh": "回答必须为中文。",
        "bi": "Provide bilingual answer: Chinese / English."
    }.get(output_lang, "Answer MUST be in English only.")

    cot_line = (
        "Do NOT reveal chain-of-thought or internal step-by-step reasoning; provide final reasoning summary only."
        if forbid_cot else
        "Provide concise reasoning when appropriate."
    )

    return (
        "You are a medical expert. Provide precise, evidence-grounded answers using professional terminology.\n"
        f"{lang_line}\n"
        f"{cot_line}\n"
        "Cite or refer to evidence at a high level (no long verbatim quotes).\n"
        "Be specific, structured, and clinically meaningful when applicable.\n"
        "The final answer may include GitHub-flavored Markdown tables and mermaid diagrams when useful.\n"
    )




def get_think_system_prompt(output_lang: OutputLang = "en", forbid_cot: bool = True) -> str:
    """可发布叙事型思维链提示：英文、五段式叙事、证据锚定、避免内部步骤链字样"""
    lang_line = "Output must be in English only." if output_lang == "en" else (
        "输出必须是中文。" if output_lang == "zh" else "Provide bilingual English/Chinese output."
    )
    cot_line = (
        "Do NOT reveal internal step-by-step reasoning; produce a publishable scientific rationale."
        if forbid_cot else
        "Provide concise reasoning when appropriate."
    )

    return (
        f"{lang_line}\n"
        f"{cot_line}\n"
        "Write a cohesive five-part narrative anchored to provided evidence/excerpts:\n"
        "1) Problem Deconstruction — clinical/biological objective, variables, endpoints.\n"
        "2) Evidence Appraisal — direct vs. indirect findings, plausibility, limitations.\n"
        "3) Mechanistic Reasoning — molecules/cell-types/pathways interactions with causal links.\n"
        "4) Alternatives & Discriminating Tests — plausible alternatives and 1–2 concrete tests.\n"
        "5) Synthesis & Limits — the most defensible conclusion and key uncertainties.\n"
        "Each section must reference 1–2 input terms (genes/pathways/markers/cell types/assays).\n"
        "Avoid generic filler and meta-commentary."
    )
