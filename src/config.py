"""
配置管理模块
支持多API provider的动态配置
"""
import os
import json
from dataclasses import dataclass
from typing import Optional, Dict, Any
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()

@dataclass
class APIProviderConfig:
    """API提供商配置"""
    provider_type: str  # 提供商类型：openrouter, siliconflow, gemini, custom
    api_key: str
    # 兼容旧测试字段名 model_name，同时提供标准字段 model
    model: str
    endpoint: str = ""  # 对于测试用例，endpoint 可选
    max_tokens: int = 4000
    temperature: float = 0.7
    request_timeout: int = 1800  # HTTP请求超时时间（秒）- 增加到30分钟以处理大文档
    request_interval: float = 10.0  # 请求间隔时间（秒）- 用于控制API频率限制
    
    # 自定义提供商扩展字段
    custom_headers: Optional[Dict[str, str]] = None  # 自定义请求头
    auth_type: str = "bearer"  # 认证类型：bearer, api_key, basic, custom
    request_format: str = "openai"  # 请求格式：openai, claude, custom
    response_format: str = "openai"  # 响应格式：openai, claude, custom
    custom_params: Optional[Dict[str, Any]] = None  # 自定义请求参数

    # 旧字段别名，供外部读取使用（tests 里使用了 config.model_name）
    @property
    def model_name(self) -> str:
        return self.model

    # 兼容 tests 传入 model_name=... 的构造签名
    def __init__(self, provider_type: str, api_key: str, model: Optional[str] = None, endpoint: str = "",
                 max_tokens: int = 4000, temperature: float = 0.7, request_timeout: int = 1800,
                 request_interval: float = 10.0, custom_headers: Optional[Dict[str, str]] = None,
                 auth_type: str = "bearer", request_format: str = "openai", response_format: str = "openai",
                 custom_params: Optional[Dict[str, Any]] = None, model_name: Optional[str] = None):
        # 处理向后兼容：优先使用 model，其次使用 model_name
        object.__setattr__(self, "provider_type", provider_type)
        object.__setattr__(self, "api_key", api_key)
        object.__setattr__(self, "model", model if model is not None else (model_name or ""))
        object.__setattr__(self, "endpoint", endpoint)
        object.__setattr__(self, "max_tokens", max_tokens)
        object.__setattr__(self, "temperature", temperature)
        object.__setattr__(self, "request_timeout", request_timeout)
        object.__setattr__(self, "request_interval", request_interval)
        object.__setattr__(self, "custom_headers", custom_headers)
        object.__setattr__(self, "auth_type", auth_type)
        object.__setattr__(self, "request_format", request_format)
        object.__setattr__(self, "response_format", response_format)
        object.__setattr__(self, "custom_params", custom_params)

