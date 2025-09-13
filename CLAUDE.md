# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Enhanced Quality Control System (v2.1 - 2025-09-04)

### Recent Major Enhancements

This codebase has been significantly enhanced with advanced quality control and generation systems:

#### 1. Robust API Request Infrastructure
- **Fixed critical issue**: `generate_medical_answer` method now uses robust API request pattern with retry logic and error recovery
- **Key improvement**: Replaced fragile direct API calls with `_robust_api_request` method in `src/api_client.py:generate_medical_answer()`
- **Result**: Dramatically improved reliability of answer generation API requests

#### 2. LLM-First Generation Strategy
- **Eliminated mechanical fallbacks**: All generation now mandatorily uses LLM for high-quality content
- **Enhanced think block generation**: `tools/generate_alpaca.py` now forces LLM generation for reasoning processes
- **Fixed event loop issues**: Implemented ThreadPoolExecutor solution for nested asyncio execution
- **Quality guarantee**: System throws errors instead of falling back to mechanical generation when LLM fails

#### 3. Advanced LLM Question Screening Module
- **New module**: `src/llm_quality_sorter.py` implements comprehensive LLM-based question quality assessment
- **Multi-criteria evaluation**: Medical relevance, question clarity, knowledge depth, reasoning complexity, educational value
- **Expert-level prompts**: Uses medical education expert persona with PBMC/immunology domain expertise
- **Batch processing**: Efficient batch scoring with context-aware evaluation

#### 4. Intelligent Question Ranking System
- **Context-aware sorting**: Questions are ranked based on original paper content relevance
- **Medical domain optimization**: Evaluation criteria specifically tuned for PBMC/immune cell research
- **Quality-driven selection**: Replaces mechanical algorithms with intelligent LLM-based ranking
- **Strict quantity control**: Ensures exact question count targets are met

#### 5. Comprehensive Quantity Control System
- **New module**: `src/quantity_controller.py` provides strict quantity management
- **Configuration options**: Fine-grained control over quantity tolerance, exact matching, fallback strategies
- **Smart truncation**: Quality-based truncation when overgeneration occurs
- **Validation and monitoring**: Real-time quantity validation with detailed reporting
- **Integration**: Seamlessly integrated into the enhanced generation pipeline

### New Configuration Options

The system now supports advanced configuration for strict quantity control:

```env
# Strict Quantity Control
STRICT_QUANTITY_CONTROL=true           # Enable/disable strict control
QUANTITY_TOLERANCE=0.0                 # Deviation tolerance (0.0-0.5)
ENFORCE_EXACT_COUNT=true              # Force exact quantity matching
FALLBACK_ON_INSUFFICIENT=true         # Enable fallback when insufficient
MIN_ACCEPTABLE_RATIO=0.8              # Minimum acceptable quantity ratio
MAX_RETRY_FOR_QUANTITY=3              # Max retries for quantity targets
```

### Enhanced Pipeline Architecture

The enhanced pipeline now operates in distinct phases:

1. **Phase 1**: Batch raw question generation with configurable overgeneration
2. **Phase 2**: Quality assessment and validation using existing validators
3. **Phase 3**: LLM-based intelligent ranking and selection 
4. **Phase 4**: Strict quantity control with smart truncation/padding
5. **Final Output**: Precisely controlled, high-quality question sets

### Key Technical Improvements

- **Event Loop Management**: Fixed asyncio conflicts in nested execution contexts
- **Error Handling**: Comprehensive error recovery with graceful degradation
- **Performance Monitoring**: Detailed statistics and execution time tracking
- **Quality Assurance**: Multi-layered validation from API to final output
- **Configurability**: Extensive configuration options for different use cases

## Project Summary
A medical paper question generation system specialized for PBMC (Peripheral Blood Mononuclear Cells) and immune cell research. Converts research papers (txt format) into high-quality training questions and Alpaca-format training data for fine-tuning language models.

本文档汇总当前项目的结构、核心模块、类型定义、实现细节与依赖关系，便于快速理解与后续维护。所有引用均标注精确文件路径与行号，便于交叉定位。

## 1. Project Overview

### Primary Goal
Generate high-quality training questions from medical papers (txt format) related to PBMC/immune cell research, outputting structured JSONL for downstream fine-tuning or data processing.

### Core Capabilities
- Multi-vendor LLM API abstraction (OpenRouter/SiliconFlow/Gemini/Custom) with concurrent controlled calls and rate limiting
- Paper scanning, async reading, text chunking, prompt templating, and content relevance determination  
- Intelligent question extraction (tolerant parsing: whole text, partial JSON, mixed fragments), quality assessment, deduplication
- Structured output (QuestionMeta → OutputRecord → fine-tune friendly JSONL)
- Unified logging, performance monitoring, progress display, processing statistics
- CLI entry point (Click), supporting parameter override of .env configuration

