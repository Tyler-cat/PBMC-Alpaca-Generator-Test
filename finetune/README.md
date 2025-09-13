# PBMC问题生成器

一个专门从医学论文生成训练问题的工具，专注于PBMC（外周血单核细胞）和免疫细胞研究领域。该工具可以处理txt格式的医学论文，使用多种大语言模型API生成高质量的问题，用于训练医学领域的语言模型。

## 功能特点

### 🧬 医学专业化
- 专门针对PBMC和免疫细胞研究优化
- 支持scRNA-seq、bulk RNA-seq、流式细胞术等研究方法
- 智能识别医学概念和关键术语

### 🚀 高性能处理
- 异步并发处理，支持10-50个并发API请求
- 智能任务队列管理和负载均衡
- 实时性能监控和进度跟踪

### 🔧 多API支持
- **OpenRouter**: 访问多种开源和商业模型
- **SiliconFlow**: 国内高速API服务
- **Google Gemini**: Google的先进语言模型
- **自定义提供商**: 支持任意兼容API服务
- 统一的API接口，易于扩展
- 灵活的参数合并和认证配置

### 📝 智能问题生成
- 基于内容重要性的多角度问题生成策略
- 自动去重和质量验证
- 支持长文档分段处理

### 🛡️ 稳定可靠
- 全面的错误处理和自动重试机制
- 智能文件名处理，支持中文和特殊字符
- 完整的日志系统和性能监控

## 安装

### 环境要求
- Python 3.8+
- 8GB+ RAM（推荐）
- 稳定的网络连接

### 安装步骤

1. **克隆项目**
```bash
git clone <repository-url>
cd pbmc-question-generator
```

2. **创建虚拟环境**
```bash
python -m venv venv
source venv/bin/activate  # Linux/Mac
# 或
venv\Scripts\activate  # Windows
```

3. **安装依赖**
```bash
pip install -r requirements.txt
```

## 配置

### 1. 创建环境配置文件

复制示例配置文件：
```bash
cp .env.example .env
```

### 2. 配置API密钥

编辑 `.env` 文件，添加你的API配置：

```env
# API提供商选择 (openrouter/siliconflow/gemini/custom)
API_PROVIDER=openrouter

# OpenRouter配置
OPENROUTER_API_KEY=your_openrouter_key_here
OPENROUTER_MODEL=meta-llama/llama-3.1-8b-instruct:free

# SiliconFlow配置
SILICONFLOW_API_KEY=your_siliconflow_key_here
SILICONFLOW_MODEL=Qwen/Qwen2.5-7B-Instruct

# Gemini配置
GEMINI_API_KEY=your_gemini_key_here
GEMINI_MODEL=gemini-1.5-flash

# 自定义API提供商配置
CUSTOM_API_KEY=your-custom-api-key-here
CUSTOM_ENDPOINT=http://localhost:8000/v1/chat/completions
CUSTOM_MODEL=your-custom-model-name
CUSTOM_AUTH_TYPE=bearer
CUSTOM_REQUEST_FORMAT=openai
CUSTOM_RESPONSE_FORMAT=openai
CUSTOM_HEADERS={"User-Agent": "PBMC-Generator/1.0", "X-Custom-Header": "value"}
CUSTOM_PARAMS={"top_k": 50, "repetition_penalty": 1.1, "temperature": 0.7}

# 处理参数
MAX_CONCURRENT_REQUESTS=10
MAX_RETRIES=3
RETRY_DELAY=2.0

# 质量控制
MIN_QUESTION_LENGTH=10
ENABLE_AI_QUALITY_VALIDATION=false
```

### 3. API密钥获取