@dataclass
class AppConfig:
    """应用配置"""
    # 输入输出路径
    input_folder: str = "./papers"
    output_folder: str = "./generated_questions"
    
    # 并发设置
    max_concurrent_requests: int = 1  # 降低并发数以避免频率限制
    api_retry_attempts: int = 3
    request_timeout: int = 1800  # API请求超时时间（秒）- 30分钟用于大文档处理
    request_interval: float = 10.0  # API请求间隔时间（秒）- 用于控制频率限制
    
    # 任务管理设置
    max_retries: int = 3
    retry_delay: float = 1.0
    
    # 问题验证设置
    min_question_length: int = 10
    enable_ai_quality_validation: bool = False
    
    # 日志和输出设置
    log_level: str = "INFO"
    output_directory: str = "./questions"
    
    # 文件处理
    max_filename_length: int = 100
    max_file_size_mb: int = 100
    
    # 文本处理设置
    chunk_size: int = 15000  # 文本分块大小
    enable_chunking: bool = True  # 是否启用文本分块
    questions_per_paper: int = 35  # 每篇论文生成的问题数量
    max_questions_per_request: int = 35  # 每次请求最大问题数
    
    # 增强问题生成配置（多批次超量生成策略）
    overgeneration_ratio: float = 2.0  # 超量生成比例
    max_generation_batches: int = 5  # 最大批次数
    batch_size: int = 20  # 每批次问题数
    quality_threshold: float = 0.6  # 质量阈值
    use_full_text_input: bool = True  # 启用全文输入模式
    enable_dynamic_batch_size: bool = True  # 动态批次大小调整
    min_batch_size: int = 10  # 最小批次大小
    max_batch_size: int = 50  # 最大批次大小
    
    # 质量排序增强配置
    enable_adaptive_threshold: bool = True  # 启用自适应质量阈值
    enable_multi_tier_selection: bool = True  # 启用多层选择策略
    quality_enhancement_factor: float = 1.1  # 质量增强因子
    dynamic_target_adjustment: bool = True  # 动态目标数量调整
    
    # 严格数量控制配置
    strict_quantity_control: bool = True  # 启用严格数量控制
    quantity_tolerance: float = 0.0  # 数量偏差容忍度 (0.0 = 严格匹配, 0.1 = 10%偏差)
    enforce_exact_count: bool = True  # 强制精确数量匹配
    fallback_on_insufficient: bool = True  # 数量不足时启用回退策略
    min_acceptable_ratio: float = 0.8  # 最小可接受数量比例
    max_retry_for_quantity: int = 3  # 为达到数量目标的最大重试次数
    
    # API配置
    openrouter: Optional[APIProviderConfig] = None
    siliconflow: Optional[APIProviderConfig] = None
    gemini: Optional[APIProviderConfig] = None
    custom: Optional[APIProviderConfig] = None
    
    # 默认使用的API提供商
    default_provider: str = "openrouter"
    
    def get_timestamp(self) -> str:
        """获取当前时间戳"""
        return datetime.now().strftime("%Y%m%d_%H%M%S")