### Key Commands (Essential for Development)
- **Main execution**: `python -m src.main -i ./papers -o ./questions -v`
- **Pipeline execution**: `python tools/pipeline.py --lang zh --force --regen-questions --tail 2`
- **Quick startup (Interactive)**: `./start.sh` (Linux/Mac) or `start.bat` (Windows)
- **Web interface**: Accessible via startup script option [1] at http://localhost:5000
- **Testing**: `python -m pytest tests/`
- **Test Alpaca generation**: `python test_alpaca_generation.py` (creates test questions and processes them)
- **Debug API issues**: `python debug_siliconflow_api.py` or `python debug_405_error.py`
- **Validate configuration**: `python debug_config_loading.py`
- **Lint/Typecheck**: Check for any lint commands in project (none configured currently)
- **Run single test**: `python -m pytest tests/test_specific_file.py::test_function_name -v`
- **Run with language environment**: `ALPACA_OUTPUT_LANG=en ALPACA_THINK_LANG=en python3 test_alpaca_generation.py`

## Complete Paper-to-Alpaca Workflow

Based on analysis of multiple README versions (v1.0, v2.0 from 2025-07-31, and latest), this application provides three primary workflows for generating training data from medical papers.

### Workflow 0: Interactive Startup (Recommended for New Users)
**Purpose**: User-friendly interface with guided setup
```bash
# Quick startup with interactive menu (most user-friendly)
./start.sh          # Linux/Mac
start.bat           # Windows
```

**Interactive Menu Options**:
1. **Web Interface** - Visual upload/processing at http://localhost:5000
2. **Command Line Mode** - Batch process papers/ directory  
3. **Full Pipeline** - End-to-end questions + Alpaca conversion
4. **Demo Improvements** - View new features
5. **Configuration Validation**

**Benefits**:
- No command-line knowledge required
- Visual progress monitoring
- Support for 1-500 question quantity selection
- Multi-language configuration interface
- Real-time file upload and download

### Workflow 1: Direct Question Generation (Original)
**Purpose**: Generate questions from papers and save as JSONL format
```bash
# Basic usage - generates questions only
python -m src.main -i ./papers -o ./questions -v

# With API provider override and concurrency control
python -m src.main -i ./papers -o ./questions --api-provider openrouter -j 5

# Dry run to validate files and configuration
python -m src.main -i ./papers --dry-run
```

**Process Flow**:
1. **Input**: Place `.txt` papers in `papers/` directory
2. **Scanning**: `FileProcessor.scan_papers()` identifies all text files
3. **Content Analysis**: `PromptManager.is_content_relevant()` filters for PBMC/immunology content
4. **API Calls**: Concurrent question generation via configured API provider
5. **Quality Control**: Validation, deduplication, medical keyword scoring
6. **Output**: Individual JSONL files per paper in specified output directory

### Workflow 2: Complete Pipeline to Alpaca Format (Recommended)
**Purpose**: End-to-end processing from papers to Alpaca training data
```bash
# Complete pipeline with question regeneration (recommended)
python tools/pipeline.py --force --think-lang zh --output-lang zh --merge-output

# Pipeline with existing questions
python tools/pipeline.py --think-lang en --output-lang en --tail 5
```

**Process Flow**:
1. **Paper Scanning**: Automatically scans `papers/*.txt`
2. **Question Generation**: Creates `questions/minimal_questions.jsonl` if `--force` used
3. **Evidence Extraction**: Links questions to paper content using document names
4. **Alpaca Conversion**: Generates structured training data with:
   - `instruction`: Original question text
   - `input`: Empty string (current format)
   - `output`: Formatted as `question: {text}\n<think>{reasoning}</think>\n{answer}`
5. **Output Generation**: Creates dated files in `TRANING_DATA/`:
   - `YYYYMMDD_alpaca_output.jsonl`: Main training data
   - `YYYYMMDD_errors.jsonl`: Processing errors
   - `YYYYMMDD_summary.json`: Execution statistics

### CLI Command Reference

#### Main Application (`src.main`)
```bash
python -m src.main [OPTIONS]

Required:
  -i, --input-dir DIRECTORY     Papers directory (*.txt files)

Optional:
  -o, --output-dir DIRECTORY    Output directory (default: output)
  -c, --config-file FILE        Custom .env file path
  --api-provider PROVIDER       Override: openrouter|siliconflow|gemini
  -j, --max-concurrent INT      Concurrent requests 1-50 (default: 10)
  --log-level LEVEL            DEBUG|INFO|WARNING|ERROR
  --dry-run                    Scan only, no processing
  -v, --verbose                Detailed output
```

