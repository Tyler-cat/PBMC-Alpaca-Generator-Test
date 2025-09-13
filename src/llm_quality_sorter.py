"""
LLM质量排序模块
使用大语言模型对问题进行质量评估和智能排序
"""

import asyncio
from typing import List, Dict, Any, Optional, Tuple
from loguru import logger
from dataclasses import dataclass
import json
import time

from .api_client import BaseAPIClient, APIClientFactory
from .config import load_config, get_available_providers
from .question_validator import QuestionMeta


@dataclass
class LLMQualityScore:
    """LLM质量评分结果"""
    question_id: str
    overall_score: float  # 0-10分
    medical_relevance: float  # 医学相关性 0-10
    question_clarity: float  # 问题清晰度 0-10
    knowledge_depth: float  # 知识深度 0-10
    reasoning_complexity: float  # 推理复杂度 0-10
    educational_value: float  # 教育价值 0-10
    feedback: str  # LLM反馈
    rank_reason: str  # 排序理由


class LLMQualitySorter:
    """基于LLM的问题质量排序器"""
    
    def __init__(self, api_client: Optional[BaseAPIClient] = None):
        self.api_client = api_client
        self._processing_call_stack = []  # 调用栈跟踪，防止递归
        self._max_call_depth = 3  # 最大调用深度
        self._batch_retry_counts = {}  # 批次重试计数器
        self._max_batch_retries = 2  # 每批次最大重试次数
        self._consecutive_api_failures = 0  # 连续API失败计数器
        self._ensure_api_client()
    
    def _ensure_api_client(self):
        """确保API客户端可用"""
        if self.api_client:
            return
        
        try:
            app_config = load_config()
            available_providers = get_available_providers(app_config)
            
            if not available_providers:
                raise ValueError("没有可用的API提供商")
            
            # 优先使用默认提供商
            provider_name = app_config.default_provider
            api_config = available_providers.get(provider_name)
            
            if not api_config:
                # 使用第一个可用提供商
                provider_name = next(iter(available_providers))
                api_config = available_providers[provider_name]
                logger.info(f"[LLM_SORTER] 使用备用API提供商: {provider_name}")
            
            # 验证API密钥
            if not api_config.api_key or api_config.api_key.startswith('<') or api_config.api_key.startswith('your-'):
                raise ValueError(f"API密钥未配置或无效: {provider_name}")
            
            self.api_client = APIClientFactory.create_client(api_config)
            logger.info(f"[LLM_SORTER] 使用API提供商: {provider_name}, 模型: {api_config.model}")
            
        except Exception as e:
            logger.error(f"[LLM_SORTER] API客户端初始化失败: {e}")
            raise
    
    def _enter_processing_context(self, method_name: str, batch_id: str = None) -> bool:
        """进入处理上下文，检查调用深度和循环"""
        context_id = f"{method_name}:{batch_id}" if batch_id else method_name
        
        # 检查调用栈深度
        if len(self._processing_call_stack) >= self._max_call_depth:
            logger.error(f"[LLM_SORTER] 🚨 检测到可能的深层递归调用，深度: {len(self._processing_call_stack)}")
            logger.error(f"[LLM_SORTER] 🚨 调用栈: {' -> '.join(self._processing_call_stack)}")
            return False
        
        # 检查是否存在循环调用
        if context_id in self._processing_call_stack:
            logger.error(f"[LLM_SORTER] 🚨 检测到循环调用: {context_id}")
            logger.error(f"[LLM_SORTER] 🚨 当前调用栈: {' -> '.join(self._processing_call_stack)}")
            return False
        
        # 检查批次重试次数
        if batch_id:
            retry_count = self._batch_retry_counts.get(batch_id, 0)
            if retry_count >= self._max_batch_retries:
                logger.error(f"[LLM_SORTER] 🚨 批次 {batch_id} 重试次数超限: {retry_count}")
                return False
        
        # 安全进入处理上下文
        self._processing_call_stack.append(context_id)
        logger.debug(f"[LLM_SORTER] 🔄 进入处理上下文: {context_id}, 调用深度: {len(self._processing_call_stack)}")
        return True
    
    def _exit_processing_context(self, method_name: str, batch_id: str = None):
        """退出处理上下文"""
        context_id = f"{method_name}:{batch_id}" if batch_id else method_name
        
        if self._processing_call_stack and self._processing_call_stack[-1] == context_id:
            self._processing_call_stack.pop()
            logger.debug(f"[LLM_SORTER] ✅ 退出处理上下文: {context_id}, 剩余调用深度: {len(self._processing_call_stack)}")
        else:
            logger.warning(f"[LLM_SORTER] ⚠️ 处理上下文不匹配: 期望 {context_id}, 实际栈顶: {self._processing_call_stack[-1] if self._processing_call_stack else 'empty'}")
    
    def _increment_batch_retry(self, batch_id: str):
        """增加批次重试计数"""
        self._batch_retry_counts[batch_id] = self._batch_retry_counts.get(batch_id, 0) + 1
        logger.debug(f"[LLM_SORTER] 📈 批次 {batch_id} 重试计数: {self._batch_retry_counts[batch_id]}")
    
    def _reset_processing_state(self):
        """重置处理状态（用于异常恢复）"""
        logger.info(f"[LLM_SORTER] 🔄 重置处理状态，清空调用栈（深度: {len(self._processing_call_stack)}）")
        self._processing_call_stack.clear()
        self._batch_retry_counts.clear()
        self._consecutive_api_failures = 0  # 重置连续失败计数器
    
    async def sort_questions_by_quality(
        self,
        questions: List[QuestionMeta],
        target_count: int,
        paper_context: str = "",
        sort_lang: str = "zh"
    ) -> List[QuestionMeta]:
        """
        使用LLM对问题进行质量排序和筛选 - 强制进行质量评估，带循环检测
        
        Args:
            questions: 待排序的问题列表
            target_count: 目标输出数量（严格遵守）
            paper_context: 论文上下文（用于相关性判断）
            sort_lang: 排序语言
        
        Returns:
            排序后的高质量问题列表（严格等于target_count或questions总数）
        """
        
        # 重置处理状态，防止上一次异常留下的状态污染
        self._reset_processing_state()
        
        # 进入主处理上下文
        if not self._enter_processing_context("sort_questions_by_quality"):
            logger.error(f"[LLM_SORTER] 🚨 无法进入主处理上下文，使用降级策略")
            return self._emergency_fallback_sort(questions, target_count)
        
        try:
            logger.info(f"[LLM_SORTER] 🚀 强制LLM质量排序 - 候选问题: {len(questions)}, 目标数量: {target_count}")
            
            # 分批处理大量问题，避免API截断
            batch_size = min(15, len(questions))  # 降低批次大小避免截断
            all_scored_questions = []
            
            for i in range(0, len(questions), batch_size):
                batch = questions[i:i + batch_size]
                batch_id = f"batch_{i//batch_size + 1}"
                logger.info(f"[LLM_SORTER] 📊 正在评估第 {i//batch_size + 1} 批次，问题数: {len(batch)}")
                
                # 根据批次大小选择处理方式，带循环检测
                if len(batch) > 10:
                    # 使用分块处理大批次
                    batch_scores = await self._safe_batch_score_questions_chunked(batch, paper_context, sort_lang, batch_id, chunk_size=8)
                else:
                    # 直接处理小批次
                    batch_scores = await self._safe_score_questions_direct(batch, paper_context, sort_lang, batch_id)
                
                all_scored_questions.extend(batch_scores)
                
                # 避免API调用过快
                await asyncio.sleep(2)
            
            # 按分数排序 - 多重排序确保质量
            sorted_questions = sorted(
                all_scored_questions, 
                key=lambda x: (
                    x[1].overall_score,  # 主要排序：总体分数
                    x[1].medical_relevance,  # 次要排序：医学相关性
                    x[1].educational_value  # 辅助排序：教育价值
                ), 
                reverse=True
            )
            
            # 根据实际情况选择合适数量的问题
            if len(questions) <= target_count:
                # 如果总问题数不超过目标，全部返回（但按质量排序）
                selected_questions = [q for q, _ in sorted_questions]
                logger.info(f"[LLM_SORTER] 📋 问题总数({len(questions)}) ≤ 目标数量({target_count})，全部返回但按LLM质量排序")
            else:
                # 严格选择target_count个问题
                selected_questions = [q for q, _ in sorted_questions[:target_count]]
                logger.info(f"[LLM_SORTER] 📋 从 {len(questions)} 个问题中选择 {target_count} 个最高质量问题")
            
            # 确保数量控制
            if len(selected_questions) != min(target_count, len(questions)):
                logger.warning(f"[LLM_SORTER] 数量控制异常 - 预期: {min(target_count, len(questions))}, 实际: {len(selected_questions)}")
                
                # 补充或截断逻辑
                expected_count = min(target_count, len(questions))
                if len(selected_questions) < expected_count:
                    remaining_needed = expected_count - len(selected_questions)
                    remaining_questions = [q for q in questions if q not in selected_questions][:remaining_needed]
                    selected_questions.extend(remaining_questions)
                    logger.info(f"[LLM_SORTER] 从剩余问题中补充了 {len(remaining_questions)} 个问题")
                elif len(selected_questions) > expected_count:
                    selected_questions = selected_questions[:expected_count]
                    logger.info(f"[LLM_SORTER] 截断问题列表至目标数量 {expected_count}")
            
            # 记录排序统计
            self._log_sorting_stats(all_scored_questions, selected_questions, target_count)
            
            return selected_questions
            
        except Exception as e:
            logger.error(f"[LLM_SORTER] 🚨 主排序处理异常: {e}")
            return self._emergency_fallback_sort(questions, target_count)
        finally:
            # 退出主处理上下文
            self._exit_processing_context("sort_questions_by_quality")
    
    def _emergency_fallback_sort(self, questions: List[QuestionMeta], target_count: int) -> List[QuestionMeta]:
        """紧急降级排序（当主流程完全失败时使用）"""
        logger.warning(f"[LLM_SORTER] 🛡️ 启用紧急降级排序，问题数: {len(questions)}, 目标数: {target_count}")
        
        # 基于现有分数进行基础排序
        scored_questions = []
        for question in questions:
            base_score = getattr(question, 'scores', {}).get('relevance_score', 0.5)
            # 简单的基础评分
            emergency_score = LLMQualityScore(
                question_id=getattr(question, 'content_hash', ''),
                overall_score=base_score * 10,
                medical_relevance=base_score * 10,
                question_clarity=7.0,
                knowledge_depth=6.0,
                reasoning_complexity=5.0,
                educational_value=base_score * 8,
                feedback="紧急降级排序",
                rank_reason="系统异常，使用基础排序"
            )
            scored_questions.append((question, emergency_score))
        
        # 按分数排序
        scored_questions.sort(key=lambda x: x[1].overall_score, reverse=True)
        
        # 返回目标数量的问题
        selected_count = min(target_count, len(questions))
        selected_questions = [q for q, _ in scored_questions[:selected_count]]
        
        logger.info(f"[LLM_SORTER] 🛡️ 紧急降级排序完成，返回 {len(selected_questions)} 个问题")
        return selected_questions
    
    async def _safe_score_questions_direct(
        self,
        questions: List[QuestionMeta],
        paper_context: str,
        lang: str,
        batch_id: str
    ) -> List[Tuple[QuestionMeta, LLMQualityScore]]:
        """安全的直接评分方法，带循环检测"""
        
        if not self._enter_processing_context("score_questions_direct", batch_id):
            logger.error(f"[LLM_SORTER] 🚨 无法进入直接评分上下文，批次: {batch_id}")
            self._increment_batch_retry(batch_id)
            return self._fallback_basic_scoring(questions, paper_context)
        
        try:
            return await self._score_questions_direct(questions, paper_context, lang)
        except Exception as e:
            logger.error(f"[LLM_SORTER] 🚨 直接评分异常，批次: {batch_id}, 错误: {e}")
            self._increment_batch_retry(batch_id)
            return self._fallback_basic_scoring(questions, paper_context)
        finally:
            self._exit_processing_context("score_questions_direct", batch_id)
    
    async def _safe_batch_score_questions_chunked(
        self,
        questions: List[QuestionMeta],
        paper_context: str,
        lang: str,
        batch_id: str,
        chunk_size: int = 10
    ) -> List[Tuple[QuestionMeta, LLMQualityScore]]:
        """安全的分块评分方法，带循环检测"""
        
        if not self._enter_processing_context("batch_score_questions_chunked", batch_id):
            logger.error(f"[LLM_SORTER] 🚨 无法进入分块评分上下文，批次: {batch_id}")
            self._increment_batch_retry(batch_id)
            return self._fallback_basic_scoring(questions, paper_context)
        
        try:
            return await self._batch_score_questions_chunked(questions, paper_context, lang, chunk_size)
        except Exception as e:
            logger.error(f"[LLM_SORTER] 🚨 分块评分异常，批次: {batch_id}, 错误: {e}")
            self._increment_batch_retry(batch_id)
            return self._fallback_basic_scoring(questions, paper_context)
        finally:
            self._exit_processing_context("batch_score_questions_chunked", batch_id)
    
    async def _batch_score_questions(
        self,
        questions: List[QuestionMeta],
        paper_context: str,
        lang: str = "zh"
    ) -> List[Tuple[QuestionMeta, LLMQualityScore]]:
        """批量对问题进行质量评分，带降级机制"""
        
        # 直接处理小批次，避免递归调用
        return await self._score_questions_direct(questions, paper_context, lang)
        
    async def _score_questions_direct(
        self,
        questions: List[QuestionMeta],
        paper_context: str,
        lang: str = "zh"
    ) -> List[Tuple[QuestionMeta, LLMQualityScore]]:
        """直接评分问题（无递归调用）"""
        
        # 构建批量评分prompt
        scoring_prompt = self._build_batch_scoring_prompt(questions, paper_context, lang)
        
        # 调用LLM进行评分
        max_retries = 2  # 减少重试次数
        for attempt in range(max_retries):
            try:
                async with self.api_client:
                    response = await self._robust_llm_request(scoring_prompt, lang, "批量质量评分")
                    
                    if response:
                        # 解析评分结果
                        scores = self._parse_scoring_response(response, questions)
                        if scores and len(scores) >= len(questions) * 0.5:  # 至少解析出一半的评分
                            logger.info(f"[LLM_SORTER] ✅ 成功解析 {len(scores)}/{len(questions)} 个问题评分")
                            # 对未评分的问题补充默认评分
                            scored_questions = {q for q, _ in scores}
                            for q in questions:
                                if q not in scored_questions:
                                    scores.append((q, self._create_default_score(q)))
                                    logger.debug(f"[LLM_SORTER] 为问题补充默认评分: {q.text[:50]}...")
                            return scores
                        else:
                            logger.warning(f"[LLM_SORTER] 评分解析失败或结果不足，尝试 {attempt + 1}/{max_retries}")
                    else:
                        logger.warning(f"[LLM_SORTER] LLM返回空响应，尝试 {attempt + 1}/{max_retries}")
                        
            except Exception as e:
                logger.error(f"[LLM_SORTER] 批量评分异常 (尝试 {attempt + 1}/{max_retries}): {e}")
                
            if attempt < max_retries - 1:
                await asyncio.sleep(2 ** attempt)  # 指数退避
        
        # LLM评分完全失败，启用降级机制
        logger.error("[LLM_SORTER] 🔄 LLM批量评分完全失败，启用基础排序降级机制")
        return self._fallback_basic_scoring(questions, paper_context)
    
    async def _batch_score_questions_chunked(
        self,
        questions: List[QuestionMeta],
        paper_context: str,
        lang: str = "zh",
        chunk_size: int = 10
    ) -> List[Tuple[QuestionMeta, LLMQualityScore]]:
        """分批处理问题评分（无递归调用）"""
        all_scores = []
        
        logger.info(f"[LLM_SORTER] 📦 开始分批处理 {len(questions)} 个问题，每批 {chunk_size} 个")
        
        for i in range(0, len(questions), chunk_size):
            chunk = questions[i:i + chunk_size]
            batch_num = i // chunk_size + 1
            logger.info(f"[LLM_SORTER] 📊 正在评估第 {batch_num} 批次，问题数: {len(chunk)}")
            
            try:
                # 使用直接评分方法，避免递归调用
                chunk_scores = await self._score_questions_direct(chunk, paper_context, lang)
                all_scores.extend(chunk_scores)
                logger.info(f"   ✅ 子批次{batch_num}完成: {len(chunk_scores)}个评分")
                
                # 批次间短暂延迟，避免API频率限制
                if i + chunk_size < len(questions):
                    await asyncio.sleep(1.0)
                    
            except Exception as e:
                logger.error(f"[LLM_SORTER] 子批次{batch_num}失败: {e}")
                # 对失败的批次使用基础评分
                chunk_basic_scores = self._fallback_basic_scoring(chunk, paper_context)
                all_scores.extend(chunk_basic_scores)
                logger.info(f"   🛡️ 子批次{batch_num}使用基础评分: {len(chunk_basic_scores)}个评分")
        
        logger.info(f"[LLM_SORTER] 📦 分批处理完成，总共获得 {len(all_scores)} 个评分")
        return all_scores
    
    def _fallback_basic_scoring(
        self,
        questions: List[QuestionMeta],
        paper_context: str
    ) -> List[Tuple[QuestionMeta, LLMQualityScore]]:
        """基础评分降级机制 - 基于关键词和现有质量指标"""
        logger.info(f"[LLM_SORTER] 🛡️ 启用基础评分降级机制，处理 {len(questions)} 个问题")
        
        scores = []
        context_lower = paper_context.lower()
        
        # 高价值关键词
        high_value_keywords = [
            'pbmc', 'peripheral blood mononuclear', '外周血单核细胞',
            'immune', 'immunology', '免疫', '细胞因子', 'cytokine',
            'signaling pathway', '信号通路', 'molecular mechanism', '分子机制',
            'gene expression', '基因表达', 'protein', '蛋白质',
            'cell differentiation', '细胞分化', 'apoptosis', '凋亡'
        ]
        
        for question in questions:
            question_lower = question.text.lower()
            
            # 基于现有质量指标
            base_score = getattr(question, 'scores', {}).get('relevance_score', 0.5)
            
            # 关键词匹配加分
            keyword_score = 0
            for keyword in high_value_keywords:
                if keyword in question_lower or keyword in context_lower:
                    keyword_score += 0.1
            
            # 问题长度和复杂度评估
            length_score = min(len(question.text) / 100, 0.3)  # 适当长度加分
            complexity_score = 0.2 if '?' in question.text and len(question.text.split()) > 5 else 0
            
            # 综合评分
            total_score = min(base_score + keyword_score + length_score + complexity_score, 1.0)
            
            # 创建基础LLM评分对象
            llm_score = LLMQualityScore(
                medical_relevance=total_score * 10,
                question_clarity=min(8.0, total_score * 10 + 1),
                knowledge_depth=min(7.0, total_score * 8 + 2),
                reasoning_complexity=min(6.0, total_score * 7 + 1),
                educational_value=min(8.0, total_score * 9 + 1),
                total_score=total_score * 10,
                rank=0,  # 将在后续排序中设置
                feedback="基础评分降级机制",
                rank_reason="LLM评分失败，使用关键词和质量指标评分"
            )
            
            scores.append((question, llm_score))
        
        # 按总分排序
        scores.sort(key=lambda x: x[1].total_score, reverse=True)
        
        # 设置排名
        for i, (question, score) in enumerate(scores):
            score.rank = i + 1
        
        logger.info(f"[LLM_SORTER] 🛡️ 基础评分完成，最高分: {scores[0][1].total_score:.1f}，最低分: {scores[-1][1].total_score:.1f}")
        
        return scores
    
    async def _robust_llm_request(self, prompt: str, lang: str = "zh", operation: str = "LLM请求") -> str:
        """强健的LLM请求方法，带降级机制和智能错误处理"""
        max_retries = 2  # 减少重试次数
        base_delay = 1.0
        consecutive_failures = 0  # 连续失败计数
        max_consecutive_failures = 3  # 最大连续失败次数
        
        # 检查是否应该快速失败（避免无意义重试）
        if hasattr(self, '_consecutive_api_failures'):
            consecutive_failures = getattr(self, '_consecutive_api_failures', 0)
            if consecutive_failures >= max_consecutive_failures:
                logger.warning(f"[LLM_SORTER] 🚨 连续API失败次数达到{consecutive_failures}，跳过此次请求避免无限重试")
                return ""
        
        for attempt in range(max_retries + 1):
            try:
                if attempt > 0:
                    delay = base_delay * (2 ** (attempt - 1))
                    logger.warning(f"[LLM_SORTER] 🔄 {operation} 重试 {attempt}/{max_retries} - 延迟 {delay:.1f}秒")
                    await asyncio.sleep(delay)
                
                start_time = time.time()
                
                # 添加请求超时保护，避免长时间挂起
                try:
                    response = await asyncio.wait_for(
                        self.api_client.generate_medical_answer(prompt, lang, allow_truncation=True),
                        timeout=120  # 2分钟超时
                    )
                except asyncio.TimeoutError:
                    logger.error(f"[LLM_SORTER] ⏰ {operation} 请求超时 (120秒)")
                    raise Exception("API请求超时")
                
                generation_time = time.time() - start_time
                
                if response and response.strip():
                    logger.info(f"[LLM_SORTER] ✅ {operation} 成功 - 耗时: {generation_time:.2f}秒, 输出长度: {len(response)} 字符")
                    # 重置连续失败计数
                    self._consecutive_api_failures = 0
                    return response.strip()
                else:
                    logger.warning(f"[LLM_SORTER] ⚠️ {operation} 返回空内容 - 耗时: {generation_time:.2f}秒")
                    
                    # 增加连续失败计数
                    self._consecutive_api_failures = getattr(self, '_consecutive_api_failures', 0) + 1
                    
                    if attempt == max_retries:
                        logger.error(f"[LLM_SORTER] ❌ {operation} 所有重试均失败，返回空响应")
                        return ""
                    continue
                    
            except asyncio.CancelledError:
                # 处理任务取消
                logger.warning(f"[LLM_SORTER] 🛑 {operation} 任务被取消")
                raise
            except Exception as e:
                error_type = type(e).__name__
                error_message = str(e)
                
                # 增加连续失败计数
                self._consecutive_api_failures = getattr(self, '_consecutive_api_failures', 0) + 1
                
                # 根据错误类型决定是否继续重试
                should_retry = self._should_retry_on_error(error_type, error_message)
                
                logger.error(f"[LLM_SORTER] ❌ {operation} 异常 (尝试 {attempt + 1}/{max_retries + 1}): {error_type}: {error_message}")
                
                if not should_retry:
                    logger.error(f"[LLM_SORTER] 🛑 错误类型不适合重试: {error_type}")
                    break
                
                if attempt == max_retries:
                    logger.error(f"[LLM_SORTER] ❌ {operation} 最终失败，已用尽所有重试")
                    break
                continue
        
        return ""
    
    def _should_retry_on_error(self, error_type: str, error_message: str) -> bool:
        """判断是否应该在特定错误上重试"""
        
        # 不应该重试的错误类型（立即失败）
        no_retry_errors = {
            'AuthenticationError',  # 认证错误
            'PermissionError',      # 权限错误
            'ValueError',           # 参数错误
            'TypeError',           # 类型错误
            'KeyError',            # 键错误
        }
        
        # 应该重试的网络相关错误
        retry_errors = {
            'TimeoutError',        # 超时错误
            'ConnectionError',     # 连接错误
            'HTTPException',       # HTTP异常
            'ClientError',         # 客户端错误
            'ServerError',         # 服务器错误
        }
        
        if error_type in no_retry_errors:
            return False
        
        if error_type in retry_errors:
            return True
        
        # 检查错误消息中的特定模式
        error_message_lower = error_message.lower()
        
        # 不重试的错误消息模式
        no_retry_patterns = [
            'invalid api key',
            'unauthorized',
            'access denied',
            'quota exceeded',
            'rate limit exceeded',
            'invalid model',
            'model not found'
        ]
        
        for pattern in no_retry_patterns:
            if pattern in error_message_lower:
                logger.debug(f"[LLM_SORTER] 🚫 检测到不重试错误模式: {pattern}")
                return False
        
        # 默认情况下，允许重试未知错误（但有限制次数）
        return True
    
    def _build_batch_scoring_prompt(
        self,
        questions: List[QuestionMeta],
        paper_context: str,
        lang: str = "zh"
    ) -> str:
        """构建批量评分prompt - 优化版本，减少token消耗"""
        
        # 简化问题列表，只包含核心信息
        questions_text = ""
        for i, q in enumerate(questions, 1):
            # 截断过长的问题文本
            question_text = q.text[:150] + "..." if len(q.text) > 150 else q.text
            questions_text += f"{i}. {question_text}\n"
        
        # 提取论文核心关键词，而不是完整内容
        context_keywords = self._extract_key_terms(paper_context)
        
        if lang == "zh":
            # 大幅简化prompt，减少token消耗
            prompt = f"""作为PBMC/免疫研究专家，对以下问题评分排序。

核心概念：{context_keywords}

问题列表：
{questions_text}

评估要求：按医学价值、清晰度、深度评分(0-10)。

输出JSON格式：
{{
  "scores": [
    {{"id": 1, "score": 8.5, "rank": 1}},
    {{"id": 2, "score": 7.2, "rank": 2}}
  ]
}}"""
        else:
            prompt = f"""As PBMC/immune research expert, score and rank these questions.

Key concepts: {context_keywords}

Questions:
{questions_text}

Score by medical value, clarity, depth (0-10).

Output JSON:
{{
  "scores": [
    {{"id": 1, "score": 8.5, "rank": 1}},
    {{"id": 2, "score": 7.2, "rank": 2}}
  ]
}}"""
        
        return prompt
    
    def _extract_key_terms(self, context: str, max_terms: int = 10) -> str:
        """从上下文中提取关键术语，减少token消耗"""
        
        # 高价值关键词列表
        key_terms = [
            'PBMC', '外周血单核细胞', 'peripheral blood mononuclear',
            '免疫', 'immune', 'cytokine', '细胞因子',
            'signaling', '信号', 'pathway', '通路',
            'gene', '基因', 'protein', '蛋白',
            'cell', '细胞', 'expression', '表达'
        ]
        
        found_terms = []
        context_lower = context.lower()
        
        for term in key_terms:
            if term.lower() in context_lower:
                found_terms.append(term)
                if len(found_terms) >= max_terms:
                    break
        
        return ", ".join(found_terms[:max_terms]) if found_terms else "免疫细胞研究"
    
    def _parse_scoring_response(
        self,
        response: str,
        questions: List[QuestionMeta]
    ) -> List[Tuple[QuestionMeta, LLMQualityScore]]:
        """解析LLM评分响应 - 优化版本，支持简化JSON格式"""
        
        logger.debug(f"[LLM_SORTER] 开始解析LLM响应 - 长度: {len(response)}字符")
        
        # 尝试解析简化JSON格式
        try:
            # 清理响应文本
            response_clean = response.strip()
            
            # 移除可能的markdown包装
            if response_clean.startswith('```'):
                lines = response_clean.split('\n')
                if len(lines) > 2:
                    response_clean = '\n'.join(lines[1:-1])
            
            # 解析JSON
            data = json.loads(response_clean)
            
            results = []
            scores_data = data.get('scores', [])
            
            for score_item in scores_data:
                question_id = score_item.get('id', 0)
                if 1 <= question_id <= len(questions):
                    question = questions[question_id - 1]
                    score_value = float(score_item.get('score', 5.0))
                    
                    # 创建LLMQualityScore对象
                    llm_score = LLMQualityScore(
                        medical_relevance=score_value,
                        question_clarity=min(score_value + 0.5, 10.0),
                        knowledge_depth=min(score_value + 0.3, 10.0),
                        reasoning_complexity=min(score_value + 0.2, 10.0),
                        educational_value=min(score_value + 0.4, 10.0),
                        total_score=score_value,
                        rank=score_item.get('rank', 0),
                        feedback=f"LLM评分: {score_value:.1f}",
                        rank_reason="基于简化LLM评估"
                    )
                    
                    results.append((question, llm_score))
            
            if results:
                # 按分数排序
                results.sort(key=lambda x: x[1].total_score, reverse=True)
                # 更新排名
                for i, (question, score) in enumerate(results):
                    score.rank = i + 1
                
                logger.info(f"[LLM_SORTER] ✅ 简化JSON解析成功 - 获得 {len(results)} 个有效评分")
                return results
                
        except json.JSONDecodeError as e:
            logger.debug(f"[LLM_SORTER] 简化JSON解析失败: {e}")
        except Exception as e:
            logger.debug(f"[LLM_SORTER] 解析异常: {e}")
        
        # 如果简化格式解析失败，尝试兼容旧格式
        try:
            return self._parse_legacy_json_format(response, questions)
        except Exception as e:
            logger.debug(f"[LLM_SORTER] 旧格式解析也失败: {e}")
        
        # 所有解析策略失败
        logger.error("[LLM_SORTER] 所有JSON解析策略失败")
        logger.debug(f"[LLM_SORTER] 原始响应: {response[:500]}...")
        return []
    
    def _parse_legacy_json_format(self, response: str, questions: List[QuestionMeta]) -> List[Tuple[QuestionMeta, LLMQualityScore]]:
        """解析遗留的复杂JSON格式"""
        
        response_clean = response.strip()
        data = json.loads(response_clean)
        
        results = []
        evaluations = data.get('evaluations', [])
        
        for eval_item in evaluations:
            question_id = eval_item.get('question_id', 0)
            if 1 <= question_id <= len(questions):
                question = questions[question_id - 1]
                
                llm_score = LLMQualityScore(
                    medical_relevance=float(eval_item.get('medical_relevance', 5.0)),
                    question_clarity=float(eval_item.get('question_clarity', 5.0)),
                    knowledge_depth=float(eval_item.get('knowledge_depth', 5.0)),
                    reasoning_complexity=float(eval_item.get('reasoning_complexity', 5.0)),
                    educational_value=float(eval_item.get('educational_value', 5.0)),
                    total_score=float(eval_item.get('overall_score', eval_item.get('total_score', 5.0))),
                    rank=eval_item.get('rank', 0),
                    feedback=eval_item.get('feedback', ""),
                    rank_reason=eval_item.get('rank_reason', "")
                )
                
                results.append((question, llm_score))
        
        # 按分数排序并更新排名
        results.sort(key=lambda x: x[1].total_score, reverse=True)
        for i, (question, score) in enumerate(results):
            score.rank = i + 1
        
        return results
        
        if response_clean.endswith('```'):
            response_clean = response_clean[:-3]
        
        response_clean = response_clean.strip()
        data = json.loads(response_clean)
        return self._extract_evaluations_from_data(data, questions)
    
    def _parse_partial_json(self, response: str, questions: List[QuestionMeta]) -> List[Tuple[QuestionMeta, LLMQualityScore]]:
        """解析部分JSON（处理截断的响应）"""
        import re
        
        # 查找第一个完整的JSON对象
        json_pattern = r'\{[^{}]*(?:\{[^{}]*\}[^{}]*)*\}'
        matches = re.finditer(json_pattern, response, re.DOTALL)
        
        for match in matches:
            try:
                json_str = match.group(0)
                # 尝试修复常见的JSON错误
                json_str = self._fix_common_json_errors(json_str)
                data = json.loads(json_str)
                
                if 'evaluations' in data:
                    results = self._extract_evaluations_from_data(data, questions)
                    if results:
                        return results
            except:
                continue
        
        return []
    
    def _parse_fallback_json(self, response: str, questions: List[QuestionMeta]) -> List[Tuple[QuestionMeta, LLMQualityScore]]:
        """回退JSON解析（从响应中提取分数）"""
        import re
        
        # 提取数字分数的模式
        score_patterns = [
            r'overall_score["\']?\s*:\s*([\d.]+)',
            r'总分["\']?\s*:\s*([\d.]+)',
            r'score["\']?\s*:\s*([\d.]+)',
            r'(分数|评分)["\']?\s*:\s*([\d.]+)'
        ]
        
        scores = []
        for pattern in score_patterns:
            matches = re.findall(pattern, response, re.IGNORECASE)
            if matches:
                for match in matches:
                    try:
                        score_val = float(match if isinstance(match, str) else match[-1])
                        if 0 <= score_val <= 10:
                            scores.append(score_val)
                    except:
                        continue
                break
        
        # 如果找到分数，为每个问题分配
        if scores:
            results = []
            for i, question in enumerate(questions):
                score_val = scores[i] if i < len(scores) else (scores[0] if scores else 5.0)
                
                score = LLMQualityScore(
                    question_id=str(i),
                    overall_score=score_val,
                    medical_relevance=score_val,
                    question_clarity=score_val,
                    knowledge_depth=score_val,
                    reasoning_complexity=score_val,
                    educational_value=score_val,
                    feedback=f"回退解析获得分数: {score_val}",
                    rank_reason="回退解析"
                )
                
                results.append((question, score))
            
            return results
        
        return []
    
    def _fix_common_json_errors(self, json_str: str) -> str:
        """修复常见的JSON错误"""
        # 移除末尾的逗号
        json_str = re.sub(r',\s*}', '}', json_str)
        json_str = re.sub(r',\s*]', ']', json_str)
        
        # 修复缺失的引号
        json_str = re.sub(r'(\w+)\s*:', r'"\1":', json_str)
        
        return json_str
    
    def _extract_evaluations_from_data(self, data: dict, questions: List[QuestionMeta]) -> List[Tuple[QuestionMeta, LLMQualityScore]]:
        """从解析的数据中提取评估结果"""
        evaluations = data.get('evaluations', [])
        if not evaluations:
            return []
        
        results = []
        for eval_data in evaluations:
            question_id = eval_data.get('question_id', 1) - 1  # 转换为0索引
            
            if 0 <= question_id < len(questions):
                question = questions[question_id]
                
                score = LLMQualityScore(
                    question_id=str(question_id),
                    overall_score=float(eval_data.get('overall_score', 5.0)),
                    medical_relevance=float(eval_data.get('medical_relevance', 5.0)),
                    question_clarity=float(eval_data.get('question_clarity', 5.0)),
                    knowledge_depth=float(eval_data.get('knowledge_depth', 5.0)),
                    reasoning_complexity=float(eval_data.get('reasoning_complexity', 5.0)),
                    educational_value=float(eval_data.get('educational_value', 5.0)),
                    feedback=eval_data.get('feedback', ''),
                    rank_reason=eval_data.get('rank_reason', '')
                )
                
                results.append((question, score))
        
        return results
    
    def _validate_parsing_results(self, results: List[Tuple[QuestionMeta, LLMQualityScore]], questions: List[QuestionMeta]) -> List[Tuple[QuestionMeta, LLMQualityScore]]:
        """验证解析结果的有效性"""
        if not results:
            return []
        
        # 检查数量匹配
        if len(results) < len(questions) * 0.5:  # 至少解析了50%的问题
            logger.warning(f"[LLM_SORTER] 解析结果数量不足: {len(results)}/{len(questions)}")
            return []
        
        # 检查分数合理性
        valid_results = []
        for question, score in results:
            if (0 <= score.overall_score <= 10 and 
                0 <= score.medical_relevance <= 10 and
                0 <= score.question_clarity <= 10):
                valid_results.append((question, score))
        
        if len(valid_results) < len(results) * 0.8:  # 至少有80%有效
            logger.warning(f"[LLM_SORTER] 有效结果数量不足: {len(valid_results)}/{len(results)}")
            return []
        
        return valid_results
    
    def _create_default_score(self, question: QuestionMeta) -> LLMQualityScore:
        """创建默认评分（当LLM评分失败时使用）"""
        return LLMQualityScore(
            question_id=getattr(question, 'content_hash', ''),
            overall_score=5.0,  # 中等分数
            medical_relevance=5.0,
            question_clarity=5.0,
            knowledge_depth=5.0,
            reasoning_complexity=5.0,
            educational_value=5.0,
            feedback="LLM评分失败，使用默认分数",
            rank_reason="默认排序"
        )
    
    def _log_sorting_stats(
        self,
        all_scored: List[Tuple[QuestionMeta, LLMQualityScore]],
        selected: List[QuestionMeta],
        target_count: int
    ):
        """记录排序统计信息"""
        
        if not all_scored:
            return
        
        all_scores = [score.overall_score for _, score in all_scored]
        selected_scores = [score.overall_score for q, score in all_scored if q in selected]
        
        logger.info(f"[LLM_SORTER] 📊 质量排序统计:")
        logger.info(f"   - 候选问题: {len(all_scored)}")
        logger.info(f"   - 最终选择: {len(selected)}/{target_count}")
        logger.info(f"   - 候选分数范围: {min(all_scores):.1f} - {max(all_scores):.1f}")
        logger.info(f"   - 候选平均分: {sum(all_scores)/len(all_scores):.1f}")
        
        if selected_scores:
            logger.info(f"   - 选中分数范围: {min(selected_scores):.1f} - {max(selected_scores):.1f}")
            logger.info(f"   - 选中平均分: {sum(selected_scores)/len(selected_scores):.1f}")
            logger.info(f"   - 分数提升: {sum(selected_scores)/len(selected_scores) - sum(all_scores)/len(all_scores):.1f}分")