def load_config(config_file: Optional[str] = None) -> AppConfig:
    """从环境变量加载配置"""
    # 如果指定了配置文件，则加载该文件
    if config_file and os.path.exists(config_file):
        load_dotenv(config_file)
    
    config = AppConfig()
    
    # 基础配置
    config.input_folder = os.getenv("INPUT_FOLDER", "./papers")
    config.output_folder = os.getenv("OUTPUT_FOLDER", "./generated_questions")
    config.max_concurrent_requests = int(os.getenv("MAX_CONCURRENT_REQUESTS", "10"))
    config.api_retry_attempts = int(os.getenv("MAX_RETRIES", os.getenv("API_RETRY_ATTEMPTS", "3")))
    config.request_timeout = int(os.getenv("API_TIMEOUT", os.getenv("REQUEST_TIMEOUT", "1800")))
    config.request_interval = float(os.getenv("REQUEST_INTERVAL", "10.0"))
    config.max_filename_length = int(os.getenv("MAX_FILENAME_LENGTH", "100"))
    config.retry_delay = float(os.getenv("RETRY_DELAY", os.getenv("TASK_RETRY_DELAY", "2.0")))
    config.max_retries = int(os.getenv("TASK_MAX_RETRIES", str(config.api_retry_attempts)))  # 支持独立的任务重试配置
    config.max_file_size_mb = int(os.getenv("MAX_FILE_SIZE_MB", "50"))
    config.output_directory = os.getenv("OUTPUT_DIRECTORY", "./questions")
    config.log_level = os.getenv("LOG_LEVEL", "INFO")
    
    # 文本处理配置
    config.chunk_size = int(os.getenv("CHUNK_SIZE", "15000"))
    config.enable_chunking = os.getenv("ENABLE_CHUNKING", "true").lower() == "true"
    config.questions_per_paper = min(max(int(os.getenv("QUESTIONS_PER_PAPER", os.getenv("MAX_QUESTIONS_PER_REQUEST", "35"))), 1), 500)  # 限制 1-500
    config.max_questions_per_request = min(max(int(os.getenv("MAX_QUESTIONS_PER_REQUEST", "100")), 1), 500)  # 限制 1-500
    
    # 质量控制配置
    config.min_question_length = int(os.getenv("MIN_QUESTION_LENGTH", "10"))
    config.enable_ai_quality_validation = os.getenv("ENABLE_AI_QUALITY_VALIDATION", "false").lower() == "true"
    
    # 增强问题生成配置（多批次超量生成策略）
    config.overgeneration_ratio = float(os.getenv("OVERGENERATION_RATIO", "2.0"))
    config.max_generation_batches = int(os.getenv("MAX_GENERATION_BATCHES", "5"))
    config.batch_size = int(os.getenv("BATCH_SIZE", "20"))
    config.quality_threshold = float(os.getenv("QUALITY_THRESHOLD", "0.6"))
    config.use_full_text_input = os.getenv("USE_FULL_TEXT_INPUT", "true").lower() == "true"
    config.enable_dynamic_batch_size = os.getenv("ENABLE_DYNAMIC_BATCH_SIZE", "true").lower() == "true"
    config.min_batch_size = int(os.getenv("MIN_BATCH_SIZE", "10"))
    config.max_batch_size = int(os.getenv("MAX_BATCH_SIZE", "50"))
    
    # 验证参数范围
    config.overgeneration_ratio = max(1.0, min(config.overgeneration_ratio, 5.0))  # 限制1.0-5.0
    config.max_generation_batches = max(1, min(config.max_generation_batches, 20))  # 限制1-20
    config.batch_size = max(5, min(config.batch_size, 100))  # 限制5-100
    config.quality_threshold = max(0.0, min(config.quality_threshold, 1.0))  # 限制0.0-1.0
    config.min_batch_size = max(1, min(config.min_batch_size, config.batch_size))  # 限制1-batch_size
    config.max_batch_size = max(config.batch_size, min(config.max_batch_size, 200))  # 限制batch_size-200
    
    # 严格数量控制配置验证和加载
    config.strict_quantity_control = os.getenv("STRICT_QUANTITY_CONTROL", "true").lower() == "true"
    config.quantity_tolerance = max(0.0, min(float(os.getenv("QUANTITY_TOLERANCE", "0.0")), 0.5))  # 限制0.0-0.5
    config.enforce_exact_count = os.getenv("ENFORCE_EXACT_COUNT", "true").lower() == "true"
    config.fallback_on_insufficient = os.getenv("FALLBACK_ON_INSUFFICIENT", "true").lower() == "true"
    config.min_acceptable_ratio = max(0.3, min(float(os.getenv("MIN_ACCEPTABLE_RATIO", "0.8")), 1.0))  # 限制0.3-1.0
    config.max_retry_for_quantity = max(0, min(int(os.getenv("MAX_RETRY_FOR_QUANTITY", "3")), 10))  # 限制0-10
    
    # 优先使用API_PROVIDER，兼容DEFAULT_PROVIDER
    config.default_provider = os.getenv("API_PROVIDER", os.getenv("DEFAULT_PROVIDER", "openrouter"))
    
    # OpenRouter配置
    if os.getenv("OPENROUTER_API_KEY"):
        config.openrouter = APIProviderConfig(
            provider_type="openrouter",
            api_key=os.getenv("OPENROUTER_API_KEY"),
            model=os.getenv("OPENROUTER_MODEL", "anthropic/claude-3.5-sonnet"),
            endpoint=os.getenv("OPENROUTER_BASE_URL", "https://openrouter.ai/api/v1"),  # 使用基础URL
            max_tokens=int(os.getenv("OPENROUTER_MAX_TOKENS", "4000")),
            temperature=float(os.getenv("OPENROUTER_TEMPERATURE", "0.7")),
            request_timeout=int(os.getenv("OPENROUTER_REQUEST_TIMEOUT", str(config.request_timeout))),
            request_interval=float(os.getenv("OPENROUTER_REQUEST_INTERVAL", str(config.request_interval)))
        )
    
    # SiliconFlow配置
    if os.getenv("SILICONFLOW_API_KEY"):
        # 从环境变量读取基础URL，并确保包含完整的endpoint路径
        base_url = os.getenv("SILICONFLOW_BASE_URL", "https://api.siliconflow.cn/v1")
        # 如果base_url不包含chat/completions路径，则添加
        if not base_url.endswith("/chat/completions"):
            endpoint = f"{base_url.rstrip('/')}/chat/completions"
        else:
            endpoint = base_url
            
        config.siliconflow = APIProviderConfig(
            provider_type="siliconflow",
            api_key=os.getenv("SILICONFLOW_API_KEY"),
            model=os.getenv("SILICONFLOW_MODEL", "deepseek-ai/deepseek-v2.5"),
            endpoint=endpoint,
            max_tokens=int(os.getenv("SILICONFLOW_MAX_TOKENS", "4000")),
            temperature=float(os.getenv("SILICONFLOW_TEMPERATURE", "0.7")),
            request_timeout=int(os.getenv("SILICONFLOW_REQUEST_TIMEOUT", str(config.request_timeout))),
            request_interval=float(os.getenv("SILICONFLOW_REQUEST_INTERVAL", str(config.request_interval)))
        )
    
    # Gemini配置
    if os.getenv("GEMINI_API_KEY"):
        config.gemini = APIProviderConfig(
            provider_type="gemini",
            api_key=os.getenv("GEMINI_API_KEY"),
            model=os.getenv("GEMINI_MODEL", "gemini-1.5-pro"),
            endpoint="https://generativelanguage.googleapis.com/v1beta",
            max_tokens=int(os.getenv("GEMINI_MAX_TOKENS", "4000")),
            temperature=float(os.getenv("GEMINI_TEMPERATURE", "0.7")),
            request_timeout=int(os.getenv("GEMINI_REQUEST_TIMEOUT", str(config.request_timeout))),
            request_interval=float(os.getenv("GEMINI_REQUEST_INTERVAL", str(config.request_interval)))
        )
    
    # Custom提供商配置
    if os.getenv("CUSTOM_API_KEY"):
        # 支持自定义参数合并配置
        custom_params = {}
        
        # 解析自定义参数（支持JSON格式）
        custom_params_str = os.getenv("CUSTOM_PARAMS")
        if custom_params_str:
            try:
                custom_params = json.loads(custom_params_str)
            except json.JSONDecodeError:
                print(f"⚠️ 自定义参数JSON格式错误，使用默认值")
        
        # 解析自定义请求头
        custom_headers = {}
        custom_headers_str = os.getenv("CUSTOM_HEADERS")
        if custom_headers_str:
            try:
                custom_headers = json.loads(custom_headers_str)
            except json.JSONDecodeError:
                print(f"⚠️ 自定义请求头JSON格式错误，使用默认值")
        
        config.custom = APIProviderConfig(
            provider_type="custom",
            api_key=os.getenv("CUSTOM_API_KEY"),
            model=os.getenv("CUSTOM_MODEL", "custom-model"),
            endpoint=os.getenv("CUSTOM_ENDPOINT", "http://localhost:8000/v1/chat/completions"),
            max_tokens=int(os.getenv("CUSTOM_MAX_TOKENS", "4000")),
            temperature=float(os.getenv("CUSTOM_TEMPERATURE", "0.7")),
            request_timeout=int(os.getenv("CUSTOM_REQUEST_TIMEOUT", str(config.request_timeout))),
            request_interval=float(os.getenv("CUSTOM_REQUEST_INTERVAL", str(config.request_interval))),
            custom_headers=custom_headers if custom_headers else None,
            auth_type=os.getenv("CUSTOM_AUTH_TYPE", "bearer"),
            request_format=os.getenv("CUSTOM_REQUEST_FORMAT", "openai"),
            response_format=os.getenv("CUSTOM_RESPONSE_FORMAT", "openai"),
            custom_params=custom_params if custom_params else None
        )
    
    # 配置加载完成后的验证日志（避免 Windows 控制台编码问题导致异常）
    try:
        print("配置加载完成:")
        print(f"   - 输入目录: {config.input_folder}")
        print(f"   - 输出目录: {config.output_directory}")
        print(f"   - 最大并发数: {config.max_concurrent_requests}")
        print(f"   - API超时时间: {config.request_timeout}秒")
        print(f"   - API请求间隔: {config.request_interval}秒")
        print(f"   - 最大重试次数: {config.max_retries}")
        print(f"   - 默认API提供商: {config.default_provider}")
        print(f"   - 文件名长度限制: {config.max_filename_length}")
        print(f"   - 分块大小: {config.chunk_size}")
        print(f"   - 启用分块: {config.enable_chunking}")
        print(f"   - 每篇论文问题数: {config.questions_per_paper}")
        print(f"   - 每次请求最大问题数: {config.max_questions_per_request}")
    except Exception:
        # 控制台编码异常时静默跳过
        pass
    
    return config