#### Pipeline Tool (`tools/pipeline.py`)
```bash
python tools/pipeline.py [OPTIONS]

Options:
  --force                      Regenerate all questions, overwrite output
  --think-lang LANG           Language for <think> reasoning (zh|en|bi)
  --output-lang LANG          Language for final answers (zh|en|bi)
  --merge-output              Combine all outputs into single file
  --tail N                    Show last N lines of output
```

#### Alpaca Generator (`tools/generate_alpaca.py`)
```bash
python tools/generate_alpaca.py --input_file FILE [OPTIONS]

Required:
  --input_file FILE           Input JSONL questions file

Optional:
  --force                     Ignore existing IDs, reprocess all
  --lang LANG                 Output language (zh|en|bi)
```

### Directory Structure (Core Components)
- `src/`: Core business modules (API clients, file processing, validation, etc.)
- `tools/`: Pipeline scripts for end-to-end processing
  - `pipeline.py`: Main pipeline for paper-to-Alpaca conversion
  - `generate_alpaca.py`: Alpaca format generator
- `debug_*.py`: Diagnostic scripts for API/config/migration issues
- `basic_validation.py`, `independent_test.py`: Algorithm validation (no external dependencies)
- `test_alpaca_generation.py`: End-to-end Alpaca generation testing
- `start.sh`/`start.bat`: Interactive startup scripts for all workflows
- `*.bat` scripts: Various debugging and maintenance utilities for Windows
- `.env/.env.example`: Runtime configuration and API keys
- `papers/`, `questions/`, `TRANING_DATA/`, `logs/`: Data directories
- `tests/`: Test suite with pytest configuration
- `requirements.txt`: Python dependencies

## Development Setup

### Dependencies
Install from `requirements.txt`:
```bash
pip install -r requirements.txt
```

Key dependencies:
- `aiohttp>=3.9.0` - Async HTTP client for API calls
- `python-dotenv==1.0.0` - Environment configuration
- `pydantic==2.5.2` - Data validation and settings
- `loguru==0.7.2` - Advanced logging
- `tenacity==8.2.3` - Retry mechanisms
- `rich==13.7.0` - Terminal formatting
- `click==8.1.7` - CLI framework
- `psutil==5.9.6` - System monitoring
- `aiofiles==23.1.0` - Async file operations

### Configuration
1. Copy `.env.example` to `.env` and configure your API keys:
   ```bash
   cp .env.example .env
   ```

2. Key configuration variables:
   - `API_PROVIDER`: Choose from openrouter/siliconflow/gemini/custom
   - `OPENROUTER_API_KEY`: OpenRouter API key
   - `SILICONFLOW_API_KEY`: SiliconFlow API key  
   - `MAX_CONCURRENT_REQUESTS`: Concurrent API calls (default: 10)
   - `QUESTIONS_PER_PAPER`: Questions generated per paper (default: 35)
   - `ENABLE_CHUNKING`: Enable text chunking for long papers (default: true)

### Testing Framework
- Uses pytest with asyncio support
- Test configuration in `pytest.ini`
- Run tests: `python -m pytest tests/`
- Test markers: `slow`, `integration`, `performance`, `unit`, `api`
- Coverage reporting configured for `src/` directory

## Environment Configuration System

### Configuration Loading Priority
The application uses a layered configuration system with the following priority (highest to lowest):
1. **Command line arguments** (override everything)
2. **Custom .env file** (via `-c/--config-file` parameter)
3. **Default .env file** (in project root)
4. **Environment variables** (system-wide)
5. **Default values** (hardcoded fallbacks)

### Core Configuration Variables

#### API Provider Selection
```bash
# Primary provider selection
API_PROVIDER=openrouter|siliconflow|gemini|custom

# Legacy compatibility
DEFAULT_PROVIDER=openrouter  # Fallback if API_PROVIDER not set
```

#### API Provider Configurations

**OpenRouter** (Multi-model access):
```bash
OPENROUTER_API_KEY=sk-or-v1-your-key-here
OPENROUTER_MODEL=meta-llama/llama-3.1-8b-instruct:free
OPENROUTER_BASE_URL=https://openrouter.ai/api/v1
OPENROUTER_MAX_TOKENS=4000
OPENROUTER_TEMPERATURE=0.7
OPENROUTER_REQUEST_TIMEOUT=60
```

