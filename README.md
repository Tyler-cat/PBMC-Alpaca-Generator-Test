# PBMC问题生成器

一个专门从医学论文生成训练问题与Alpaca训练数据的工具，专注于PBMC（外周血单核细胞）和免疫细胞研究领域。除通用问题生成外，提供从论文纯文本一键生成 Alpaca 格式数据的流水线脚本，支持中/英/双语叙述性文本控制，并确保输出无长度截断、无“answer:”前缀、无“推理链条”提示语与尾注。核心入口为一行命令的流水线脚本 [tools/pipeline.py](tools/pipeline.py:1)。

## 使用指南（从论文到 Alpaca 数据）

本章节面向仓库使用者，指导如何通过“一行命令”把 papers/*.txt 转为 Alpaca 格式训练数据。

### 1) 核心模块与目录结构概览

- papers/：输入论文纯文本文件目录。将待处理的论文以 .txt 放入此处（文件名任意，内容为整篇论文文本）。
- questions/：问题 JSONL 文件目录。流水线会自动生成最小问题集 [questions/minimal_questions.jsonl](questions/minimal_questions.jsonl:1)（当使用 --regen-questions 时重建）。
- TRANING_DATA/：生成产物目录。每次运行会按日期前缀输出 3 个文件（alpaca_output/errors/summary）。
- tools/：工具脚本目录
  - [tools/pipeline.py](tools/pipeline.py:1)：一键流水线入口（推荐）
  - [tools/generate_alpaca.py](tools/generate_alpaca.py:1)：底层生成器（可独立运行）

### 2) 快速开始（推荐）

准备论文文本
- 将论文纯文本放入 papers/ 目录，例如：
  - papers/Your_Paper_1.txt
  - papers/Your_Paper_2.txt

一行命令运行（在项目根目录执行）
- python tools/pipeline.py --lang zh --force --regen-questions --tail 2

参数说明
- --lang zh：叙述性模板文本使用中文（证据原文保持原语言，不翻译）
- --force：强制重跑并覆盖同日期产物文件
- --regen-questions：按现有 papers/*.txt 重建最小问题集 [questions/minimal_questions.jsonl](questions/minimal_questions.jsonl:1)
- --tail 2：运行结束时打印 Alpaca 输出文件末尾 2 行，便于快速检查

运行后的产物（位于 TRANING_DATA/，文件名前缀含日期）
- YYYYMMDD_alpaca_output.jsonl：主训练数据（每行一个 Alpaca 样本）
- YYYYMMDD_errors.jsonl：生成过程中的异常/缺失情形记录
- YYYYMMDD_summary.json：统计摘要（数量、耗时、异常统计等）

### 3) 语言控制

- 支持 --lang zh|en|bi 与环境变量 ALPACA_LANG，二者同时存在时“命令行优先”。
  - 仅叙述性模板文本受控，证据原文严格保留论文原文，不做翻译。
- 示例
  - 英文叙述：python tools/pipeline.py --lang en --force --regen-questions --tail 3
  - 双语叙述：python tools/pipeline.py --lang bi --force --regen-questions --tail 3
  - 通过环境变量（未显式传 --lang 时生效）：
    - PowerShell：$Env:ALPACA_LANG="zh"; python tools/pipeline.py --force --regen-questions

说明
- 流水线内部会将语言传递给生成器 [tools/generate_alpaca.py](tools/generate_alpaca.py:1)，保证 CLI 参数覆盖环境变量。

### 4) 进阶用法

- 仅重跑生成（不重建问题集）
  - python tools/pipeline.py --lang zh --tail 5
  - 说明：未加 --regen-questions，将复用已存在的 [questions/minimal_questions.jsonl](questions/minimal_questions.jsonl:1)
- 重建最小问题集
  - python tools/pipeline.py --lang zh --regen-questions
- 直接调用底层生成器（跳过流水线封装）
  - python tools/generate_alpaca.py --force --lang zh
  - 说明：该脚本会从 questions/*.jsonl 与 papers/*.txt 读取输入，并在 TRANING_DATA/ 生成 3 个文件（输出/错误/摘要）。

### 5) 输出格式契约

- Alpaca 行结构（每行 JSON 对象包含三字段）
  - instruction：任务指令（受 --lang/ALPACA_LANG 控制的叙述性文本）
  - input：上下文输入（当前为空字符串）
  - output：模型期望答案
- output 字段拼装规范
  - 必含一行 “question: …” 的问题复述
  - 包含一个 <think>…</think> 思考块，用于列示任务理解与证据要点
  - 最后为正式回答正文（无“answer:”前缀）
- 负面约束（保证一致性）
  - 无“来源/说明”尾注
  - 无“推理链条”提示语
  - 无任何长度截断（编辑器若显示“…”，多为长行 UI 折叠，非内容截断）

注：底层实现位于 [tools/generate_alpaca.py](tools/generate_alpaca.py:1)，其写出产物：
- *_alpaca_output.jsonl
- *_errors.jsonl
- *_summary.json

### 6) 常见问题（FAQ）

- VSCode 看到“…”是否被截断？
  - 否。这是编辑器对超长行的 UI 折叠。可开启“自动换行”（View → Toggle Word Wrap）或横向滚动查看完整行。
- Windows PowerShell 如何查看文件末尾行？编码是什么？
  - 查看末尾 10 行：Get-Content TRANING_DATA\YYYYMMDD_alpaca_output.jsonl -Tail 10
  - 编码：UTF-8 无 BOM。外部读取工具需按 UTF-8（无 BOM）打开。
- 为什么没有产物文件？
  - 常见原因：
    - papers 目录为空，未放入任何 .txt 文件
    - 不在仓库根目录执行命令，导致相对路径不正确
  - 排查步骤：
    - 确认 papers/ 下存在至少一个 .txt 文件
    - 重新执行一行命令，并查看控制台的 summary 提示
- invalid_json 的原因与处理
  - 可能原因：questions/*.jsonl 中存在非法 JSON 行或 BOM 头
  - 建议处理：
    - 确保每行均为有效 JSON 对象（无多余逗号/注释）
    - 以 UTF-8 无 BOM 保存
    - 使用 --regen-questions 让流水线重建最小问题集
- 如何只看生成产物末尾若干行？
  - 使用 --tail N 参数，例如：python tools/pipeline.py --lang zh --tail 10

### 7) 命令速查（Cheat Sheet）

- 最小化一键流程（中文叙述）
  - python tools/pipeline.py --lang zh --force --regen-questions --tail 2
- 英文叙述输出
  - python tools/pipeline.py --lang en --force --regen-questions --tail 3
- 双语叙述输出
  - python tools/pipeline.py --lang bi --force --regen-questions --tail 3
- 仅查看更多末尾样本（不重建问题集）
  - python tools/pipeline.py --lang zh --tail 10
- 强制重跑（覆盖当天产物）
  - python tools/pipeline.py --lang zh --force --tail 5
- 重建最小问题集
  - python tools/pipeline.py --lang zh --regen-questions
- 直接调用生成器
  - python tools/generate_alpaca.py --force --lang zh

---
（以下为原有使用说明，保留以供参考）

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

（其余原有章节：使用方法/高级功能/最佳实践/故障排除/开发与扩展/许可证/贡献/联系方式 保持不变）