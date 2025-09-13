"""
PBMC免疫细胞专用问题生成模板
用于医学大模型训练语料的问题生成
"""

class PBMCPromptTemplate:
    """PBMC免疫细胞问题生成提示词模板"""
    
    @staticmethod
    def get_question_generation_prompt(language: str = 'zh') -> str:
        """获取问题生成的提示词模板，支持多语言"""
        if language == 'en':
            return PBMCPromptTemplate._get_english_question_generation_prompt()
        elif language == 'bi':
            return PBMCPromptTemplate._get_bilingual_question_generation_prompt()
        else:
            return PBMCPromptTemplate._get_chinese_question_generation_prompt()
    
    @staticmethod
    def _get_chinese_question_generation_prompt() -> str:
        """中文问题生成提示词"""
        return """你现在是一位同时具备生物信息学、免疫学、临床医学和分子生物学背景的专家。你将阅读的是与人类免疫细胞，尤其是外周血单个核细胞（PBMC）相关的重要研究文献。你的任务是为一个面向医学场景的大语言模型（医学大模型）提取训练语料。该模型旨在能够自动理解个体化的生物信息学分析结果，并结合已有医学知识和研究成果，推断个体的免疫状态、疾病风险与潜在机制，并最终生成医学建议报告。

这个医学模型将接收的输入数据来自个体的PBMC的scRNA-seq或bulk RNA-seq分析结果，这些分析均为与健康人群PBMC进行对比得到的差异信息。数据内容包括：

1. PBMC整体的差异表达基因；
2. PBMC整体的通路富集分析结果（如KEGG、GO）；
3. 各类免疫细胞的比例（如T/B/NK/单核细胞等）；
4. 各类免疫细胞的差异表达基因；
5. 各类免疫细胞的通路富集结果。

其中前3项可通过bulk RNA-seq和scRNA-seq得到，后两项特有于scRNA-seq。

**你的任务要求：**
基于以下论文内容，生成高质量的问题，这些问题应该能够帮助医学大模型学习如何从PBMC或免疫细胞分析结果中推断医学意义。

**优先提取的内容类型：**
✅ 优先提取来自PBMC的免疫细胞分析结果，包括其差异基因、通路、比例变化、激活状态等；
✅ 也可以提取非PBMC来源的免疫细胞信息，如肿瘤浸润淋巴细胞（TIL）、脑部或肺部组织中的免疫细胞，只要其起点明确是"免疫细胞"；
⚠ 必须标注清楚这些免疫细胞的来源组织或解剖部位，如"肿瘤组织中的巨噬细胞"或"脑脊液中的T细胞"；
❌ 不允许提取非免疫细胞的信息，如"宫颈上皮细胞中某基因上调"，即使这项发现与疾病有关，也不属于目标语料；
✅ 允许保留模糊或边界性的信息，只要它可能对未来模型的医学推理有启发作用。

**问题生成策略：**
- 对关键发现（如重要基因表达变化、关键通路激活、免疫细胞比例异常）进行多角度问题生成
- 对次要发现进行少角度或单角度问题生成
- 每个问题都应该是独立的，不重复
- 问题应该涵盖不同层次：分子机制、细胞功能、临床意义、疾病关联等

**<think>智能推理要求：**
为每个问题生成高质量的推理过程，要求：
1. **概念理解**：首先明确问题涉及的核心医学概念和生物学机制
2. **知识整合**：基于免疫学、分子生物学理论进行推理，不要直接复述原文
3. **逻辑分析**：从机制层面分析因果关系，展示推理逻辑
4. **医学解释**：用医学专业知识解释现象背后的生物学原理
5. **结论推导**：基于理论知识得出合理结论，避免简单摘录文献

**输出要求：**
请以JSON格式输出，包含一个"questions"数组，每个问题对象应包含以下字段：
- "question": 问题内容
- "reasoning_guidance": 推理指导（指导如何从医学理论角度思考这个问题）
- "knowledge_concepts": 需要运用的医学知识概念（数组）
- "analysis_type": 分析类型（如"differential_gene_expression", "pathway_enrichment", "cell_proportion", "immune_activation"等）
- "importance": 重要程度（"high", "medium", "low"）
- "reasoning_approach": 推理方法（"mechanism_based", "comparative_analysis", "pathway_inference", "clinical_correlation"等）

**论文内容：**
{content}

请生成{questions_count}个高质量的问题。"""

    @staticmethod
    def _get_english_question_generation_prompt() -> str:
        """英文问题生成提示词"""
        return """You are an expert with backgrounds in bioinformatics, immunology, clinical medicine, and molecular biology. You will be reading important research literature related to human immune cells, especially peripheral blood mononuclear cells (PBMC). Your task is to extract training data for a large language model designed for medical scenarios (medical LLM). This model aims to automatically understand individualized bioinformatics analysis results, combine existing medical knowledge and research findings, infer individual immune status, disease risk and potential mechanisms, and ultimately generate medical advisory reports.

The input data this medical model will receive comes from individual PBMC scRNA-seq or bulk RNA-seq analysis results, which are differential information obtained by comparison with healthy population PBMC. Data content includes:

1. Differentially expressed genes in overall PBMC;
2. Pathway enrichment analysis results for overall PBMC (such as KEGG, GO);
3. Proportions of various immune cell types (such as T/B/NK/monocytes, etc.);
4. Differentially expressed genes in various immune cell types;
5. Pathway enrichment results for various immune cell types.

Items 1-3 can be obtained through bulk RNA-seq and scRNA-seq, while items 4-5 are specific to scRNA-seq.

**Your Task Requirements:**
Based on the following paper content, generate high-quality questions that can help the medical large model learn how to infer medical significance from PBMC or immune cell analysis results.

**Priority Content Types for Extraction:**
✅ Prioritize extracting immune cell analysis results from PBMC, including differential genes, pathways, proportion changes, activation states, etc.;
✅ Also extract immune cell information from non-PBMC sources, such as tumor-infiltrating lymphocytes (TIL), immune cells in brain or lung tissues, as long as their origin is clearly "immune cells";
⚠ Must clearly annotate the source tissue or anatomical location of these immune cells, such as "macrophages in tumor tissue" or "T cells in cerebrospinal fluid";
❌ Do not extract information about non-immune cells, such as "upregulation of certain genes in cervical epithelial cells", even if this finding is disease-related, it does not belong to target data;
✅ Allow retention of ambiguous or borderline information, as long as it may be inspiring for future model medical reasoning.

**Question Generation Strategy:**
- Generate multi-angle questions for key findings (such as important gene expression changes, key pathway activation, immune cell proportion abnormalities)
- Generate few-angle or single-angle questions for secondary findings
- Each question should be independent and non-repetitive
- Questions should cover different levels: molecular mechanisms, cellular functions, clinical significance, disease associations, etc.

**<think> Intelligent Reasoning Requirements:**
Generate high-quality reasoning processes for each question, requiring:
1. **Conceptual Understanding**: First clarify core medical concepts and biological mechanisms involved in the question
2. **Knowledge Integration**: Reason based on immunology and molecular biology theory, don't directly quote original text
3. **Logical Analysis**: Analyze causal relationships from mechanism level, demonstrate reasoning logic
4. **Medical Interpretation**: Use medical professional knowledge to explain biological principles behind phenomena
5. **Conclusion Derivation**: Draw reasonable conclusions based on theoretical knowledge, avoid simple text extraction

**Output Requirements:**
Please output in JSON format, containing a "questions" array, each question object should include the following fields:
- "question": Question content
- "reasoning_guidance": Reasoning guidance (how to think about this question from medical theory perspective)
- "knowledge_concepts": Medical knowledge concepts that need to be applied (array)
- "analysis_type": Analysis type (such as "differential_gene_expression", "pathway_enrichment", "cell_proportion", "immune_activation", etc.)
- "importance": Importance level ("high", "medium", "low")
- "reasoning_approach": Reasoning method ("mechanism_based", "comparative_analysis", "pathway_inference", "clinical_correlation", etc.)

**Paper Content:**
{content}

Please generate {questions_count} high-quality questions."""

    @staticmethod
    def _get_bilingual_question_generation_prompt() -> str:
        """双语问题生成提示词"""
        return """You are an expert with backgrounds in bioinformatics, immunology, clinical medicine, and molecular biology. / 你现在是一位同时具备生物信息学、免疫学、临床医学和分子生物学背景的专家。

Your task is to extract training data for a medical large language model designed for medical scenarios. / 你的任务是为一个面向医学场景的大语言模型提取训练语料。

**Task Requirements / 任务要求：**
Based on the following paper content, generate high-quality questions about PBMC or immune cell analysis results. / 基于以下论文内容，生成关于PBMC或免疫细胞分析结果的高质量问题。

**Priority Content Types / 优先提取的内容类型：**
✅ Prioritize PBMC immune cell analysis results / 优先提取来自PBMC的免疫细胞分析结果
✅ Include non-PBMC immune cell information with clear source annotation / 包含非PBMC来源的免疫细胞信息，需明确标注来源
❌ Exclude non-immune cell information / 不包含非免疫细胞信息

**<think> Intelligent Reasoning / <think>智能推理要求：**
Generate high-quality reasoning for each question / 为每个问题生成高质量推理过程：
1. Conceptual understanding / 概念理解：First clarify core medical concepts and biological mechanisms / 首先明确核心医学概念和生物学机制
2. Knowledge integration / 知识整合：Reason based on immunology theory, don't quote mechanically / 基于免疫学理论推理而非机械引用
3. Logical analysis / 逻辑分析：Analyze causal relationships from mechanism level / 从机制层面分析因果关系
4. Medical interpretation / 医学解释：Use professional knowledge to explain biological principles / 用专业知识解释生物学原理
5. Conclusion derivation / 结论推导：Draw conclusions based on theoretical knowledge / 基于理论知识得出结论

**Output Requirements / 输出要求：**
Please output in JSON format with "questions" array. Each question object should include: / 请以JSON格式输出，包含"questions"数组，每个问题对象应包含：
- "question": Question content / 问题内容
- "reasoning_guidance": Reasoning guidance from medical theory perspective / 医学理论视角的推理指导
- "knowledge_concepts": Medical knowledge concepts to apply / 需要应用的医学知识概念
- "analysis_type": Analysis type / 分析类型
- "importance": Importance level ("high", "medium", "low") / 重要程度
- "reasoning_approach": Reasoning method / 推理方法

**Paper Content / 论文内容：**
{content}

Please generate {questions_count} high-quality questions. / 请生成{questions_count}个高质量的问题。"""

    @staticmethod
    def get_validation_prompt() -> str:
        """获取问题质量验证的提示词模板"""
        return """请评估以下生成的医学问题的质量。评估标准包括：

1. **相关性**：问题是否与PBMC或免疫细胞分析直接相关
2. **科学性**：问题是否基于科学事实，没有明显错误
3. **独特性**：问题是否独特，避免重复
4. **实用性**：问题是否有助于医学大模型学习推理

请对每个问题进行评分（1-10分）并提供简短的评价。

问题列表：
{questions}

请以JSON格式返回评估结果，包含每个问题的评分和评价。"""

    @staticmethod
    def get_deduplication_prompt() -> str:
        """获取问题去重的提示词模板"""
        return """请分析以下问题列表，识别出重复或高度相似的问题。

判断标准：
1. 问题的核心概念相同
2. 询问的医学知识点相同
3. 表述方式不同但实质相同

请返回：
1. 重复问题组列表
2. 每组中推荐保留的最佳问题
3. 最终的去重问题列表

问题列表：
{questions}

请以JSON格式返回去重结果。"""

    @staticmethod
    def get_context_analysis_prompt() -> str:
        """获取上下文分析的提示词模板，用于识别重要内容"""
        return """请分析以下医学论文内容，识别出与PBMC或免疫细胞相关的重要信息。

分析重点：
1. 识别免疫细胞类型和来源
2. 差异表达基因和通路
3. 细胞比例变化
4. 疾病关联
5. 分析方法（如CIBERSORT、flow cytometry等）

请按重要程度对内容进行分类：
- 高重要性：关键发现、重要机制
- 中重要性：支持性发现、相关信息
- 低重要性：背景信息、次要发现

论文内容：
{content}

请以JSON格式返回分析结果，包含重要性分类和关键概念提取。"""