**SiliconFlow** (China-optimized):
```bash
SILICONFLOW_API_KEY=your-siliconflow-key
SILICONFLOW_MODEL=Qwen/Qwen2.5-7B-Instruct
SILICONFLOW_BASE_URL=https://api.siliconflow.cn/v1
SILICONFLOW_MAX_TOKENS=100000
SILICONFLOW_TEMPERATURE=0.7
SILICONFLOW_REQUEST_TIMEOUT=600
```

**Google Gemini**:
```bash
GEMINI_API_KEY=your-gemini-key
GEMINI_MODEL=gemini-1.5-flash
GEMINI_BASE_URL=https://generativelanguage.googleapis.com
GEMINI_MAX_TOKENS=4000
GEMINI_TEMPERATURE=0.7
GEMINI_REQUEST_TIMEOUT=60
```

**Custom Provider** (v2.0 Enterprise Architecture):
```bash
API_PROVIDER=custom
CUSTOM_API_KEY=your-api-key
CUSTOM_MODEL=your-model-name
CUSTOM_ENDPOINT=https://your-api.com/v1/chat/completions

# Authentication methods
CUSTOM_AUTH_TYPE=bearer|api_key|basic|custom

# Request/Response formats
CUSTOM_REQUEST_FORMAT=openai|claude|custom
CUSTOM_RESPONSE_FORMAT=openai|claude|custom

# JSON-format custom parameters
CUSTOM_HEADERS={"User-Agent": "PBMC-Generator/2.0", "X-Version": "2.0"}
CUSTOM_PARAMS={"top_k": 50, "repetition_penalty": 1.1, "temperature": 0.7}
```

#### Processing Configuration
```bash
# Concurrency and rate limiting
MAX_CONCURRENT_REQUESTS=10        # Concurrent API requests (1-50)
REQUEST_INTERVAL=6.0             # Seconds between requests
CLIENT_POOL_SIZE=5               # API client pool size

# Retry mechanism
MAX_RETRIES=3                    # API retry attempts
RETRY_DELAY=2.0                  # Delay between retries (seconds)
API_TIMEOUT=600                  # Request timeout (seconds)

# Task management
TASK_MAX_RETRIES=3               # Task-level retries
TASK_RETRY_DELAY=2.0            # Task retry delay
```

#### Content Processing
```bash
# Text processing
CHUNK_SIZE=15000                 # Text chunk size for large papers
ENABLE_CHUNKING=true            # Enable text chunking
QUESTIONS_PER_PAPER=35          # Questions to generate per paper
MAX_QUESTIONS_PER_REQUEST=35    # Max questions per API call

# File handling
MAX_FILE_SIZE_MB=50             # Maximum paper file size
MAX_FILENAME_LENGTH=100         # Filename length limit
```

#### Quality Control
```bash
# Question validation
MIN_QUESTION_LENGTH=10                    # Minimum question character count
ENABLE_AI_QUALITY_VALIDATION=false       # AI-powered quality check
SIMILARITY_THRESHOLD=0.85                # Deduplication threshold (0.0-1.0)
RELEVANCE_THRESHOLD=0.7                  # Content relevance threshold
```

#### Input/Output Paths
```bash
# Directory paths
INPUT_FOLDER=./papers                    # Paper input directory
OUTPUT_FOLDER=./generated_questions      # Question output directory
OUTPUT_DIRECTORY=./questions            # Alternative output path
```

#### Logging and Monitoring
```bash
# Logging configuration
LOG_LEVEL=INFO|DEBUG|WARNING|ERROR      # Log verbosity
ENABLE_JSON_LOGS=true                   # Structured JSON logs

# Performance monitoring
# (Automatically enabled, no configuration needed)
```

### Language Control for Alpaca Generation
```bash
# Pipeline language control
ALPACA_LANG=zh|en|bi                   # Overall language preference

# Individual component control (newer pipeline versions)
ALPACA_THINK_LANG=zh|en|bi            # Language for <think> reasoning
ALPACA_OUTPUT_LANG=zh|en|bi           # Language for final answers

# Environment variable override (for testing/debugging)
export ALPACA_OUTPUT_LANG=en ALPACA_THINK_LANG=en
python test_alpaca_generation.py
```

### Version-Specific Configuration Notes

**v1.0 (Original)**: Basic configuration with hardcoded endpoints
**v2.0 (2025-07-31)**: Enterprise architecture with full customization
- Removed all hardcoded URLs
- Added JSON parameter merging
- Multi-authentication support
- Dynamic request/response format adaptation

