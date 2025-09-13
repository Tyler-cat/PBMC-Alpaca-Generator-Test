# 🧬 PBMC问题生成器 v2.0 - 企业级API提供商架构

> 一个高度灵活的PBMC（外周血单个核细胞）相关问题生成系统，支持多种API提供商和自定义配置，专为模型微调训练数据生成而设计。

## 🚀 v2.0 重大更新

### ✨ 核心特性

- **🔧 动态配置系统** - 完全移除硬编码，支持环境变量动态配置
- **🌐 多API提供商支持** - OpenRouter、SiliconFlow、Gemini、自定义提供商
- **⚙️ 智能参数合并** - JSON格式的灵活参数配置机制
- **🔐 多样化认证** - Bearer Token、API Key、Basic、自定义认证
- **📡 请求格式适配** - OpenAI、Claude、自定义格式自动适配
- **🎯 结构化问题生成** - 适合模型微调的高质量问题数据
- **📊 智能质量验证** - 多层问题验证和过滤机制
- **🔄 异步并发处理** - 高效的并发任务管理

## 📦 快速开始

### 1. 环境准备

```bash
# 克隆项目
git clone <your-repo-url>
cd finetune

# 安装依赖
pip install -r requirements.txt

# 复制环境配置
cp .env.example .env
```

### 2. 基础配置

编辑 `.env` 文件，选择一个API提供商：

```bash
# 选择API提供商
API_PROVIDER=siliconflow  # 可选：openrouter, siliconflow, gemini, custom

# SiliconFlow配置（推荐）
SILICONFLOW_API_KEY=your-api-key-here
SILICONFLOW_MODEL=deepseek-ai/deepseek-v2.5
SILICONFLOW_BASE_URL=https://api.siliconflow.cn/v1  # 支持自定义URL
```

### 3. 运行系统

```bash
# 基础运行
python run.py

# 或使用Python模块运行
python -m src.main
```

## 🔧 API提供商配置

### SiliconFlow（推荐）

```bash
# 基础配置
SILICONFLOW_API_KEY=your-key-here
SILICONFLOW_MODEL=deepseek-ai/deepseek-v2.5
SILICONFLOW_BASE_URL=https://api.siliconflow.cn/v1

# 高级配置
SILICONFLOW_MAX_TOKENS=100000
SILICONFLOW_TEMPERATURE=0.7
SILICONFLOW_REQUEST_TIMEOUT=600
```

### 🆕 自定义API提供商

系统现在支持任何兼容OpenAI格式的API服务：

```bash
# 基础自定义配置
API_PROVIDER=custom
CUSTOM_API_KEY=your-custom-api-key
CUSTOM_MODEL=your-model-name
CUSTOM_ENDPOINT=http://your-api.com/v1/chat/completions

# 高级自定义配置
CUSTOM_AUTH_TYPE=bearer          # bearer, api_key, basic, custom
CUSTOM_REQUEST_FORMAT=openai     # openai, claude, custom
CUSTOM_RESPONSE_FORMAT=openai    # openai, claude, custom
CUSTOM_MAX_TOKENS=4000
CUSTOM_TEMPERATURE=0.7

# JSON格式自定义参数
CUSTOM_HEADERS={"User-Agent": "PBMC-Generator/2.0", "X-Version": "2.0"}
CUSTOM_PARAMS={"top_k": 50, "repetition_penalty": 1.1, "do_sample": true}
```

## ⚙️ 认证方式配置

### Bearer Token（默认）
```bash
CUSTOM_AUTH_TYPE=bearer
CUSTOM_API_KEY=your-bearer-token
```

### API Key Header
```bash
CUSTOM_AUTH_TYPE=api_key
CUSTOM_API_KEY=your-api-key
# 将添加 X-API-Key: your-api-key 头
```

### Basic Authentication
```bash
CUSTOM_AUTH_TYPE=basic
CUSTOM_API_KEY=username:password
# 将添加 Authorization: Basic base64(username:password) 头
```

