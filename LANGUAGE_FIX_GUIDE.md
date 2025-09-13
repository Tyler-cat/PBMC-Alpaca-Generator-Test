# 语言配置修复使用指南

## 修复内容概述

✅ **修复完成！** 英文配置下不再输出中文内容。

### 主要修复项目：

1. **默认语言从中文改为英文**
   - `pipeline.py`: 默认语言 `zh` → `en`
   - `generate_alpaca.py`: 默认语言 `zh` → `en`

2. **硬编码中文模板全部改为多语言支持**
   - `build_think_block()` 函数支持英文/中文/双语模板
   - 错误消息支持多语言
   - 证据不足消息支持多语言

3. **CLI参数支持语言配置**
   - `src/main.py` 新增 `--think-lang` 和 `--output-lang` 参数
   - 支持 `en`、`zh`、`bi` 三种语言选项

## 使用方法

### 1. 环境变量配置（推荐）
```bash
# 纯英文输出
export ALPACA_LANG=en

# 纯中文输出  
export ALPACA_LANG=zh

# 中英双语输出
export ALPACA_LANG=bi
```

### 2. Pipeline 工具使用
```bash
# 纯英文配置
python tools/pipeline.py --think-lang en --output-lang en --force

# 纯中文配置
python tools/pipeline.py --think-lang zh --output-lang zh --force

# 混合配置（英文思考，中文输出）
python tools/pipeline.py --think-lang en --output-lang zh --force
```

### 3. 主应用CLI使用
```bash
# 纯英文配置
python -m src.main -i ./papers -o ./questions --think-lang en --output-lang en

# 纯中文配置  
python -m src.main -i ./papers -o ./questions --think-lang zh --output-lang zh

# 混合配置
python -m src.main -i ./papers -o ./questions --think-lang en --output-lang zh
```

### 4. Alpaca生成工具使用
```bash
# 纯英文输出
python tools/generate_alpaca.py --input_file questions/test.jsonl --lang en --force

# 纯中文输出
python tools/generate_alpaca.py --input_file questions/test.jsonl --lang zh --force

# 双语输出
python tools/generate_alpaca.py --input_file questions/test.jsonl --lang bi --force
```

## 输出示例对比

### 修复前（硬编码中文）
```json
{
  "instruction": "What are the main functions of PBMC?",
  "input": "",
  "output": "<think>任务理解: 针对给定文献内容回答所提问题，仅依据文献证据作答。\n关键信息提取: 基于文献中与问题最相关的片段进行整理与归纳。\n证据摘录:\n[证据1] ...</think>\n基于文献可提炼的要点如下:\n- ...\n\n结论：综合上述证据..."
}
```

### 修复后（英文配置）
```json
{
  "instruction": "What are the main functions of PBMC?",
  "input": "",
  "output": "<think>Task understanding: Answer the given question based solely on the provided literature content.\nKey information extraction: Organize and summarize the most relevant segments from the literature.\nEvidence excerpts:\n[Evidence 1] ...</think>\nKey points derived from the paper:\n- ...\n\nConclusion: Synthesizing the above evidence..."
}
```

## 优先级顺序

系统按以下优先级读取语言配置：

1. **命令行参数** (最高优先级)
   - `--think-lang`, `--output-lang`, `--lang`
   
2. **环境变量**
   - `ALPACA_LANG`
   
3. **默认值** (最低优先级)
   - 默认为 `en` (英文)

## 验证修复效果

运行验证脚本确认修复效果：
```bash
python test_lang_fix.py
```

预期所有测试都应该显示 ✅ 通过。

## 注意事项

- 环境变量 `ALPACA_LANG` 会影响所有工具的默认行为
- 命令行参数具有最高优先级，会覆盖环境变量
- 无效的语言配置会自动回退到英文 (`en`)
- 双语模式 (`bi`) 会同时输出中英文内容，用 `/` 分隔