def get_available_providers(config: AppConfig) -> Dict[str, APIProviderConfig]:
    """获取可用的API提供商"""
    providers = {}
    
    if config.openrouter:
        providers["openrouter"] = config.openrouter
    if config.siliconflow:
        providers["siliconflow"] = config.siliconflow
    if config.gemini:
        providers["gemini"] = config.gemini
    if config.custom:
        providers["custom"] = config.custom
        
    return providers

def validate_config(config: AppConfig) -> bool:
    """验证配置有效性"""
    available_providers = get_available_providers(config)
    
    if not available_providers:
        raise ValueError("至少需要配置一个API提供商")
    
    if config.default_provider not in available_providers:
        raise ValueError(f"默认提供商 {config.default_provider} 未配置")
    
    return True

def validate_quantity_control_config(config: AppConfig) -> bool:
    """验证严格数量控制配置的有效性和一致性"""
    
    # 基础数量参数验证
    if config.questions_per_paper <= 0:
        raise ValueError("questions_per_paper 必须大于 0")
    
    if config.max_questions_per_request <= 0:
        raise ValueError("max_questions_per_request 必须大于 0")
    
    # 超量生成配置验证
    if config.overgeneration_ratio < 1.0:
        raise ValueError("overgeneration_ratio 不能小于 1.0")
    
    if config.batch_size <= 0:
        raise ValueError("batch_size 必须大于 0")
    
    # 批次大小一致性验证
    if config.min_batch_size > config.max_batch_size:
        raise ValueError(f"min_batch_size ({config.min_batch_size}) 不能大于 max_batch_size ({config.max_batch_size})")
    
    if config.batch_size < config.min_batch_size or config.batch_size > config.max_batch_size:
        print(f"⚠️ 警告: batch_size ({config.batch_size}) 超出 min/max 范围，将自动调整")
        config.batch_size = max(config.min_batch_size, min(config.batch_size, config.max_batch_size))
    
    # 严格数量控制参数验证
    if config.strict_quantity_control:
        if config.quantity_tolerance < 0.0 or config.quantity_tolerance > 0.5:
            raise ValueError("quantity_tolerance 必须在 0.0-0.5 范围内")
        
        if config.min_acceptable_ratio < 0.3 or config.min_acceptable_ratio > 1.0:
            raise ValueError("min_acceptable_ratio 必须在 0.3-1.0 范围内")
        
        if config.max_retry_for_quantity < 0:
            raise ValueError("max_retry_for_quantity 不能为负数")
        
        # 逻辑一致性检查
        if config.enforce_exact_count and config.quantity_tolerance > 0.0:
            print(f"⚠️ 警告: enforce_exact_count=True 时建议 quantity_tolerance=0.0，当前值: {config.quantity_tolerance}")
        
        # 计算预期生成数量范围
        expected_total = int(config.questions_per_paper * config.overgeneration_ratio)
        min_expected = int(expected_total * config.min_acceptable_ratio)
        
        print(f"📊 严格数量控制配置验证:")
        print(f"   - 目标问题数: {config.questions_per_paper}")
        print(f"   - 超量生成数: {expected_total}")
        print(f"   - 最小可接受数: {min_expected}")
        print(f"   - 数量容忍度: {config.quantity_tolerance * 100:.1f}%")
        print(f"   - 精确匹配: {'启用' if config.enforce_exact_count else '禁用'}")
        print(f"   - 不足回退: {'启用' if config.fallback_on_insufficient else '禁用'}")
    
    return True