## 📡 请求格式配置

### OpenAI格式（默认）
生成标准的 `messages` 格式请求和解析 `choices[0].message.content` 响应。

### Claude格式
生成 `Human: ... Assistant:` 格式请求和解析 `completion` 响应。

### 自定义格式
生成简单的 `prompt` 格式请求，智能解析多种响应字段。

## 🎯 参数合并机制

### 自定义请求头
```bash
# JSON格式配置
CUSTOM_HEADERS={
  "User-Agent": "PBMC-Generator/2.0",
  "X-Version": "2.0",
  "X-Client-ID": "pbmc-001"
}
```

### 自定义请求参数
```bash
# JSON格式配置
CUSTOM_PARAMS={
  "top_k": 50,
  "top_p": 0.9,
  "repetition_penalty": 1.1,
  "do_sample": true,
  "seed": 42
}
```

## 📊 处理配置

### 并发设置
```bash
MAX_CONCURRENT_REQUESTS=5    # 并发请求数
REQUEST_INTERVAL=2.0         # 请求间隔（秒）
MAX_RETRIES=3               # 最大重试次数
```

### 质量控制
```bash
MIN_QUESTION_LENGTH=10                    # 问题最小长度
ENABLE_AI_QUALITY_VALIDATION=false       # AI质量验证
SIMILARITY_THRESHOLD=0.85                # 去重相似度阈值
```

## 🧪 测试和验证

### 配置测试
```bash
# 测试SiliconFlow配置
python test_siliconflow_config.py

# 测试自定义提供商
python test_custom_provider.py

# 测试结构化问题生成
python test_structured_questions.py
```

## 🔍 故障排除

### 常见问题

#### 1. API调用失败
```bash
# 检查API密钥是否正确
echo $SILICONFLOW_API_KEY

# 测试API连接
python simple_405_debug.py
```

#### 2. 配置加载失败
```bash
# 验证环境变量
python test_env_config.py

# 检查JSON格式
python -c "import json; print(json.loads('$CUSTOM_PARAMS'))"
```

## 🚀 部署指南

### 开发环境
```bash
# 本地开发配置
API_PROVIDER=siliconflow
SILICONFLOW_BASE_URL=http://localhost:1234/v1
MAX_CONCURRENT_REQUESTS=1
LOG_LEVEL=DEBUG
```

### 生产环境
```bash
# 生产环境配置
API_PROVIDER=siliconflow
SILICONFLOW_BASE_URL=https://api.siliconflow.cn/v1
MAX_CONCURRENT_REQUESTS=10
ENABLE_AI_QUALITY_VALIDATION=true
LOG_LEVEL=INFO
```

## 📝 最佳实践

### 1. API提供商选择
- **SiliconFlow**: 国内用户，高并发需求
- **OpenRouter**: 海外用户，多模型选择
- **Gemini**: Google生态用户
- **自定义**: 私有部署或特殊需求

### 2. 性能优化
```bash
# 高性能配置
MAX_CONCURRENT_REQUESTS=20
REQUEST_INTERVAL=1.0
ENABLE_CHUNKING=true
CHUNK_SIZE=20000
```

### 3. 质量保证
```bash
# 高质量配置
ENABLE_AI_QUALITY_VALIDATION=true
SIMILARITY_THRESHOLD=0.9
MIN_QUESTION_LENGTH=15
```

## 📚 更新日志

### v2.0.0 (2025-07-31)
- 🆕 完全移除硬编码URL，支持动态配置
- 🆕 自定义API提供商架构
- 🆕 JSON格式参数合并机制
- 🆕 多认证方式支持
- 🆕 智能请求/响应格式适配
- 🔧 优化结构化问题生成
- 🔧 增强问题验证机制
- 🔧 改进并发处理性能

---

**PBMC问题生成器 v2.0** - 为您的模型微调提供高质量的训练数据 🧬✨