Current version maintains backward compatibility while supporting all v2.0 features.

## Development Setup

### Dependencies
Install from `requirements.txt`:
```bash
pip install -r requirements.txt
```

Key dependencies:
- `aiohttp>=3.9.0` - Async HTTP client for API calls
- `python-dotenv==1.0.0` - Environment configuration
- `pydantic==2.5.2` - Data validation and settings
- `loguru==0.7.2` - Advanced logging
- `tenacity==8.2.3` - Retry mechanisms
- `rich==13.7.0` - Terminal formatting
- `click==8.1.7` - CLI framework
- `psutil==5.9.6` - System monitoring
- `aiofiles==23.1.0` - Async file operations

### Configuration
1. Copy `.env.example` to `.env` and configure your API keys:
   ```bash
   cp .env.example .env
   ```

2. Key configuration variables:
   - `API_PROVIDER`: Choose from openrouter/siliconflow/gemini/custom
   - `OPENROUTER_API_KEY`: OpenRouter API key
   - `SILICONFLOW_API_KEY`: SiliconFlow API key  
   - `MAX_CONCURRENT_REQUESTS`: Concurrent API calls (default: 10)
   - `QUESTIONS_PER_PAPER`: Questions generated per paper (default: 35)
   - `ENABLE_CHUNKING`: Enable text chunking for long papers (default: true)

### Testing Framework
- Uses pytest with asyncio support
- Test configuration in `pytest.ini`
- Run tests: `python -m pytest tests/`
- Test markers: `slow`, `integration`, `performance`, `unit`, `api`
- Coverage reporting configured for `src/` directory

## Architecture Overview

### High-Level Data Flow
1. **Input Processing**: Scan `papers/` directory for .txt files using `FileProcessor.scan_papers()` [`src/file_processor.py:142`](src/file_processor.py:142)
2. **Content Analysis**: Determine content relevance with `PromptManager.is_content_relevant()` [`src/prompt_template.py:176`](src/prompt_template.py:176)
3. **Question Generation**: Use configured API provider to generate questions via `api_client.generate_questions()` [`src/api_client.py:327`](src/api_client.py:327)
4. **Intelligent Extraction**: Parse responses with fault-tolerant JSON extraction [`src/api_client.py:81`](src/api_client.py:81)
5. **Quality Assessment**: Validate and deduplicate questions using `QuestionValidator.validate_questions()` [`src/question_validator.py:561`](src/question_validator.py:561)
6. **Output Generation**: Save to JSONL format via `OutputManager.save_paper_questions()` [`src/output_manager.py:360`](src/output_manager.py:360)

### Core Components
- **API Abstraction**: `BaseAPIClient` with provider-specific implementations (OpenRouter, SiliconFlow, Gemini, Custom)
- **Async Task Management**: `TaskManager` with semaphore-controlled concurrency and retry logic
- **Fault-Tolerant Parsing**: Multiple strategies for extracting structured data from LLM responses
- **Quality Control**: Medical keyword scoring, format validation, similarity-based deduplication
- **Pipeline Integration**: `tools/pipeline.py` for end-to-end processing with Alpaca format output

### Key Design Patterns
- **Factory Pattern**: `APIClientFactory.create_client()` for provider instantiation
- **Strategy Pattern**: Multiple parsing strategies for different response formats
- **Observer Pattern**: Performance monitoring and progress reporting
- **Chain of Responsibility**: Multi-stage question validation and quality assessment

## 2. 类型定义与配置

1) APIProviderConfig（提供商配置）
- 定义位置：[`src/config.py`](src/config.py:14)
- 字段要点：provider_type、api_key、model、endpoint、max_tokens、temperature、request_timeout、request_interval、auth_type、request_format、response_format、custom_headers、custom_params
- 说明：抽象不同厂商/自定义 API 行为及速率控制参数，支撑统一客户端工厂创建。

2) AppConfig（应用配置）
- 定义位置：[`src/config.py`](src/config.py:33)
- 要点：输入/输出路径、并发与重试、文本处理（chunk_size、enable_chunking、questions_per_paper 等）、质量控制、日志及默认 provider
- 加载方法：[`src/config.py.load_config()`](src/config.py:81) 从 .env 装载，支持 config_file 覆盖

3) 问题元数据 QuestionMeta
- 定义位置：[`src/question_validator.py`](src/question_validator.py:17)
- 字段：text、scores、hash、structured_data 等；在 __post_init__ 中计算中文/英文词数、内容哈希
- 质量判定逻辑：QuestionQualityAssessor，放宽规则以期≥80%通过率