class PromptManager:
    """提示词管理器"""
    
    def __init__(self, questions_per_paper: int = 35, language: str = 'zh'):
        self.template = PBMCPromptTemplate()
        self.questions_per_paper = questions_per_paper
        self.language = self._normalize_language(language)
        print(f"[DEBUG] PromptManager initialized with language: {self.language}")
    
    def _normalize_language(self, lang: str) -> str:
        """标准化语言代码"""
        if not lang:
            return 'zh'
        lang = lang.lower()
        if lang.startswith('zh'):
            return 'zh'
        elif lang.startswith('en'):
            return 'en'
        elif lang == 'bi' or lang == 'bilingual':
            return 'bi'
        else:
            return 'zh'  # 默认中文
    
    def format_generation_prompt(self, content: str) -> str:
        """格式化问题生成提示词，支持多语言"""
        return self.template.get_question_generation_prompt(self.language).format(
            content=content,
            questions_count=self.questions_per_paper
        )
    
    def format_validation_prompt(self, questions: list) -> str:
        """格式化问题验证提示词"""
        questions_text = "\n".join([f"{i+1}. {q.get('question', '')}" for i, q in enumerate(questions)])
        return self.template.get_validation_prompt().format(questions=questions_text)
    
    def format_deduplication_prompt(self, questions: list) -> str:
        """格式化问题去重提示词"""
        questions_text = "\n".join([f"{i+1}. {q.get('question', '')}" for i, q in enumerate(questions)])
        return self.template.get_deduplication_prompt().format(questions=questions_text)
    
    def format_context_analysis_prompt(self, content: str) -> str:
        """格式化上下文分析提示词"""
        return self.template.get_context_analysis_prompt().format(content=content)
    
    def get_content_preview(self, content: str, max_length: int = 2000) -> str:
        """获取内容预览，用于长文本的处理"""
        if len(content) <= max_length:
            return content
        
        # 尝试在段落边界截断
        truncated = content[:max_length]
        last_period = truncated.rfind('.')
        last_newline = truncated.rfind('\n')
        
        cut_point = max(last_period, last_newline)
        if cut_point > max_length // 2:
            return content[:cut_point + 1] + "\n\n[内容已截断...]"
        else:
            return truncated + "...[内容已截断]"
    
    def validate_content_relevance(self, content: str) -> float:
        """验证内容与PBMC/免疫细胞的相关性（0-1分数）"""
        # 关键词匹配计分
        immune_keywords = [
            'pbmc', 'peripheral blood mononuclear cells', 'immune cells', 'immunology',
            't cells', 'b cells', 'nk cells', 'monocytes', 'macrophages', 'dendritic cells',
            'cytokines', 'inflammation', 'immune response', 'immune system',
            'flow cytometry', 'cibersort', 'immune infiltration',
            '免疫细胞', '外周血单核细胞', '免疫', '炎症', 'T细胞', 'B细胞', 'NK细胞'
        ]
        
        content_lower = content.lower()
        matches = sum(1 for keyword in immune_keywords if keyword in content_lower)
        
        # 计算相关性分数
        relevance_score = min(matches / 10.0, 1.0)  # 最多10个关键词得满分
        
        return relevance_score
    
    def is_content_relevant(self, content: str, threshold: float = 0.1) -> bool:
        """判断内容是否与PBMC/免疫细胞研究相关"""
        relevance_score = self.validate_content_relevance(content)
        return relevance_score >= threshold
    
    def create_question_generation_prompt(self, content: str) -> str:
        """创建问题生成提示词（兼容性方法）"""
        return self.format_generation_prompt(content)
    
    def set_questions_per_paper(self, count: int):
        """设置每篇论文生成的问题数量"""
        self.questions_per_paper = count