def validate_api_provider_availability(config: APIProviderConfig) -> bool:
    """验证API提供商可用性（增强容错性）"""
    import requests
    
    try:
        # 快速密钥格式检查
        if not config.api_key or config.api_key.startswith('<') or config.api_key.startswith('your-'):
            return False
            
        headers = {"Authorization": f"Bearer {config.api_key}"}
        
        # 根据提供商类型构建测试请求
        if config.provider_type == "openrouter":
            test_url = "https://openrouter.ai/api/v1/models"
        elif config.provider_type == "siliconflow":
            # 从endpoint中提取base URL，然后添加models路径
            base_url = config.endpoint.replace("/chat/completions", "")
            test_url = f"{base_url}/models"
        elif config.provider_type == "gemini":
            test_url = f"https://generativelanguage.googleapis.com/v1beta/models?key={config.api_key}"
            headers = {}  # Gemini使用查询参数而不是header
        else:
            return False
        
        # 使用较短的超时时间，快速失败
        response = requests.get(test_url, headers=headers, timeout=5)
        if response.status_code == 200:
            data = response.json()
            # 检查是否包含指定模型
            if config.provider_type in ["openrouter", "siliconflow"]:
                models = data.get("data", [])
                model_ids = [model.get("id", "") for model in models]
                return config.model in model_ids
            else:  # Gemini
                models = data.get("models", [])
                model_names = [model.get("name", "").split("/")[-1] for model in models]
                return config.model in model_names
        return False
            
    except Exception as e:
        print(f"验证API提供商 {config.provider_type} 可用性失败: {e}")
        return False

