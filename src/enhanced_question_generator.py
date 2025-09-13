"""
增强的问题生成管理器
实现多批次超量生成策略、质量排序和动态截取功能
"""

import asyncio
from typing import List, Dict, Any, Optional, Tuple
from loguru import logger
from dataclasses import dataclass
import time

from .api_client import BaseAPIClient, QuestionGenerationResponse
from .question_validator import QuestionMeta, QuestionValidator
from .quantity_controller import StrictQuantityController, QuantityControlResult


@dataclass
class BatchGenerationConfig:
    """批次生成配置"""
    target_count: int = 35  # 目标问题数量
    overgeneration_ratio: float = 2.0  # 超量生成比例
    max_batches: int = 5  # 最大批次数
    batch_size: int = 20  # 每批次问题数
    quality_threshold: float = 0.6  # 质量阈值
    use_full_text: bool = True  # 是否使用全文
    enable_dynamic_batch_size: bool = True  # 动态批次大小调整
    min_batch_size: int = 10  # 最小批次大小
    max_batch_size: int = 50  # 最大批次大小
    
    @classmethod
    def from_app_config(cls, app_config, target_count: int = None):
        """从AppConfig创建BatchGenerationConfig"""
        return cls(
            target_count=target_count or app_config.questions_per_paper,
            overgeneration_ratio=app_config.overgeneration_ratio,
            max_batches=app_config.max_generation_batches,
            batch_size=app_config.batch_size,
            quality_threshold=app_config.quality_threshold,
            use_full_text=app_config.use_full_text_input,
            enable_dynamic_batch_size=app_config.enable_dynamic_batch_size,
            min_batch_size=app_config.min_batch_size,
            max_batch_size=app_config.max_batch_size
        )
    

