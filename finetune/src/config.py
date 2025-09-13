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
    model: str
    endpoint: str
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
    config.questions_per_paper = int(os.getenv("QUESTIONS_PER_PAPER", os.getenv("MAX_QUESTIONS_PER_REQUEST", "35")))
    config.max_questions_per_request = int(os.getenv("MAX_QUESTIONS_PER_REQUEST", "35"))
    
    # 质量控制配置
    config.min_question_length = int(os.getenv("MIN_QUESTION_LENGTH", "10"))
    config.enable_ai_quality_validation = os.getenv("ENABLE_AI_QUALITY_VALIDATION", "false").lower() == "true"
    
    # 优先使用API_PROVIDER，兼容DEFAULT_PROVIDER
    config.default_provider = os.getenv("API_PROVIDER", os.getenv("DEFAULT_PROVIDER", "openrouter"))
    
    # OpenRouter配置
    if os.getenv("OPENROUTER_API_KEY"):
        config.openrouter = APIProviderConfig(
            provider_type="openrouter",
            api_key=os.getenv("OPENROUTER_API_KEY"),
            model=os.getenv("OPENROUTER_MODEL", "anthropic/claude-3.5-sonnet"),
            endpoint="https://openrouter.ai/api/v1/chat/completions",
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
    
    # 配置加载完成后的验证日志
    print(f"🔧 配置加载完成:")
    print(f"   • 输入目录: {config.input_folder}")
    print(f"   • 输出目录: {config.output_directory}")
    print(f"   • 最大并发数: {config.max_concurrent_requests}")
    print(f"   • API超时时间: {config.request_timeout}秒")
    print(f"   • API请求间隔: {config.request_interval}秒")
    print(f"   • 最大重试次数: {config.max_retries}")
    print(f"   • 默认API提供商: {config.default_provider}")
    print(f"   • 文件名长度限制: {config.max_filename_length}")
    print(f"   • 分块大小: {config.chunk_size}")
    print(f"   • 启用分块: {config.enable_chunking}")
    print(f"   • 每篇论文问题数: {config.questions_per_paper}")
    print(f"   • 每次请求最大问题数: {config.max_questions_per_request}")
    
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

def validate_api_provider_availability(config: APIProviderConfig) -> bool:
    """验证API提供商可用性"""
    import requests
    
    try:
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
        
        response = requests.get(test_url, headers=headers, timeout=10)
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
    """获取备用API提供商配置"""
    # 移除当前默认提供商
    remaining_providers = {k: v for k, v in available_providers.items() if k != current_provider}
    
    # 按优先级返回备用提供商
    priority_order = ["siliconflow", "openrouter", "gemini"]
    for provider_name in priority_order:
        if provider_name in remaining_providers:
            provider_config = remaining_providers[provider_name]
            # 验证备用提供商是否可用
            if validate_api_provider_availability(provider_config):
                # 为了保持接口兼容，添加name属性
                provider_config.name = provider_name
                return provider_config
    
    return None