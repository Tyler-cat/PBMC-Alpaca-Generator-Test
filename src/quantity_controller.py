"""
严格数量控制模块
确保整个生成管道中的问题数量严格符合配置要求
"""

import asyncio
from typing import List, Dict, Any, Optional, Tuple
from loguru import logger
from dataclasses import dataclass
import time

from .config import AppConfig
from .question_validator import QuestionMeta


@dataclass
class QuantityControlResult:
    """数量控制结果"""
    final_questions: List[QuestionMeta]
    target_count: int
    actual_count: int
    success: bool
    tolerance_met: bool
    retry_count: int
    control_method: str
    execution_time: float
    warnings: List[str]
    
    @property
    def achievement_ratio(self) -> float:
        """达成率"""
        return self.actual_count / self.target_count if self.target_count > 0 else 0.0
    
    @property
    def deviation_ratio(self) -> float:
        """偏差率"""
        return abs(self.actual_count - self.target_count) / self.target_count if self.target_count > 0 else 0.0


class StrictQuantityController:
    """严格数量控制器"""
    
    def __init__(self, config: AppConfig):
        self.config = config
        self._validate_config()
    
    def _validate_config(self):
        """验证配置参数"""
        if not self.config.strict_quantity_control:
            logger.warning("[QUANTITY_CONTROLLER] 严格数量控制未启用")
            return
        
        if self.config.questions_per_paper <= 0:
            raise ValueError("questions_per_paper 必须大于 0")
        
        if self.config.overgeneration_ratio < 1.0:
            raise ValueError("overgeneration_ratio 不能小于 1.0")
        
        logger.info(f"[QUANTITY_CONTROLLER] 严格数量控制器初始化完成")
        logger.info(f"   - 目标问题数: {self.config.questions_per_paper}")
        logger.info(f"   - 超量生成比例: {self.config.overgeneration_ratio}")
        logger.info(f"   - 数量容忍度: {self.config.quantity_tolerance * 100:.1f}%")
        logger.info(f"   - 精确匹配: {'启用' if self.config.enforce_exact_count else '禁用'}")
    
    def calculate_generation_target(self, base_target: int) -> Tuple[int, int, int]:
        """
        计算生成目标数量
        
        Returns:
            (超量生成目标, 最小可接受数量, 最大可接受数量)
        """
        if not self.config.strict_quantity_control:
            return base_target, base_target, base_target
        
        # 超量生成目标
        overgen_target = int(base_target * self.config.overgeneration_ratio)
        
        # 最小可接受数量
        min_acceptable = int(base_target * self.config.min_acceptable_ratio)
        
        # 最大可接受数量（考虑容忍度）
        if self.config.enforce_exact_count:
            max_acceptable = base_target + int(base_target * self.config.quantity_tolerance)
        else:
            max_acceptable = base_target + int(base_target * 0.2)  # 默认20%容忍度
        
        logger.debug(f"[QUANTITY_CONTROLLER] 数量目标计算:")
        logger.debug(f"   - 基础目标: {base_target}")
        logger.debug(f"   - 超量生成: {overgen_target}")
        logger.debug(f"   - 最小可接受: {min_acceptable}")
        logger.debug(f"   - 最大可接受: {max_acceptable}")
        
        return overgen_target, min_acceptable, max_acceptable
    
    def validate_quantity_result(self, questions: List[QuestionMeta], target_count: int) -> QuantityControlResult:
        """
        验证问题数量是否符合要求
        
        Args:
            questions: 生成的问题列表
            target_count: 目标数量
        
        Returns:
            数量控制结果
        """
        start_time = time.time()
        actual_count = len(questions)
        warnings = []
        
        # 基础验证
        if actual_count == target_count:
            success = True
            tolerance_met = True
            control_method = "精确匹配"
        else:
            # 计算偏差
            deviation = abs(actual_count - target_count)
            max_deviation = int(target_count * self.config.quantity_tolerance)
            
            tolerance_met = deviation <= max_deviation
            
            if self.config.enforce_exact_count:
                success = actual_count == target_count
                control_method = "强制精确匹配"
                if not success:
                    warnings.append(f"强制精确匹配失败: 目标{target_count}, 实际{actual_count}")
            else:
                success = tolerance_met
                control_method = "容忍度匹配"
                if not success:
                    warnings.append(f"超出容忍度: 偏差{deviation}, 最大允许{max_deviation}")
        
        # 检查最小可接受比例
        min_acceptable = int(target_count * self.config.min_acceptable_ratio)
        if actual_count < min_acceptable:
            success = False
            warnings.append(f"低于最小可接受数量: {actual_count} < {min_acceptable}")
        
        execution_time = time.time() - start_time
        
        result = QuantityControlResult(
            final_questions=questions,
            target_count=target_count,
            actual_count=actual_count,
            success=success,
            tolerance_met=tolerance_met,
            retry_count=0,
            control_method=control_method,
            execution_time=execution_time,
            warnings=warnings
        )
        
        # 记录结果
        status = "✅ 通过" if success else "❌ 失败"
        logger.info(f"[QUANTITY_CONTROLLER] 数量验证结果: {status}")
        logger.info(f"   - 目标数量: {target_count}")
        logger.info(f"   - 实际数量: {actual_count}")
        logger.info(f"   - 达成率: {result.achievement_ratio * 100:.1f}%")
        logger.info(f"   - 偏差率: {result.deviation_ratio * 100:.1f}%")
        logger.info(f"   - 控制方法: {control_method}")
        
        if warnings:
            for warning in warnings:
                logger.warning(f"[QUANTITY_CONTROLLER] {warning}")
        
        return result
    
    def apply_quantity_control(self, questions: List[QuestionMeta], target_count: int) -> QuantityControlResult:
        """
        应用数量控制，确保输出符合要求
        
        Args:
            questions: 输入问题列表
            target_count: 目标数量
        
        Returns:
            数量控制结果
        """
        start_time = time.time()
        actual_count = len(questions)
        warnings = []
        final_questions = questions.copy()
        
        logger.info(f"[QUANTITY_CONTROLLER] 开始数量控制 - 目标: {target_count}, 当前: {actual_count}")
        
        # 如果严格数量控制未启用，直接返回
        if not self.config.strict_quantity_control:
            return QuantityControlResult(
                final_questions=final_questions,
                target_count=target_count,
                actual_count=actual_count,
                success=True,
                tolerance_met=True,
                retry_count=0,
                control_method="未启用控制",
                execution_time=time.time() - start_time,
                warnings=["严格数量控制未启用"]
            )
        
        # 情况1: 数量刚好匹配
        if actual_count == target_count:
            logger.info(f"[QUANTITY_CONTROLLER] ✅ 数量精确匹配: {actual_count}")
            return QuantityControlResult(
                final_questions=final_questions,
                target_count=target_count,
                actual_count=actual_count,
                success=True,
                tolerance_met=True,
                retry_count=0,
                control_method="精确匹配",
                execution_time=time.time() - start_time,
                warnings=warnings
            )
        
        # 情况2: 数量过多，需要截断
        elif actual_count > target_count:
            if self.config.enforce_exact_count or actual_count > target_count + int(target_count * self.config.quantity_tolerance):
                logger.info(f"[QUANTITY_CONTROLLER] 📏 数量过多，执行截断: {actual_count} → {target_count}")
                
                # 按照质量评分排序后截断
                try:
                    # 尝试按质量评分排序
                    sorted_questions = sorted(
                        final_questions,
                        key=lambda q: self._calculate_quality_score(q),
                        reverse=True
                    )
                    final_questions = sorted_questions[:target_count]
                    warnings.append(f"截断了 {actual_count - target_count} 个低质量问题")
                except Exception as e:
                    # 如果排序失败，简单截断前N个
                    logger.warning(f"[QUANTITY_CONTROLLER] 质量排序失败，使用简单截断: {e}")
                    final_questions = final_questions[:target_count]
                    warnings.append(f"使用简单截断方式移除了 {actual_count - target_count} 个问题")
                
                return QuantityControlResult(
                    final_questions=final_questions,
                    target_count=target_count,
                    actual_count=len(final_questions),
                    success=True,
                    tolerance_met=True,
                    retry_count=0,
                    control_method="质量截断",
                    execution_time=time.time() - start_time,
                    warnings=warnings
                )
            else:
                logger.info(f"[QUANTITY_CONTROLLER] ✅ 数量在容忍范围内: {actual_count}")
                warnings.append(f"数量稍多但在容忍范围内: {actual_count} vs {target_count}")
        
        # 情况3: 数量不足
        elif actual_count < target_count:
            min_acceptable = int(target_count * self.config.min_acceptable_ratio)
            
            if actual_count >= min_acceptable:
                if self.config.fallback_on_insufficient:
                    logger.info(f"[QUANTITY_CONTROLLER] ⚠️ 数量不足但可接受: {actual_count} >= {min_acceptable}")
                    warnings.append(f"数量不足但超过最小可接受阈值: {actual_count} >= {min_acceptable}")
                else:
                    logger.error(f"[QUANTITY_CONTROLLER] ❌ 数量不足且回退被禁用: {actual_count} < {target_count}")
                    return QuantityControlResult(
                        final_questions=final_questions,
                        target_count=target_count,
                        actual_count=actual_count,
                        success=False,
                        tolerance_met=False,
                        retry_count=0,
                        control_method="不足且无回退",
                        execution_time=time.time() - start_time,
                        warnings=[f"数量严重不足且回退被禁用: {actual_count} < {target_count}"]
                    )
            else:
                logger.error(f"[QUANTITY_CONTROLLER] ❌ 数量严重不足: {actual_count} < {min_acceptable}")
                return QuantityControlResult(
                    final_questions=final_questions,
                    target_count=target_count,
                    actual_count=actual_count,
                    success=False,
                    tolerance_met=False,
                    retry_count=0,
                    control_method="严重不足",
                    execution_time=time.time() - start_time,
                    warnings=[f"数量严重不足: {actual_count} < {min_acceptable}"]
                )
        
        # 返回最终结果
        final_count = len(final_questions)
        success = self._is_count_acceptable(final_count, target_count)
        tolerance_met = self._is_within_tolerance(final_count, target_count)
        
        return QuantityControlResult(
            final_questions=final_questions,
            target_count=target_count,
            actual_count=final_count,
            success=success,
            tolerance_met=tolerance_met,
            retry_count=0,
            control_method="数量调整",
            execution_time=time.time() - start_time,
            warnings=warnings
        )
    
    def _calculate_quality_score(self, question: QuestionMeta) -> float:
        """计算问题的综合质量分数"""
        if not question.scores:
            return 0.0
        
        # 使用现有的评分系统
        try:
            return (
                getattr(question.scores, 'relevance_score', 0.0) * 0.4 +
                getattr(question.scores, 'complexity_score', 0.0) * 0.3 +
                getattr(question.scores, 'format_score', 0.0) * 0.2 +
                getattr(question.scores, 'medical_score', 0.0) * 0.1
            )
        except:
            return 0.0
    
    def _is_count_acceptable(self, actual: int, target: int) -> bool:
        """判断数量是否可接受"""
        if self.config.enforce_exact_count:
            max_deviation = int(target * self.config.quantity_tolerance)
            return abs(actual - target) <= max_deviation
        else:
            min_acceptable = int(target * self.config.min_acceptable_ratio)
            return actual >= min_acceptable
    
    def _is_within_tolerance(self, actual: int, target: int) -> bool:
        """判断是否在容忍度范围内"""
        max_deviation = int(target * self.config.quantity_tolerance)
        return abs(actual - target) <= max_deviation
    
    def get_control_statistics(self) -> Dict[str, Any]:
        """获取控制统计信息"""
        return {
            "strict_control_enabled": self.config.strict_quantity_control,
            "target_questions_per_paper": self.config.questions_per_paper,
            "overgeneration_ratio": self.config.overgeneration_ratio,
            "quantity_tolerance": self.config.quantity_tolerance,
            "enforce_exact_count": self.config.enforce_exact_count,
            "fallback_on_insufficient": self.config.fallback_on_insufficient,
            "min_acceptable_ratio": self.config.min_acceptable_ratio,
            "max_retry_attempts": self.config.max_retry_for_quantity
        }