class EnhancedQuestionGenerator:
    """增强的问题生成器"""
    
    def __init__(self, api_client: BaseAPIClient, validator: QuestionValidator, app_config=None):
        self.api_client = api_client
        self.validator = validator
        self.app_config = app_config
        
        # 初始化严格数量控制器
        if app_config:
            self.quantity_controller = StrictQuantityController(app_config)
        else:
            self.quantity_controller = None
            logger.warning("[ENHANCED_GENERATOR] 未提供AppConfig，严格数量控制将被禁用")
    
    async def generate_raw_questions_batch(
        self,
        paper_content: str,
        paper_name: str,
        config: BatchGenerationConfig,
        lang: str = "zh"
    ) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
        """
        批量生成原始问题（不进行质量验证）
        用于分离生成和评估逻辑
        返回: (原始问题列表, 生成统计信息)
        """
        logger.info(f"🔄 开始批量生成原始问题 - 目标数量: {config.target_count}")
        
        all_raw_questions = []
        generation_stats = {
            'batches_generated': 0,
            'total_generated': 0,
            'generation_time': 0,
            'api_calls': 0,
            'token_usage': 0,
            'avg_questions_per_batch': 0,
            'failed_batches': 0
        }
        
        start_time = time.time()
        
        # 计算需要生成的总数量（超量生成）
        target_total = int(config.target_count * config.overgeneration_ratio)
        logger.info(f"🎯 计划超量生成 {target_total} 个问题用于质量筛选")
        
        # 分批生成问题
        batch_count = 0
        while len(all_raw_questions) < target_total and batch_count < config.max_batches:
            batch_count += 1
            remaining_needed = target_total - len(all_raw_questions)
            current_batch_size = min(config.batch_size, remaining_needed)
            
            logger.info(f"📝 第 {batch_count} 批次原始生成开始 - 目标: {current_batch_size}个问题")
            
            # 生成当前批次（仅生成，不验证）
            try:
                batch_questions = await self._generate_raw_batch(
                    paper_content, 
                    paper_name, 
                    current_batch_size,
                    batch_count,
                    config.use_full_text,
                    lang  # 传递语言参数
                )
                
                if batch_questions:
                    all_raw_questions.extend(batch_questions)
                    generation_stats['batches_generated'] += 1
                    generation_stats['total_generated'] += len(batch_questions)
                    logger.info(f"✅ 第 {batch_count} 批次生成完成 - 获得: {len(batch_questions)}个原始问题")
                else:
                    generation_stats['failed_batches'] += 1
                    logger.warning(f"⚠️ 第 {batch_count} 批次生成失败")
                    
            except Exception as e:
                generation_stats['failed_batches'] += 1
                logger.error(f"❌ 第 {batch_count} 批次生成异常: {e}")
                
            generation_stats['api_calls'] += 1
            
            # 防止请求过快
            await asyncio.sleep(1)
        
        generation_stats['generation_time'] = time.time() - start_time
        generation_stats['avg_questions_per_batch'] = (
            generation_stats['total_generated'] / generation_stats['batches_generated'] 
            if generation_stats['batches_generated'] > 0 else 0
        )
        
        # 记录生成统计
        logger.info(f"📋 原始问题生成完成统计:")
        logger.info(f"   - 成功批次: {generation_stats['batches_generated']}")
        logger.info(f"   - 失败批次: {generation_stats['failed_batches']}")
        logger.info(f"   - 总生成: {generation_stats['total_generated']}")
        logger.info(f"   - 平均每批次: {generation_stats['avg_questions_per_batch']:.1f}")
        logger.info(f"   - 耗时: {generation_stats['generation_time']:.2f}秒")
        
    async def generate_questions_with_dynamic_batching(
        self,
        paper_content: str,
        paper_name: str,
        config: BatchGenerationConfig,
        lang: str = "zh"
    ) -> Tuple[List[QuestionMeta], Dict[str, Any]]:
        """
        严格的动态批次生成系统 - 拒绝低于目标数量的结果
        必须超量生成 → LLM评分排序 → 精确截取目标数量
        返回: (最终问题列表, 完整统计信息)
        """
        logger.info(f"🚀 开始严格动态问题生成系统 - 论文: {paper_name[:50]}..., 目标数量: {config.target_count}")
        
        # 强制超量生成参数，确保第一轮就超过目标数量
        min_overgeneration = max(config.target_count * 1.5, config.target_count + 10)  # 至少150%或+10
        
        dynamic_stats = {
            'pipeline_start_time': time.time(),
            'total_pipeline_time': 0,
            'total_batches': 0,
            'total_api_calls': 0,
            'total_raw_generated': 0,
            'llm_evaluations': 0,
            'final_count': 0,
            'target_count': config.target_count,
            'min_overgeneration': min_overgeneration,
            'iterations': [],
            'quality_control_strict': True
        }
        
        all_final_questions = []
        iteration = 0
        max_iterations = 8  # 降低最大迭代次数，强制更高效率
        
        logger.info(f"🎯 严格数量控制模式: 目标={config.target_count}, 最小超量生成={min_overgeneration}")
        
        while len(all_final_questions) < config.target_count and iteration < max_iterations:
            iteration += 1
            needed_count = config.target_count - len(all_final_questions)
            
            # 第一轮：强制超量生成，后续轮：智能补充
            if iteration == 1:
                # 第一轮必须超量生成，确保有足够的候选
                total_needed = int(min_overgeneration)
                
                # 优化分批策略：考虑模型token限制，使用较小批次
                if total_needed > 25:  # 降低阈值，避免token限制
                    logger.info(f"💡 第1轮需求{total_needed}个问题，采用小批量分批调用策略")
                    sub_batch_size = min(20, max(10, total_needed // 3))  # 每次最多20个，最少10个
                    num_sub_batches = (total_needed + sub_batch_size - 1) // sub_batch_size
                    
                    all_sub_questions = []
                    for sub_batch in range(num_sub_batches):
                        current_sub_size = min(sub_batch_size, total_needed - len(all_sub_questions))
                        if current_sub_size <= 0:
                            break
                            
                        logger.info(f"   📝 子批次{sub_batch+1}/{num_sub_batches}: 生成{current_sub_size}个问题")
                        sub_questions = await self._generate_raw_batch(
                            paper_content, paper_name, current_sub_size, f"{iteration}-{sub_batch+1}", True, lang
                        )
                        
                        if sub_questions:
                            all_sub_questions.extend(sub_questions)
                            logger.info(f"   ✅ 子批次{sub_batch+1}完成: {len(sub_questions)}个问题")
                            
                            # 检测可能的截断：如果返回数量明显少于请求数量
                            if len(sub_questions) < current_sub_size * 0.7:  # 少于70%可能被截断
                                logger.warning(f"   ⚠️ 子批次{sub_batch+1}可能被截断: 期望{current_sub_size}个，实际{len(sub_questions)}个")
                                # 自适应调整后续批次大小
                                if sub_batch_size > 10:
                                    sub_batch_size = max(10, sub_batch_size - 5)
                                    logger.info(f"   📉 自适应调整批次大小至: {sub_batch_size}")
                        else:
                            logger.warning(f"   ⚠️ 子批次{sub_batch+1}失败，可能存在token限制或解析问题")
                            # 失败时进一步减少批次大小
                            if sub_batch_size > 8:
                                sub_batch_size = max(8, sub_batch_size - 3)
                                logger.info(f"   📉 失败自适应调整批次大小至: {sub_batch_size}")
                        
                        # 避免API过载，增加间隔
                        if sub_batch < num_sub_batches - 1:
                            await asyncio.sleep(2)  # 增加间隔至2秒
                    
                    raw_questions = all_sub_questions
                    batch_target = total_needed
                    dynamic_stats['total_api_calls'] += num_sub_batches
                    logger.info(f"💪 第1轮分批完成: 目标{batch_target}个，实际获得{len(raw_questions)}个")
                else:
                    batch_target = total_needed
                    logger.info(f"💪 第1轮单次生成: {batch_target}个问题 (目标{config.target_count}的{batch_target/config.target_count:.1f}倍)")
                    # 生成当前批次原始问题
                    raw_questions = await self._generate_raw_batch(
                        paper_content, paper_name, batch_target, iteration, True, lang
                    )
                    dynamic_stats['total_api_calls'] += 1
            else:
                # 后续轮：智能补充，考虑筛选损耗，使用较小批次避免token问题
                batch_target = min(15, max(needed_count * 2, 8))  # 降低批次大小，避免token限制
                logger.info(f"🔄 第{iteration}轮智能补充: 需要{needed_count}, 生成{batch_target}")
                # 生成当前批次原始问题
                raw_questions = await self._generate_raw_batch(
                    paper_content, paper_name, batch_target, iteration, True, lang
                )
                dynamic_stats['total_api_calls'] += 1
            
            iteration_stats = {
                'iteration': iteration,
                'needed_count': needed_count,
                'batch_target': batch_target if 'batch_target' in locals() else 0,
                'generated_count': len(raw_questions),
                'selected_count': 0,
                'start_time': time.time(),
                'is_first_round': iteration == 1
            }
            
            dynamic_stats['total_raw_generated'] += len(raw_questions)
            
            if not raw_questions:
                logger.warning(f"⚠️ 第{iteration}轮生成失败，继续下一轮")
                continue
            
            # 第一轮严格检查超量生成
            if iteration == 1 and len(raw_questions) <= config.target_count:
                logger.error(f"❌ 第一轮超量生成失败: 生成{len(raw_questions)}个 ≤ 目标{config.target_count}个")
                logger.error(f"❌ 拒绝低于目标数量的结果，终止生成")
                dynamic_stats['total_pipeline_time'] = time.time() - dynamic_stats['pipeline_start_time']
                dynamic_stats['final_count'] = 0
                dynamic_stats['success'] = False
                dynamic_stats['failure_reason'] = "First round failed to generate sufficient questions"
                return [], dynamic_stats
            
            logger.info(f"✅ 第{iteration}轮生成完成 - 获得: {len(raw_questions)}个原始问题")
            
            # 直接使用LLM进行质量排序（不进行机械验证）
            question_metas = []
            for q_dict in raw_questions:
                if isinstance(q_dict, dict) and 'question' in q_dict:
                    # Use already imported QuestionMeta from relative import
                    meta = QuestionMeta(
                        text=q_dict['question'],
                        source_paper=paper_name,
                        structured_data=q_dict
                    )
                    question_metas.append(meta)
            
            if question_metas:
                # 使用LLM进行质量排序，第一轮选取目标数量，后续轮选取需要数量
                select_count = config.target_count if iteration == 1 else needed_count
                selected_questions = await self._quality_sort_and_select(
                    question_metas, select_count, paper_content
                )
                
                iteration_stats['selected_count'] = len(selected_questions)
                dynamic_stats['llm_evaluations'] += 1
                
                # 第一轮严格检查选择结果
                if iteration == 1 and len(selected_questions) < config.target_count:
                    logger.error(f"❌ 第一轮LLM筛选后数量不足: {len(selected_questions)} < {config.target_count}")
                    logger.error(f"❌ 拒绝低于目标数量的结果，终止生成")
                    dynamic_stats['total_pipeline_time'] = time.time() - dynamic_stats['pipeline_start_time']
                    dynamic_stats['final_count'] = len(selected_questions)
                    dynamic_stats['success'] = False
                    dynamic_stats['failure_reason'] = "LLM filtering resulted in insufficient questions"
                    return [], dynamic_stats
                
                # 添加到最终结果
                all_final_questions.extend(selected_questions)
                
                logger.info(f"🎯 第{iteration}轮完成 - 选取: {len(selected_questions)}个问题, 总计: {len(all_final_questions)}/{config.target_count}")
            
            iteration_stats['end_time'] = time.time()
            iteration_stats['duration'] = iteration_stats['end_time'] - iteration_stats['start_time']
            dynamic_stats['iterations'].append(iteration_stats)
            
            # 检查是否达到目标
            if len(all_final_questions) >= config.target_count:
                logger.info(f"🎉 严格动态生成成功! 达到目标数量: {len(all_final_questions)}/{config.target_count}")
                break
            
            # 添加间隔防止过快调用
            await asyncio.sleep(2)  # 增加间隔时间
        
        # 精确截断至目标数量（严格控制）
        final_questions = all_final_questions[:config.target_count]
        
        # 最终验证：必须达到目标数量
        if len(final_questions) < config.target_count:
            logger.error(f"❌ 严格数量控制失败: 最终只获得 {len(final_questions)}/{config.target_count} 个问题")
            logger.error(f"❌ 拒绝返回不符合数量要求的结果")
            dynamic_stats['success'] = False
            dynamic_stats['failure_reason'] = "Failed to reach target count after all iterations"
            return [], dynamic_stats
        
        dynamic_stats['total_pipeline_time'] = time.time() - dynamic_stats['pipeline_start_time']
        dynamic_stats['final_count'] = len(final_questions)
        dynamic_stats['total_batches'] = iteration
        dynamic_stats['success'] = len(final_questions) == config.target_count  # 严格相等
        dynamic_stats['achievement_ratio'] = len(final_questions) / config.target_count
        
        # 记录严格动态生成统计
        logger.info(f"📊 严格动态生成完成统计:")
        logger.info(f"   - 总轮次: {dynamic_stats['total_batches']}")
        logger.info(f"   - API调用: {dynamic_stats['total_api_calls']}")
        logger.info(f"   - 原始生成: {dynamic_stats['total_raw_generated']}个")
        logger.info(f"   - LLM评估: {dynamic_stats['llm_evaluations']}次")
        logger.info(f"   - 最终输出: {dynamic_stats['final_count']}/{dynamic_stats['target_count']}")
        logger.info(f"   - 严格成功: {'是' if dynamic_stats['success'] else '否'}")
        logger.info(f"   - 达成率: {dynamic_stats['achievement_ratio']*100:.1f}%")
        logger.info(f"   - 总耗时: {dynamic_stats['total_pipeline_time']:.2f}秒")
        
        return final_questions, dynamic_stats
    
    async def assess_and_select_questions(
        self,
        raw_questions: List[Dict[str, Any]],
        paper_name: str,
        target_count: int,
        quality_threshold: float = 0.6,
        paper_content: str = ""  # 新增参数用于LLM排序
    ) -> Tuple[List[QuestionMeta], Dict[str, Any]]:
        """
        对原始问题进行质量评估和选择
        分离的质量评估逻辑
        返回: (最终问题列表, 评估统计信息)
        """
        logger.info(f"🔍 开始质量评估 - 原始问题数: {len(raw_questions)}, 目标数量: {target_count}")
        
        assessment_stats = {
            'total_assessed': len(raw_questions),
            'total_valid': 0,
            'final_selected': 0,
            'assessment_time': 0,
            'quality_distribution': {},
            'rejection_reasons': {}
        }
        
        start_time = time.time()
        
        # 直接使用LLM进行质量排序，移除机械筛选
        logger.info(f"🚀 跳过机械验证，直接使用LLM进行质量排序")
        
        # 将原始问题转换为QuestionMeta对象供 LLM 排序使用
        question_metas = []
        for q_dict in raw_questions:
            if isinstance(q_dict, dict) and 'question' in q_dict:
                # Use already imported QuestionMeta from relative import
                meta = QuestionMeta(
                    text=q_dict['question'],
                    source_paper=paper_name,
                    structured_data=q_dict  # 保留原始结构化数据
                )
                question_metas.append(meta)
        
        assessment_stats['total_valid'] = len(question_metas)
        
        logger.info(f"✅ 转换完成 - 可用问题: {len(question_metas)}/{len(raw_questions)}")
        
        # 直接使用LLM质量排序和截取
        final_questions = await self._quality_sort_and_select(question_metas, target_count, paper_content)
        assessment_stats['final_selected'] = len(final_questions)
        assessment_stats['assessment_time'] = time.time() - start_time
        assessment_stats['quality_distribution'] = self._analyze_quality_distribution(final_questions)
        
        logger.info(f"📊 质量评估完成统计:")
        logger.info(f"   - 原始问题: {assessment_stats['total_assessed']}")
        logger.info(f"   - 转换成功: {assessment_stats['total_valid']}")  
        logger.info(f"   - LLM最终选择: {assessment_stats['final_selected']}")
        logger.info(f"   - 转换成功率: {assessment_stats['total_valid']/assessment_stats['total_assessed']*100:.1f}%")
        logger.info(f"   - LLM选择率: {assessment_stats['final_selected']/assessment_stats['total_valid']*100:.1f}%" if assessment_stats['total_valid'] > 0 else "   - LLM选择率: 0%")
        logger.info(f"   - 耗时: {assessment_stats['assessment_time']:.2f}秒")
        
        return final_questions, assessment_stats
    
    async def _generate_raw_batch(
        self, 
        paper_content: str, 
        paper_name: str, 
        batch_size: int,
        batch_num: int,
        use_full_text: bool = True,
        lang: str = "zh"
    ) -> List[Dict[str, Any]]:
        """生成单个批次的原始问题（不进行验证）"""
        
        # 构建批次prompt
        if use_full_text:
            prompt = self._build_full_text_prompt(paper_content, paper_name, batch_size, batch_num, lang)
        else:
            # 原有的分块逻辑（保留兼容性）
            prompt = self._build_chunk_prompt(paper_content, paper_name, batch_size, batch_num)
        
        try:
            # 调用API生成问题
            response = await self.api_client.generate_questions(prompt)
            
            if response.success and response.questions:
                logger.debug(f"🔍 批次 {batch_num} API调用成功 - 返回 {len(response.questions)} 个原始问题")
                return response.questions
            else:
                logger.error(f"🔴 批次 {batch_num} 生成失败: {response.error_message}")
                return []
                
        except Exception as e:
            logger.error(f"🔴 批次 {batch_num} 生成异常: {type(e).__name__} - {str(e)}")
            return []
    
    async def generate_questions_with_enhanced_pipeline(
        self,
        paper_content: str,
        paper_name: str,
        config: BatchGenerationConfig,
        lang: str = "zh"
    ) -> Tuple[List[QuestionMeta], Dict[str, Any]]:
        """
        增强的多批次超量生成管道
        采用分离式生成→评估→排序→截取的策略
        返回: (最终问题列表, 完整统计信息)
        """
        logger.info(f"🚀 开始增强问题生成管道 - 论文: {paper_name[:50]}...")
        
        pipeline_stats = {
            'pipeline_start_time': time.time(),
            'total_pipeline_time': 0,
            'generation_stats': {},
            'assessment_stats': {},
            'quantity_control_result': {},
            'final_output': {}
        }
        
        # 如果启用了严格数量控制，计算实际生成目标
        if self.quantity_controller and self.app_config.strict_quantity_control:
            overgen_target, min_acceptable, max_acceptable = self.quantity_controller.calculate_generation_target(config.target_count)
            logger.info(f"🎯 严格数量控制激活:")
            logger.info(f"   - 基础目标: {config.target_count}")
            logger.info(f"   - 超量生成目标: {overgen_target}")
            logger.info(f"   - 最小可接受: {min_acceptable}")
            logger.info(f"   - 最大可接受: {max_acceptable}")
        else:
            overgen_target = int(config.target_count * config.overgeneration_ratio)
            logger.info(f"🔄 使用标准超量生成: {overgen_target}")
        
        # 阶段1: 动态批量生成（直接达到目标数量）
        logger.info(f"📝 阶段1: 动态批量生成至目标数量")
        
        # 直接使用动态生成系统
        final_questions, dynamic_generation_stats = await self.generate_questions_with_dynamic_batching(
            paper_content, paper_name, config, lang
        )
        pipeline_stats['generation_stats'] = dynamic_generation_stats
        
        if not final_questions:
            logger.error("❌ 动态生成失败: 未能生成任何问题")
            pipeline_stats['total_pipeline_time'] = time.time() - pipeline_stats['pipeline_start_time']
            return [], pipeline_stats
        
        logger.info(f"✅ 动态生成完成: 直接获得 {len(final_questions)} 个高质量问题")
        
        # 跳过阶段2和3（已在动态生成中完成）
        logger.info(f"⏭️  跳过阶段2和3: 已在动态生成中完成LLM筛选")
        
        # 阶段4: 最终统计和输出
        pipeline_stats['total_pipeline_time'] = time.time() - pipeline_stats['pipeline_start_time']
        pipeline_stats['final_output'] = {
            'final_question_count': len(final_questions),
            'success_rate': len(final_questions) / config.target_count if config.target_count > 0 else 0,
            'dynamic_generation_success': dynamic_generation_stats.get('success', False),
            'total_iterations': dynamic_generation_stats.get('total_batches', 0),
            'total_api_calls': dynamic_generation_stats.get('total_api_calls', 0),
            'total_raw_generated': dynamic_generation_stats.get('total_raw_generated', 0)
        }
        
        # 记录管道完成统计
        logger.info(f"🎯 增强管道完成统计:")
        logger.info(f"   - 管道总耗时: {pipeline_stats['total_pipeline_time']:.2f}秒")
        logger.info(f"   - 最终输出: {len(final_questions)} 个问题")
        logger.info(f"   - 目标达成率: {pipeline_stats['final_output']['success_rate']*100:.1f}%")
        logger.info(f"   - 动态生成成功: {'是' if pipeline_stats['final_output']['dynamic_generation_success'] else '否'}")
        logger.info(f"   - 总迭代次数: {pipeline_stats['final_output']['total_iterations']}")
        logger.info(f"   - 总API调用: {pipeline_stats['final_output']['total_api_calls']}")
        
        return final_questions, pipeline_stats
        
    async def generate_questions_with_quality_control(
        self,
        paper_content: str,
        paper_name: str,
        config: BatchGenerationConfig
    ) -> Tuple[List[QuestionMeta], Dict[str, Any]]:
        """
        多批次超量生成并质量控制
        返回: (最终问题列表, 生成统计信息)
        """
        logger.info(f"📋 开始多批次问题生成 - 目标数量: {config.target_count}, 超量比例: {config.overgeneration_ratio}")
        
        all_questions = []
        generation_stats = {
            'batches_generated': 0,
            'total_generated': 0,
            'total_valid': 0,
            'final_selected': 0,
            'generation_time': 0,
            'quality_distribution': {},
            'api_calls': 0,
            'token_usage': 0
        }
        
        start_time = time.time()
        
        # 计算需要生成的总数量（超量生成）
        target_total = int(config.target_count * config.overgeneration_ratio)
        logger.info(f"🎯 计划超量生成 {target_total} 个问题用于质量筛选")
        
        # 分批生成问题
        batch_count = 0
        while len(all_questions) < target_total and batch_count < config.max_batches:
            batch_count += 1
            remaining_needed = target_total - len(all_questions)
            current_batch_size = min(config.batch_size, remaining_needed)
            
            logger.info(f"🔄 第 {batch_count} 批次生成开始 - 目标: {current_batch_size}个问题")
            
            # 生成当前批次
            batch_questions = await self._generate_batch(
                paper_content, 
                paper_name, 
                current_batch_size,
                batch_count,
                config.use_full_text
            )
            
            generation_stats['batches_generated'] += 1
            generation_stats['api_calls'] += 1
            generation_stats['total_generated'] += len(batch_questions)
            
            # 验证批次问题质量
            if batch_questions:
                valid_questions = await self.validator.validate_questions(batch_questions)
                all_questions.extend(valid_questions)
                generation_stats['total_valid'] += len(valid_questions)
                
                logger.info(f"✅ 第 {batch_count} 批次完成 - 生成: {len(batch_questions)}, 有效: {len(valid_questions)}")
            else:
                logger.warning(f"⚠️ 第 {batch_count} 批次生成失败")
                
            # 防止请求过快
            await asyncio.sleep(1)
        
        # 质量排序和截取
        final_questions = await self._quality_sort_and_select(all_questions, config.target_count, paper_content)
        
        generation_stats['final_selected'] = len(final_questions)
        generation_stats['generation_time'] = time.time() - start_time
        generation_stats['quality_distribution'] = self._analyze_quality_distribution(final_questions)
        
        # 记录最终统计
        logger.info(f"📊 问题生成完成统计:")
        logger.info(f"   - 批次数: {generation_stats['batches_generated']}")
        logger.info(f"   - 总生成: {generation_stats['total_generated']}")
        logger.info(f"   - 总有效: {generation_stats['total_valid']}")  
        logger.info(f"   - 最终选择: {generation_stats['final_selected']}")
        logger.info(f"   - 耗时: {generation_stats['generation_time']:.2f}秒")
        
        return final_questions, generation_stats
    
    async def _generate_batch(
        self, 
        paper_content: str, 
        paper_name: str, 
        batch_size: int,
        batch_num: int,
        use_full_text: bool = True
    ) -> List[Dict[str, Any]]:
        """生成单个批次的问题"""
        
        # 构建批次prompt
        if use_full_text:
            prompt = self._build_full_text_prompt(paper_content, paper_name, batch_size, batch_num)
        else:
            # 原有的分块逻辑（保留兼容性）
            prompt = self._build_chunk_prompt(paper_content, paper_name, batch_size, batch_num)
        
        try:
            # 调用API生成问题
            response = await self.api_client.generate_questions(prompt)
            
            if response.success and response.questions:
                logger.debug(f"🔍 批次 {batch_num} API调用成功 - 返回 {len(response.questions)} 个问题")
                return response.questions
            else:
                logger.error(f"🔴 批次 {batch_num} 生成失败: {response.error_message}")
                return []
                
        except Exception as e:
            logger.error(f"🔴 批次 {batch_num} 生成异常: {type(e).__name__} - {str(e)}")
            return []
    
    def _build_full_text_prompt(self, paper_content: str, paper_name: str, batch_size: int, batch_num: int, lang: str = "zh") -> str:
        """构建全文输入的问题生成prompt - 支持语言控制"""
        
        if lang == "en":
            prompt = f"""You are a professional PBMC medical question generator. Based on the following complete medical literature content, you MUST generate EXACTLY {batch_size} high-quality training questions.

Paper Title: {paper_name}

Complete Literature Content:
{paper_content}

Generation Requirements:
1. Each question should be based on specific content from the literature
2. Questions should cover different knowledge points and perspectives
3. Ensure medical professionalism and accuracy of questions
4. Questions should be of moderate length, avoiding being too simple or complex
5. Batch {batch_num}, please focus on different aspects of the literature to ensure diversity
6. **CRITICAL: All questions must be in English regardless of the source paper language**
7. **MANDATORY: You MUST generate EXACTLY {batch_size} questions - no fewer, no more**

Please strictly output EXACTLY {batch_size} question objects in the following JSON format:
[
  {{
    "question": "Specific question text in English",
    "key_concepts": ["concept1", "concept2", "concept3"],
    "analysis_type": "mechanism analysis|experimental results|clinical application|theoretical discussion",
    "importance": "high|medium|low",
    "source_context": "Literature fragment related to the question (50-100 words)"
  }}
]

**CRITICAL INSTRUCTION: The JSON array MUST contain EXACTLY {batch_size} question objects. Count carefully and ensure you provide precisely {batch_size} questions.**

Important: Return only the JSON array, no other text or explanations."""
        else:  # Chinese
            prompt = f"""你是专业的PBMC医学问题生成器。基于以下完整的医学文献内容，你必须精确生成 {batch_size} 个高质量的训练问题。

论文标题: {paper_name}

完整文献内容:
{paper_content}

生成要求:
1. 每个问题都应该基于文献的具体内容
2. 问题应该涵盖不同的知识点和角度
3. 确保问题的医学专业性和准确性
4. 问题长度适中，避免过于简单或复杂
5. 第 {batch_num} 批次，请关注文献的不同方面以确保多样性
6. **重要：无论源论文语言如何，所有问题必须使用中文**
7. **强制要求：你必须精确生成 {batch_size} 个问题 - 不多不少**

请严格按照以下JSON格式输出精确的 {batch_size} 个问题对象:
[
  {{
    "question": "具体的问题文本（中文）",
    "key_concepts": ["概念1", "概念2", "概念3"],
    "analysis_type": "机制分析|实验结果|临床应用|理论探讨",
    "importance": "high|medium|low",
    "source_context": "问题相关的文献片段（50-100字）"
  }}
]

**关键指令：JSON数组必须包含精确的 {batch_size} 个问题对象。请仔细计数，确保提供准确的 {batch_size} 个问题。**

重要提示: 只返回JSON数组，不要包含任何其他文本或解释。"""

        return prompt
    
    def _build_chunk_prompt(self, paper_content: str, paper_name: str, batch_size: int, batch_num: int) -> str:
        """构建分块输入的问题生成prompt（保留原有逻辑）"""
        # 简化的分块逻辑
        chunk_size = 15000  # 简化配置
        start_pos = (batch_num - 1) * chunk_size
        chunk = paper_content[start_pos:start_pos + chunk_size]
        
        prompt = f"""你是专业的PBMC医学问题生成器。基于以下医学文献片段，生成 {batch_size} 个高质量的训练问题。

论文标题: {paper_name}
文献片段 (批次 {batch_num}):
{chunk}

生成要求:
1. 每个问题都应该基于文献的具体内容
2. 问题应该涵盖不同的知识点和角度
3. 确保问题的医学专业性和准确性
4. 问题长度适中，避免过于简单或复杂

请严格按照以下JSON格式输出 {batch_size} 个问题对象:
[
  {{
    "question": "具体的问题文本",
    "key_concepts": ["概念1", "概念2", "概念3"],
    "analysis_type": "机制分析|实验结果|临床应用|理论探讨",
    "importance": "high|medium|low",
    "source_context": "问题相关的文献片段（50-100字）"
  }}
]

重要提示: 只返回JSON数组，不要包含任何其他文本或解释。"""

        return prompt
    
    async def _quality_sort_and_select(self, questions: List[QuestionMeta], target_count: int, paper_content: str = "") -> List[QuestionMeta]:
        """使用LLM进行智能质量排序和选择（强制LLM排序，不基于数量判断跳过）"""
        
        if not questions:
            return []
        
        logger.info(f"🧠 强制LLM智能质量排序 - 候选问题: {len(questions)}, 目标数量: {target_count}")
        
        # 强制进行LLM排序，不再基于数量判断跳过
        # 即使问题数量小于目标数量，也要进行质量评估和排序
        
        try:
            # 使用LLM质量排序器
            from .llm_quality_sorter import LLMQualitySorter
            
            sorter = LLMQualitySorter()
            
            # 提供论文上下文用于更准确的排序
            # 强制调用LLM进行质量评估，无论数量多少
            logger.info(f"🚀 正在调用LLM进行质量评估，即使候选数量为 {len(questions)}")
            
            sorted_questions = await sorter.sort_questions_by_quality(
                questions=questions,
                target_count=target_count,  # 严格遵守目标数量
                paper_context=paper_content[:2000] if paper_content else "",
                sort_lang="zh"  # 使用中文进行评估
            )
            
            # 验证数量控制
            if len(sorted_questions) != target_count and len(sorted_questions) > 0:
                if len(sorted_questions) > target_count:
                    # 如果超过目标数量，截断到精确数量
                    sorted_questions = sorted_questions[:target_count]
                    logger.info(f"📏 LLM排序结果超过目标，截断至 {target_count} 个")
                elif len(sorted_questions) < target_count:
                    # 如果少于目标数量，从剩余问题中补充
                    remaining_needed = target_count - len(sorted_questions)
                    remaining_questions = [q for q in questions if q not in sorted_questions][:remaining_needed]
                    sorted_questions.extend(remaining_questions)
                    logger.info(f"📏 LLM排序结果不足，补充 {len(remaining_questions)} 个问题达到目标数量")
            
            logger.info(f"✅ LLM智能排序完成 - 最终选择: {len(sorted_questions)} 个问题")
            return sorted_questions
            
        except Exception as e:
            logger.error(f"❌ LLM智能排序失败: {type(e).__name__}: {e}")
            logger.info("🔄 回退到传统质量排序...")
            
            # 回退到简化的传统排序（仅作为备选方案）
            scored_questions = [
                (q, q.relevance_score * 0.5 + q.complexity_score * 0.3 + q.uniqueness_score * 0.2)
                for q in questions
            ]
            scored_questions.sort(key=lambda x: x[1], reverse=True)
            
            # 严格控制数量
            selected_questions = [q for q, _ in scored_questions[:target_count]]
            
            logger.info(f"⚠️ 使用传统排序完成 - 选择: {len(selected_questions)} 个问题")
            return selected_questions
    
    def _calculate_dynamic_target_count(self, questions: List[QuestionMeta], base_target: int) -> int:
        """根据问题质量分布动态调整目标数量"""
        if len(questions) <= base_target:
            return len(questions)
            
        # 计算质量分布
        scores = [self._calculate_enhanced_composite_score(q) for q in questions]
        high_quality_count = sum(1 for score in scores if score >= 0.8)
        medium_quality_count = sum(1 for score in scores if 0.6 <= score < 0.8)
        
        # 动态调整策略
        if high_quality_count >= base_target:
            # 高质量问题充足，优先选择高质量
            adjusted_target = min(high_quality_count, int(base_target * 1.1))
        elif high_quality_count + medium_quality_count >= base_target:
            # 中高质量问题充足
            adjusted_target = base_target
        else:
            # 质量问题不足，适当放宽
            adjusted_target = min(len(questions), int(base_target * 1.2))
        
        logger.info(f"🎯 动态目标调整: {base_target} → {adjusted_target} (高质量: {high_quality_count}, 中质量: {medium_quality_count})")
        return adjusted_target
    
    def _calculate_enhanced_composite_score(self, question: QuestionMeta) -> float:
        """增强的综合质量评分计算"""
        if not question.scores:
            return 0.0
        
        # 增强权重配置
        weights = {
            'relevance_score': 0.30,     # 相关性权重(降低)
            'complexity_score': 0.25,    # 复杂度权重(提高)
            'format_score': 0.15,        # 格式完整性
            'medical_score': 0.25,       # 医学专业性权重(提高)
            'diversity_score': 0.05      # 多样性权重(降低)
        }
        
        # 基础评分
        base_score = 0.0
        for score_type, weight in weights.items():
            score_value = question.scores.get(score_type, 0.0)
            base_score += score_value * weight
        
        # 增强因子
        enhancement_factors = self._calculate_enhancement_factors(question)
        
        # 最终评分 = 基础评分 × 增强因子
        final_score = base_score * enhancement_factors
        
        # 确保评分在合理范围内
        return max(0.0, min(1.0, final_score))
    
    def _calculate_enhancement_factors(self, question: QuestionMeta) -> float:
        """计算增强因子"""
        factor = 1.0
        
        # 长度因子 (适中长度的问题得到奖励)
        text_len = len(question.text)
        if 50 <= text_len <= 200:
            factor *= 1.1
        elif text_len < 20:
            factor *= 0.8
        elif text_len > 300:
            factor *= 0.9
        
        # 关键词密度因子
        if hasattr(question, 'structured_data') and question.structured_data:
            key_concepts = question.structured_data.get('key_concepts', [])
            if len(key_concepts) >= 3:
                factor *= 1.05
            
            importance = question.structured_data.get('importance', '')
            if importance == 'high':
                factor *= 1.1
            elif importance == 'medium':
                factor *= 1.05
        
        return factor
    
    def _calculate_adaptive_quality_threshold(self, scored_questions: List[tuple]) -> float:
        """计算自适应质量阈值"""
        if not scored_questions:
            return 0.5
        
        scores = [score for _, score in scored_questions]
        mean_score = sum(scores) / len(scores)
        
        # 基于分数分布计算阈值
        sorted_scores = sorted(scores, reverse=True)
        
        # 使用75分位数作为基础阈值
        percentile_75_idx = int(len(sorted_scores) * 0.25)
        base_threshold = sorted_scores[percentile_75_idx] if percentile_75_idx < len(sorted_scores) else mean_score
        
        # 确保阈值不低于平均分的80%
        adaptive_threshold = max(base_threshold, mean_score * 0.8)
        
        # 阈值范围限制
        return max(0.4, min(0.9, adaptive_threshold))
    
    def _multi_tier_selection(
        self, 
        scored_questions: List[tuple], 
        target_count: int, 
        quality_threshold: float
    ) -> List[QuestionMeta]:
        """多层选择策略"""
        
        # 第一层: 选择超过质量阈值的问题
        tier1_questions = [(q, score) for q, score in scored_questions if score >= quality_threshold]
        
        # 第二层: 如果第一层不足，从剩余中选择最佳
        if len(tier1_questions) >= target_count:
            selected = tier1_questions[:target_count]
            logger.info(f"✅ 第一层选择完成: {len(selected)}/{target_count} (阈值: {quality_threshold:.3f})")
        else:
            # 需要从第二层补充
            tier2_questions = [(q, score) for q, score in scored_questions if score < quality_threshold]
            needed_from_tier2 = target_count - len(tier1_questions)
            
            selected = tier1_questions + tier2_questions[:needed_from_tier2]
            logger.info(f"🔄 多层选择: 第一层 {len(tier1_questions)}, 第二层 {needed_from_tier2}, 共 {len(selected)}")
        
        return [q for q, _ in selected]
    
    def _log_quality_selection_stats(
        self, 
        scored_questions: List[tuple], 
        final_questions: List[QuestionMeta], 
        original_target: int
    ):
        """记录质量选择统计信息"""
        if not scored_questions or not final_questions:
            return
        
        all_scores = [score for _, score in scored_questions]
        final_scores = [self._calculate_enhanced_composite_score(q) for q in final_questions]
        
        logger.info(f"📈 质量选择统计:")
        logger.info(f"   - 候选问题评分范围: {min(all_scores):.3f} - {max(all_scores):.3f}")
        logger.info(f"   - 候选问题平均分: {sum(all_scores)/len(all_scores):.3f}")
        logger.info(f"   - 最终选择评分范围: {min(final_scores):.3f} - {max(final_scores):.3f}")
        logger.info(f"   - 最终选择平均分: {sum(final_scores)/len(final_scores):.3f}")
        logger.info(f"   - 选择率: {len(final_questions)}/{len(scored_questions)} ({len(final_questions)/len(scored_questions)*100:.1f}%)")
        logger.info(f"   - 目标达成率: {len(final_questions)}/{original_target} ({len(final_questions)/original_target*100:.1f}%)")
    
    def _calculate_composite_score(self, question: QuestionMeta) -> float:
        """计算综合质量评分"""
        if not question.scores:
            return 0.0
        
        # 权重配置
        weights = {
            'relevance_score': 0.35,    # 相关性权重
            'complexity_score': 0.20,   # 复杂度
            'format_score': 0.15,       # 格式完整性
            'medical_score': 0.20,      # 医学专业性
            'diversity_score': 0.10     # 多样性
        }
        
        total_score = 0.0
        total_weight = 0.0
        
        for score_name, weight in weights.items():
            if hasattr(question.scores, score_name):
                score = getattr(question.scores, score_name)
                if score is not None and score > 0:
                    total_score += score * weight
                    total_weight += weight
        
        # 长度惩罚（过短或过长的问题）
        length_penalty = self._calculate_length_penalty(question.text)
        
        # 多样性奖励（包含关键概念的问题）
        diversity_bonus = self._calculate_diversity_bonus(question)
        
        # 医学专业性奖励
        medical_bonus = self._calculate_medical_bonus(question.text)
        
        base_score = (total_score / total_weight if total_weight > 0 else 0.0)
        final_score = base_score * length_penalty + diversity_bonus + medical_bonus
        
        return min(1.0, max(0.0, final_score))  # 确保分数在0-1范围内
    
    def _calculate_length_penalty(self, text: str) -> float:
        """计算长度惩罚系数"""
        length = len(text)
        if length < 15:
            return 0.3  # 过短问题重度惩罚
        elif length < 30:
            return 0.7  # 较短问题轻度惩罚
        elif length > 400:
            return 0.6  # 过长问题轻度惩罚
        elif length > 500:
            return 0.4  # 极长问题重度惩罚
        else:
            return 1.0  # 合适长度无惩罚
    
    def _calculate_diversity_bonus(self, question: QuestionMeta) -> float:
        """计算多样性奖励分数"""
        bonus = 0.0
        
        if hasattr(question, 'structured_data') and question.structured_data:
            data = question.structured_data
            
            # 关键概念奖励
            key_concepts = data.get('key_concepts', [])
            if isinstance(key_concepts, list) and len(key_concepts) >= 2:
                bonus += 0.05 * min(len(key_concepts), 5)  # 最多奖励0.25
            
            # 分析类型多样性奖励
            analysis_type = data.get('analysis_type', '')
            rare_types = ['临床应用', '机制分析', '实验设计']
            if any(t in analysis_type for t in rare_types):
                bonus += 0.03
            
            # 重要性奖励
            importance = data.get('importance', 'medium')
            if importance == 'high':
                bonus += 0.02
        
        return bonus
    
    def _calculate_medical_bonus(self, text: str) -> float:
        """计算医学专业性奖励分数"""
        bonus = 0.0
        text_lower = text.lower()
        
        # 高价值医学术语
        high_value_terms = [
            'pbmc', 'peripheral blood mononuclear cell', 'cytokine', 'inflammation',
            'immune response', 'activation', 'differentiation', 'proliferation',
            'signaling pathway', 'gene expression', 'protein', 'receptor',
            'metabolism', 'apoptosis', 'cell cycle', 'transcription factor'
        ]
        
        # 计算医学术语密度
        term_count = sum(1 for term in high_value_terms if term in text_lower)
        if term_count >= 3:
            bonus += 0.08
        elif term_count >= 2:
            bonus += 0.05
        elif term_count >= 1:
            bonus += 0.02
        
        # 问题结构奖励
        if '如何' in text or 'why' in text_lower or 'how' in text_lower:
            bonus += 0.02  # 机制性问题
        if '影响' in text or 'effect' in text_lower or 'impact' in text_lower:
            bonus += 0.02  # 影响分析问题
        
        return bonus
    
    def _analyze_quality_distribution(self, questions: List[QuestionMeta]) -> Dict[str, Any]:
        """分析问题质量分布"""
        if not questions:
            return {}
        
        scores = [self._calculate_composite_score(q) for q in questions]
        
        # 按质量分级统计
        excellent = len([s for s in scores if s > 0.8])  # 优秀
        good = len([s for s in scores if 0.6 < s <= 0.8])  # 良好
        fair = len([s for s in scores if 0.4 < s <= 0.6])  # 一般
        poor = len([s for s in scores if s <= 0.4])  # 较差
        
        # 分析主题分布
        analysis_types = {}
        importance_levels = {'high': 0, 'medium': 0, 'low': 0}
        
        for q in questions:
            if hasattr(q, 'structured_data') and q.structured_data:
                data = q.structured_data
                
                # 分析类型统计
                analysis_type = data.get('analysis_type', 'unknown')
                analysis_types[analysis_type] = analysis_types.get(analysis_type, 0) + 1
                
                # 重要性统计
                importance = data.get('importance', 'medium')
                if importance in importance_levels:
                    importance_levels[importance] += 1
        
        return {
            'count': len(questions),
            'avg_score': sum(scores) / len(scores),
            'max_score': max(scores),
            'min_score': min(scores),
            'median_score': sorted(scores)[len(scores)//2],
            'quality_distribution': {
                'excellent': excellent,
                'good': good, 
                'fair': fair,
                'poor': poor
            },
            'quality_percentages': {
                'excellent': excellent / len(questions) * 100,
                'good': good / len(questions) * 100,
                'fair': fair / len(questions) * 100,
                'poor': poor / len(questions) * 100
            },
            'analysis_types': analysis_types,
            'importance_levels': importance_levels,
            'avg_length': sum(len(q.text) for q in questions) / len(questions)
        }