4) 输出记录 OutputRecord
- 定义位置：[`src/output_manager.py`](src/output_manager.py:19)
- from_question_meta 构造含质量指标、来源信息、结构化问题体的记录；最终由 JSONLWriter 序列化为微调友好格式

## 3. 关键实现模块

A) API 客户端与响应解析
- 基类 BaseAPIClient：[`src/api_client.py.BaseAPIClient`](src/api_client.py:28)
  - 统一 aiohttp 会话、请求间隔控制 [`_wait_for_request_interval`](src/api_client.py:56)
  - 抽象 `generate_questions(prompt)`

- OpenRouterClient / SiliconFlowClient / GeminiClient / CustomClient：[`src/api_client.py`](src/api_client.py:320)
  - 针对不同 API 的 header/payload/响应字段路径差异做适配
  - 详细的请求/响应日志（status、headers、content-preview、usage）

- 智能问题提取（容错解析）：
  - 从响应文本中提取结构化问题对象：[`_extract_questions_from_response`](src/api_client.py:81)
  - 多策略：
    1) 直接 parse 整体 JSON（list / dict.questions）
    2) 逐行重组“破碎的 JSON 片段”：[`_extract_json_objects_from_text`](src/api_client.py:97) + [`_parse_partial_json_line`](src/api_client.py:184) + [`_extract_field_from_line`](src/api_client.py:199)
    3) 纯文本回退提取：[`_extract_questions_from_plain_text`](src/api_client.py:290)
  - 清洗为统一结构：[`_clean_question_object`](src/api_client.py:254)
    - question（补全问号、最小长度）、key_concepts、analysis_type、importance、source_context
  - 限制数量至 20

- 客户端工厂：[`APIClientFactory.create_client`](src/api_client.py:797) 根据 provider_type 选择具体实现

B) 配置加载与可用性校验
- 从 .env 加载 AppConfig 与各 provider config：[`src/config.py.load_config`](src/config.py:81)
- 提供商可用性验证：[`validate_api_provider_availability`](src/config.py:245)
  - openrouter/siliconflow 读取 /models
  - gemini 使用 query 参数校验
- 备用提供商回退：[`get_fallback_provider_config`](src/config.py:283)

C) 文件扫描与内容读取
- 文件名清理 FileNameSanitizer：[`src/file_processor.py`](src/file_processor.py:15)
  - 替换非法字符、处理保留名、Unicode NFKC、智能截断、隐藏名修正
- 论文文件 PaperFile：[`src/file_processor.py`](src/file_processor.py:87)
  - original_name、sanitized_name、file_path、size、content
- 异步扫描/读取：[`scan_papers`](src/file_processor.py:142)、[`read_paper_content`](src/file_processor.py:173)、[`batch_read_papers`](src/file_processor.py:239)

D) 提示词模板与相关性
- PBMCPromptTemplate：[`src/prompt_template.py`](src/prompt_template.py:6)
  - 标准化“问题生成模板”，要求输出 JSON 字段 question/key_concepts/analysis_type/importance/source_context
- PromptManager：[`src/prompt_template.py`](src/prompt_template.py:113)
  - 格式化各类 prompt，计算相关性评分，阈值判断 [`is_content_relevant`](src/prompt_template.py:176)

E) 问题质量评估与去重
- QuestionQualityAssessor：[`src/question_validator.py`](src/question_validator.py:164)
  - 医学关键词分类与权重（PBMC/omics/disease/method）→ relevance_score
  - 复杂度与格式规则；放宽标准提高通过率（疑问句结尾、最小词数 2、relevance>=0.005）
- QuestionDeduplicator：[`src/question_validator.py`](src/question_validator.py:388)
  - hash + 相似度（SequenceMatcher）双重去重
- QuestionValidator：[`validate_questions`](src/question_validator.py:561)
  - 输入一批结构化问题对象 → 生成 QuestionMeta 列表（附回 structured_data）

F) 输出与校验
- JSONLWriter：[`src/output_manager.py`](src/output_manager.py:121)
  - 将 QuestionMeta 转 OutputRecord，再转为 finetune 格式行写入
  - 文件命名：清理名 + 时间戳 + _questions.jsonl [`_generate_output_filename`](src/output_manager.py:185)
- OutputValidator：[`validate_jsonl_file`](src/output_manager.py:268)
  - 校验必填字段（question、quality_metrics.relevance_score、source_info.source_paper 等）
- OutputManager：[`save_paper_questions`](src/output_manager.py:360)、[`finalize_output`](src/output_manager.py:394)
  - 统计累计、失败清理、目录备份