#### OpenRouter
1. 访问 [OpenRouter](https://openrouter.ai/)
2. 注册账号并获取API密钥
3. 推荐模型：`meta-llama/llama-3.1-8b-instruct:free`（免费）

#### SiliconFlow  
1. 访问 [SiliconFlow](https://siliconflow.cn/)
2. 注册账号并获取API密钥
3. 推荐模型：`Qwen/Qwen2.5-7B-Instruct`

#### Google Gemini
1. 访问 [Google AI Studio](https://aistudio.google.com/)
2. 创建API密钥
3. 推荐模型：`gemini-1.5-flash`

#### 自定义API提供商
1. 设置 `API_PROVIDER=custom`
2. 配置自定义端点和认证信息
3. 支持多种认证方式：
   - `bearer`: Bearer Token认证（默认）
   - `api_key`: API Key认证
   - `basic`: Basic认证
   - `custom`: 自定义认证头

##### 自定义提供商配置详解

**基础配置**
```env
CUSTOM_API_KEY=your-api-key
CUSTOM_ENDPOINT=https://your-api-endpoint.com/v1/chat/completions
CUSTOM_MODEL=your-model-name
```

**认证类型**
```env
# Bearer Token (默认)
CUSTOM_AUTH_TYPE=bearer

# API Key认证
CUSTOM_AUTH_TYPE=api_key

# Basic认证
CUSTOM_AUTH_TYPE=basic

# 自定义认证
CUSTOM_AUTH_TYPE=custom
```

**请求/响应格式**
```env
# OpenAI格式 (默认)
CUSTOM_REQUEST_FORMAT=openai
CUSTOM_RESPONSE_FORMAT=openai

# Claude格式
CUSTOM_REQUEST_FORMAT=claude
CUSTOM_RESPONSE_FORMAT=claude

# 自定义格式
CUSTOM_REQUEST_FORMAT=custom
CUSTOM_RESPONSE_FORMAT=custom
```

**自定义参数和头部**
```env
# 自定义HTTP头部（JSON格式）
CUSTOM_HEADERS={"User-Agent": "PBMC-Generator/1.0", "X-API-Version": "2024-01"}

# 自定义请求参数（JSON格式）
CUSTOM_PARAMS={"top_k": 50, "repetition_penalty": 1.1, "max_tokens": 2048}
```

## 使用方法

### 基本用法

```bash
# 处理论文目录
python -m src.main -i /path/to/papers -o /path/to/output

# 指定API提供商和并发数
python -m src.main -i ./papers -o ./questions --api-provider openrouter -j 5

# 详细模式运行
python -m src.main -i ./papers -o ./questions --verbose

# 干跑模式（只扫描不处理）
python -m src.main -i ./papers --dry-run
```

### 命令行参数

| 参数 | 简写 | 必需 | 说明 |
|------|------|------|------|
| `--input-dir` | `-i` | ✅ | 包含txt格式论文的输入目录 |
| `--output-dir` | `-o` | ❌ | 输出目录（默认：output） |
| `--config-file` | `-c` | ❌ | 配置文件路径 |
| `--api-provider` | - | ❌ | API提供商（openrouter/siliconflow/gemini/custom） |
| `--max-concurrent` | `-j` | ❌ | 最大并发请求数（1-50，默认10） |
| `--log-level` | - | ❌ | 日志级别（DEBUG/INFO/WARNING/ERROR） |
| `--dry-run` | - | ❌ | 干跑模式，只扫描文件 |
| `--verbose` | `-v` | ❌ | 详细输出模式 |

### 输入文件要求

- **格式**：纯文本文件（.txt）
- **编码**：UTF-8（推荐）或GBK/GB2312
- **内容**：医学论文，特别是PBMC/免疫细胞相关研究
- **大小**：建议单文件不超过50MB

### 输出文件格式

每个论文会生成对应的JSONL文件：

```jsonl
{"question": "PBMC细胞在炎症反应中的主要作用机制是什么？", "metadata": {"relevance_score": 0.95, "complexity": "medium", "keywords": ["PBMC", "inflammation", "mechanism"]}}
{"question": "如何通过流式细胞术分析T细胞亚群的功能状态？", "metadata": {"relevance_score": 0.89, "complexity": "high", "keywords": ["flow cytometry", "T cells", "functional analysis"]}}
```

## 高级功能

### 1. 性能监控

应用运行时会显示实时的性能信息：
- CPU和内存使用率
- 网络IO统计
- 任务处理进度
- 错误和重试统计

### 2. 日志管理

日志文件保存在 `logs/` 目录下：
- 常规日志：`pbmc_generator_YYYYMMDD_HHMMSS.log`
- 结构化日志：`pbmc_generator_YYYYMMDD_HHMMSS_structured.json`
- 自动轮转和压缩

### 3. 质量控制

- **内容相关性检查**：自动过滤与PBMC/免疫细胞无关的内容
- **问题质量评估**：基于长度、关键词、语法等规则
- **去重机制**：同一论文内问题去重
- **AI质量验证**：可选的AI驱动质量评估

### 4. 错误恢复

- **自动重试**：API调用失败自动重试，指数退避
- **断点续传**：支持从中断点继续处理
- **错误报告**：详细的错误日志和统计

## 最佳实践

### 1. 性能优化

```bash
# 根据你的系统配置调整并发数
# CPU核心数较多时可以增加并发
python -m src.main -i ./papers -j 20

# 内存较少时减少并发数
python -m src.main -i ./papers -j 5
```

### 2. 批处理大量文件

```bash
# 先用干跑模式检查文件
python -m src.main -i ./large_dataset --dry-run

# 分批处理
python -m src.main -i ./batch1 -o ./output/batch1
python -m src.main -i ./batch2 -o ./output/batch2
```

### 3. 调试模式

```bash
# 开启详细日志进行调试
python -m src.main -i ./papers --log-level DEBUG --verbose
```

## 故障排除

### 常见问题

1. **API密钥无效**
   - 检查 `.env` 文件中的密钥是否正确
   - 确认API服务商账户状态和余额

2. **网络连接问题**
   - 检查网络连接稳定性
   - 考虑使用国内API服务商（SiliconFlow）

3. **内存不足**
   - 减少并发请求数 (`-j` 参数)
   - 处理较小的文件批次

4. **文件编码问题**
   - 确保输入文件为UTF-8编码
   - 工具会自动尝试GBK/GB2312编码

5. **自定义提供商配置问题**
   - 检查 `CUSTOM_ENDPOINT` 是否正确且可访问
   - 验证 `CUSTOM_HEADERS` 和 `CUSTOM_PARAMS` 是否为有效JSON格式
   - 确认认证类型与API服务要求匹配
   - 测试自定义API端点的连通性

### 日志分析

查看详细日志：
```bash
tail -f logs/pbmc_generator_*.log
```

查看错误统计：
```bash
grep "ERROR" logs/pbmc_generator_*.log
```

## 开发和扩展

### 项目结构

```
pbmc-question-generator/
├── src/
│   ├── __init__.py
│   ├── main.py              # 主应用入口
│   ├── config.py            # 配置管理
│   ├── file_processor.py    # 文件处理
│   ├── api_client.py        # API客户端
│   ├── prompt_template.py   # 提示模板
│   ├── task_manager.py      # 任务管理
│   ├── question_validator.py # 问题验证
│   ├── output_manager.py    # 输出管理
│   └── logger_config.py     # 日志配置
├── logs/                    # 日志目录
├── output/                  # 输出目录
├── requirements.txt         # 依赖列表
├── .env.example            # 配置示例
└── README.md               # 使用说明
```

### 自定义API提供商架构

本项目支持灵活的自定义API提供商架构，无需修改代码即可集成新的API服务：

#### 支持的特性
- **多种认证方式**: Bearer Token, API Key, Basic Auth, 自定义认证
- **灵活的请求格式**: OpenAI, Claude, 或自定义格式
- **参数合并机制**: 通过JSON配置自定义请求参数和HTTP头部
- **智能响应解析**: 自动适配不同的响应格式

#### 配置示例

```env
# 基础配置
API_PROVIDER=custom
CUSTOM_API_KEY=sk-1234567890abcdef
CUSTOM_ENDPOINT=https://api.example.com/v1/chat/completions
CUSTOM_MODEL=custom-llm-model

# 认证配置
CUSTOM_AUTH_TYPE=bearer

# 格式配置
CUSTOM_REQUEST_FORMAT=openai
CUSTOM_RESPONSE_FORMAT=openai

# 自定义参数（避免大量环境变量）
CUSTOM_HEADERS={"User-Agent": "PBMC-Generator/1.0", "X-Client-Version": "1.0"}
CUSTOM_PARAMS={"temperature": 0.7, "top_p": 0.9, "max_tokens": 2048}
```

#### 添加新的API提供商

如需添加新的内置提供商：

1. 在 `api_client.py` 中继承 `BaseAPIClient` 基类
2. 在 `config.py` 中添加相应配置
3. 在 `APIClientFactory` 中注册新客户端

对于临时或测试用途，建议使用自定义提供商配置。

## 许可证

[添加许可证信息]

## 贡献

欢迎提交Issues和Pull Requests！

## 联系方式

[添加联系信息]