def get_fallback_provider_config(available_providers: Dict[str, APIProviderConfig], current_provider: str) -> Optional[APIProviderConfig]:
    """获取备用API提供商配置（智能密钥检查）"""
    # 移除当前默认提供商
    remaining_providers = {k: v for k, v in available_providers.items() if k != current_provider}
    
    # 按优先级返回备用提供商
    priority_order = ["siliconflow", "openrouter", "gemini"]
    for provider_name in priority_order:
        if provider_name in remaining_providers:
            provider_config = remaining_providers[provider_name]
            
            # 首先检查API密钥格式是否有效
            if (provider_config.api_key and 
                len(provider_config.api_key.strip()) > 10 and 
                not provider_config.api_key.startswith('<') and 
                not provider_config.api_key.startswith('your-')):
                
                # 有有效密钥，优先返回，跳过网络验证以提高速度
                provider_config.name = provider_name
                return provider_config
            else:
                # 密钥格式无效，继续检查下一个
                continue
    
    # 如果没有找到有有效密钥的提供商，尝试网络验证（作为最后手段）
    for provider_name in priority_order:
        if provider_name in remaining_providers:
            provider_config = remaining_providers[provider_name]
            try:
                # 验证备用提供商是否可用
                if validate_api_provider_availability(provider_config):
                    # 为了保持接口兼容，添加name属性
                    provider_config.name = provider_name
                    return provider_config
            except Exception:
                # 网络验证失败，继续下一个
                continue
    
    return None