G) 并发任务编排
- TaskManager：[`src/task_manager.py`](src/task_manager.py:321)
  - ConcurrencyManager（semaphore 控并发）、TaskQueue（队列+结果+统计）、RetryManager（指数退避）、
    ProgressReporter（周期日志）
  - Worker 协程持续消费队列，封装重试策略与完成统计 [`_worker`](src/task_manager.py:392)、[`_process_single_task`](src/task_manager.py:449)

H) 应用主流程（CLI）
- 入口：[`src/main.py.main()`](src/main.py:348)
- PBMCQuestionGenerator：[`src/main.py`](src/main.py:26)
  - initialize()：日志/监控 → provider 选择与可用性校验 → APIClient → PromptManager/TaskManager/Validator/OutputManager
  - process_papers()：扫描 → 入队 → 并发处理 → 汇总统计
  - _process_single_paper()：读取→相关性判定→生成→验证→保存（返回结构化问题列表）
  - 生成策略：短文直接调用，长文按 chunk_size 分段累加
- 运行方式（示例）：
  - python -m src.main -i ./papers -o ./questions
  - python -m src.main -i ./papers --api-provider siliconflow -j 5 -v

## 4. 日志与监控

- 统一日志：[`src/logger_config.py`](src/logger_config.py:383)
  - loguru + 控制台/文件/结构化 JSON；支持轮转/保留/压缩
- 性能监控：[`PerformanceMonitor`](src/logger_config.py:75) 收集 CPU/内存/IO/网络/async 任务数
- Rich 进度展示：[`RichProgressDisplay`](src/logger_config.py:262)（为兼容 Windows 已做简化）
- 全局初始化：[`initialize_logging`](src/logger_config.py:489)、[`setup_monitoring`](src/logger_config.py:507)

## 5. 环境与配置

- .env.example：完整示例与注释，推荐复制为 .env 后填写 API KEY 等
  - 位置：[`./.env.example`](.env.example:1)
- .env：当前本地配置（示例里指定使用 siliconflow、开启分块、每篇 35 问）
  - 位置：[`./.env`](.env:1)
- PyTest 配置：[`pytest.ini`](pytest.ini:1)

## 6. 调试与自诊断脚本

- debug_405_error.py：诊断 405 Method Not Allowed（端点/方法/认证）
  - 位置：[`./debug_405_error.py`](debug_405_error.py:1)
- debug_siliconflow_api.py：定位 400/401/404 与模型/密钥/格式问题
  - 位置：[`./debug_siliconflow_api.py`](debug_siliconflow_api.py:1)
- debug_config_loading.py：确认 dotenv 加载行为与 config 映射
  - 位置：[`./debug_config_loading.py`](debug_config_loading.py:1)
- debug_paper_file_attributes.py：确认 PaperFile 属性（file_path vs path）
  - 位置：[`./debug_paper_file_attributes.py`](debug_paper_file_attributes.py:1)
- debug_worker_count_config.py：核对并发 worker 配置来自 AppConfig
  - 位置：[`./debug_worker_count_config.py`](debug_worker_count_config.py:1)
- diagnostic_architecture_analysis.py：统计异步点、验证迁移一致性
  - 位置：[`./diagnostic_architecture_analysis.py`](diagnostic_architecture_analysis.py:1)
- basic_validation.py / independent_test.py：无外部依赖的算法与流程验证
  - 位置：[`./basic_validation.py`](basic_validation.py:1)、[`./independent_test.py`](independent_test.py:1)

## 7. 端到端执行流程（时序）

1) 入口与配置
   - CLI 读取参数 → [`load_config()`](src/config.py:81) → 应用覆盖 → 创建输出目录
2) 初始化
   - [`PBMCQuestionGenerator.initialize()`](src/main.py:40)：日志/监控、provider 校验与回退、APIClient init、Prompt/Task/Validator/Output init
3) 扫描与任务入队
   - [`FileProcessor.scan_papers()`](src/file_processor.py:142) 找到 txt → 入队 [`TaskManager.add_papers`](src/task_manager.py:333)
4) 并发处理
   - worker 取任务 → [`_process_single_paper`](src/main.py:191)
     - 读取内容 → 相关性判定 → 生成 prompt → [`api_client.generate_questions`](src/api_client.py:327) → 智能抽取
     - [`QuestionValidator.validate_questions`](src/question_validator.py:561) → 质量与去重
     - [`OutputManager.save_paper_questions`](src/output_manager.py:360) → JSONL 输出 + 校验
5) 汇总
   - [`TaskManager.get_results`](src/task_manager.py:550) 统计 → `print_summary` 输出 → `cleanup` 释放资源

## 8. 关键设计权衡与建议

- 鲁棒的响应解析：针对不规范/截断 JSON 的容错策略显著提升了可用性（生产常见），但建议在上游 prompt 强化“严格 JSON 输出”，并为供应商开启工具化 JSON 输出（如 OpenAI function calling/Gemini structured）。
- 速率与稳定性：已内置 request_interval + timeout，可基于 HTTP429/限流头增强自适应 backoff。
- 质量评估：当前以关键词/模式为主，且放宽阈值以提高通过率。若追求更严谨可接入轻量本地模型/规则库（医学术语表、MeSH）。
- 去重策略：SequenceMatcher 对中文合理但成本偏高，后续可考虑 SimHash/MinHash 或向量相似度（本地嵌入）。
- 监控与可观测性：日志 event_data 与结构化 JSON 足够，但建议增加 end-to-end trace_id 贯穿一篇论文的各阶段。

## 9. 快速开始

1) 配置 .env
- 将 `.env.example` 复制为 `.env`，填入实际密钥，设置 API_PROVIDER、MODEL、BASE_URL 等

2) 准备论文
- 放置 txt 文件于 papers/ 目录

3) 运行
**选项 A - 交互式启动 (推荐新用户):**
- Linux/Mac: `./start.sh`
- Windows: `start.bat`

**选项 B - 命令行直接运行:**
- `python -m src.main -i ./papers -o ./questions -v`

**选项 C - 完整流水线:**
- `python tools/pipeline.py --force --think-lang zh --output-lang zh`

4) 结果
- 输出 JSONL 于 ./questions（或 .env 的 OUTPUT_DIRECTORY）
- 完整流水线输出到 TRAINING_DATA/ 
- logs/ 生成 log 与可选结构化 JSON

## 10. 常见问题 FAQ

- HTTP 400/401/404/405
  - 用 [`debug_siliconflow_api.py`](debug_siliconflow_api.py:1) / [`debug_405_error.py`](debug_405_error.py:1) 检查端点、模型、认证、请求体
- 供应商不可用
  - `validate_api_provider_availability` 自动检测；`get_fallback_provider_config` 回退
- 输出 JSONL 校验失败
  - [`OutputValidator.validate_jsonl_file`](src/output_manager.py:272) 查看缺失字段；关注 structured_question 的完整性
- PaperFile 属性错误
  - 统一使用 `paper_file.file_path` 而非 `paper_file.path`（已有诊断脚本覆盖）

## Troubleshooting Guide

### Common Issues and Solutions

#### API Connection Issues
- **HTTP 400/401/404/405**: Use diagnostic scripts
  ```bash
  python debug_siliconflow_api.py  # For SiliconFlow API issues
  python debug_405_error.py       # For 405 Method Not Allowed errors
  ```
- **Provider unavailable**: System automatically validates with `validate_api_provider_availability()` and falls back using `get_fallback_provider_config()`

#### Configuration Problems
- **Config loading issues**: Run `python debug_config_loading.py` to verify dotenv loading
- **Worker count issues**: Check `python debug_worker_count_config.py` to verify AppConfig settings
- **PaperFile attribute errors**: Always use `paper_file.file_path` not `paper_file.path`

#### Output Validation Failures
- **JSONL validation fails**: Use `OutputValidator.validate_jsonl_file()` to check missing fields
- **Focus on `structured_question` completeness**: Ensure all required fields are present
- **Check file encoding**: All files should be UTF-8 without BOM

#### Performance Issues
- **Rate limiting**: Adjust `REQUEST_INTERVAL` in `.env` (currently set to 6.0 seconds)
- **Memory usage**: Monitor with built-in `PerformanceMonitor` at [`src/logger_config.py:75`](src/logger_config.py:75)
- **Concurrency**: Tune `MAX_CONCURRENT_REQUESTS` based on your system and API limits

#### Debug Scripts Usage
- **Architecture analysis**: `python diagnostic_architecture_analysis.py`
- **Basic validation**: `python basic_validation.py` (no external dependencies)
- **Independent testing**: `python independent_test.py` (core algorithm validation)

### Log Analysis
- **Log location**: `logs/pbmc_generator_YYYYMMDD_HHMMSS.log`
- **Structured logs**: JSON format logs in `logs/pbmc_generator_YYYYMMDD_HHMMSS_structured.json` when `ENABLE_JSON_LOGS=true`
- **Performance metrics**: CPU/memory/IO/network/async task monitoring included

—— 以上为当前代码库的结构化研究总结，可作为系统理解与迭代的基线文档。