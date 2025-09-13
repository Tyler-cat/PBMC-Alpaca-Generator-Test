# 从论文文本到 Alpaca 训练数据：完整操作文档

本文档提供端到端的操作说明，指导你从准备论文文本与问题 JSONL，运行生成脚本，直至获得符合 Alpaca 格式的训练数据与配套报告。适用于离线批处理、可断点续跑、纯标准库环境。

目录
1. 背景与目标
2. 目录结构与文件说明
3. 安装与环境要求
4. 输入数据规范
5. 论文文本准备与命名规则
6. 运行指令与参数说明
7. 输出文件与数据格式
8. 断点续跑与增量生成
9. 错误分类与排障指南
10. 实战示例
11. 常见问题 FAQ
12. 二次开发与扩展点


1. 背景与目标
本工具读取 questions 目录中的 JSONL 问题数据，按记录中的 doc_name 定位 papers 目录下同名 .txt 论文文件，基于 meta 或关键词抽取证据段，构造中文思考链与答案，生成符合 Alpaca 指令微调格式的 JSONL 数据集。对应脚本为 [`tools/generate_alpaca.py`](tools/generate_alpaca.py:1)。

核心特性：
- 顶层批量处理所有 questions/*.jsonl
- 纯标准库实现，跨平台可用
- 支持 meta 片段优先，回退全文证据抽取
- 思考链 <think> 可追溯，长度受控
- 完整错误报告与执行摘要
- 断点续跑，自动跳过已处理记录


2. 目录结构与文件说明
项目根目录结构建议如下：
- questions/：问题 JSONL 输入目录（逐行 JSON）
- papers/：论文正文 .txt 文件目录
- TRANING_DATA/：输出目录（脚本自动创建，按日期归档）
- tools/generate_alpaca.py：主处理脚本
- README.md、USAGE.md：说明与使用文档

脚本中关键常量（可直接查看实现处行号）：
- 输出目录常量与日期命名：[`TRAINING_DIR`, `DATE_STR`, `OUTPUT_PATH`, `ERRORS_PATH`, `SUMMARY_PATH`](tools/generate_alpaca.py:41)
- 问题文件枚举：[`list_question_files()`](tools/generate_alpaca.py:59)


3. 安装与环境要求
- Python 3.7+
- 无第三方依赖（仅标准库）
- Windows/macOS/Linux 通用

建议使用虚拟环境（可选）：
```bash
python -m venv test_env
# Windows
test_env\Scripts\activate
# macOS/Linux
source test_env/bin/activate
```

4. 输入数据规范

4.1 问题 JSONL（questions/*.jsonl）
- 每行一条 JSON 记录，必须包含字段：
  - id：唯一标识（字符串或整数）
  - question：问题文本（字符串，建议中文）
  - doc_name：对应论文文件名（不含或含 .txt 均可）
- 可选字段：
  - meta：定位辅助信息对象（如 start_line/end_line/para）

示例行：
{"id":"Q1","question":"FOXA1 突变如何影响前列腺癌表型？","doc_name":"Nature_organoid-cancer_FOXA1 mutations alter pioneering activity, differentiation and prostate cancer phenotypes._31243370_PMC-2019-Jul-NA"}

4.2 meta 字段支持
- 行号范围：start_line, end_line（0-based，闭区间），并自动扩展上下文行数（默认 5 行），详见 [`extract_with_meta`](tools/generate_alpaca.py:112)
- 段落索引：para（按空行切段，周边段落上下文适度拼接）
- page 等 PDF 页码信息不会精准解析，忽略或仅作注记

5. 论文文本准备与命名规则

5.1 存放位置
- 将论文纯文本文件放入 papers/ 目录中，编码优先使用 UTF-8。

5.2 命名与匹配
- doc_name 若不含扩展名，脚本自动追加 .txt 再匹配
- 先进行大小写敏感匹配；若失败，进行一次大小写无关匹配
- 逻辑实现：[`normalize_doc_filename`](tools/generate_alpaca.py:66)

示例：
questions/Some_paper_20250728_questions.jsonl
papers/Some_paper.txt

5.3 文本编码与读取
- 优先尝试 UTF-8，降级 GBK/GB2312/latin-1，见 [`read_text_file`](tools/generate_alpaca.py:98)

6. 运行指令与参数说明

6.1 基本用法
确保当前目录为项目根目录：
```bash
python tools/generate_alpaca.py
```

6.2 执行流程（高层步骤）
- 枚举顶层 questions/*.jsonl（[`list_question_files`](tools/generate_alpaca.py:59)）
- 逐行解析 JSON，并校验必填字段
- 根据 doc_name 定位 papers 下对应 .txt
- 优先按 meta 抽取片段；无效则基于关键词选取证据（[`pick_evidence_snippets`](tools/generate_alpaca.py:181)）
- 生成 <think> 与中文答案（[`build_think_block`](tools/generate_alpaca.py:219), [`build_output_field`](tools/generate_alpaca.py:248)）
- 写出 Alpaca JSONL、错误报告、执行摘要（[`process_questions_file`](tools/generate_alpaca.py:358), [`main`](tools/generate_alpaca.py:413)）

注：目前脚本使用内置常量，不提供命令行参数开关；如需参数化，可在脚本中添加 argparse。

7. 输出文件与数据格式

7.1 输出路径（按当前日期 yyyyMMdd）
- 训练数据：TRANING_DATA/<DATE>_alpaca_output.jsonl
- 错误报告：TRANING_DATA/<DATE>_errors.jsonl
- 执行摘要：TRANING_DATA/<DATE>_summary.json

7.2 Alpaca 行格式
每行一个 JSON 对象：
{
  "instruction": "{原问题文本}",
  "input": "",
  "output": "question: {原问题文本}\n<think>{思考过程与证据}</think>\nanswer: {最终答案}"
}

其中 output 的拼接实现：[`build_output_field`](tools/generate_alpaca.py:248)

7.3 错误报告行格式
示例（不同错误类型字段略有差异）：
{
  "id": "Q1",
  "doc_name": "Some_paper",
  "error": "DOC_NOT_FOUND",
  "detail": "无法在 ./papers 下找到对应文献",
  "tried_paths": ["./papers/Some_paper.txt", "./papers/SOME_PAPER.txt"]
}

7.4 执行摘要 summary.json
{
  "date": "20250805",
  "question_files": ["questions/xxx.jsonl", "..."],
  "output_file": "TRANING_DATA/20250805_alpaca_output.jsonl",
  "errors_file": "TRANING_DATA/20250805_errors.jsonl",
  "stats": {
    "files": 2,
    "processed": 96,
    "errors": 96,
    "invalid_json": 0,
    "skipped": 0
  }
}

8. 断点续跑与增量生成
脚本会读取既有 OUTPUT_PATH 与 ERRORS_PATH 中所有 id，形成 existing_ids 集合；当再次运行时，遇到重复 id 的记录将跳过计入 skipped。实现位置：
- 在 main 中构建 existing_ids 并以追加模式打开文件（见 [`main`](tools/generate_alpaca.py:413) 的修改段）
- 在逐行处理时跳过重复 id（[`process_questions_file`](tools/generate_alpaca.py:358) 处新增的 existing_ids 判断）

注意：
- 若希望“从零重新生成”，请先删除对应日期的 TRANING_DATA 文件，或修改脚本日期常量/输出路径。

9. 错误分类与排障指南

9.1 错误类型
- MISSING_FIELDS：缺少 id/question/doc_name（[`process_record`](tools/generate_alpaca.py:253)）
- DOC_NOT_FOUND：找不到论文文本
- EVIDENCE_INSUFFICIENT：未识别到足够相关的证据片段
- INVALID_JSON：输入行非合法 JSON（[`process_questions_file`](tools/generate_alpaca.py:358)）

9.2 排障步骤
- 编码乱码：确保论文文件为 UTF-8；或依赖自动降级（[`read_text_file`](tools/generate_alpaca.py:98)）
- 匹配失败：确认 doc_name 与 papers 下文件名一致；注意大小写与空格/标点
- meta 抽取失效：核对 start_line/end_line 是否 0-based 且范围合法；para 是否为存在的段落索引
- 证据不足：增加 TOP_K_SNIPPETS、调整 SNIPPET_MAX_CHARS（脚本顶部常量），或优化问题文本描述

10. 实战示例

10.1 准备输入
- 在 questions/ 放入两个文件：
  - A_20250728_questions.jsonl（含多条记录，包含 doc_name 与可选 meta）
  - B_20250728_questions.jsonl
- 在 papers/ 放入：
  - A.txt、B.txt（与 doc_name 对应）

10.2 执行命令
```bash
python tools/generate_alpaca.py
```

10.3 查看结果
- TRANING_DATA/20250805_alpaca_output.jsonl（按当天日期变化）
- TRANING_DATA/20250805_errors.jsonl
- TRANING_DATA/20250805_summary.json

10.4 校验一条样例
- 打开 alpaca_output.jsonl 随机查看一行，确认：
  - instruction 等于问题原文
  - input 为空字符串
  - output 形如：
    question: ...
    <think>...证据摘录: [证据1] ...</think>
    answer: 基于文献片段可得出以下要点：...

11. 常见问题 FAQ
Q1：输出中文乱码（终端显示为 ）？
A：这是 Windows 控制台编码显示问题。文件内容本身为 UTF-8 正常，可在编辑器中打开 TRANING_DATA 下文件检查；或将终端切换至 UTF-8。

Q2：如何只处理单个 questions 文件？
A：当前脚本会处理 questions 目录顶层所有 .jsonl。临时方案：将不需要的文件移走或改扩展名；或在脚本中对 list_question_files 增加过滤。

Q3：如何提升证据质量？
A：可改进 score_sentence/切句逻辑（[`score_sentence`](tools/generate_alpaca.py:170), [`split_to_sentences`](tools/generate_alpaca.py:159)），或结合领域关键词表优化打分。

Q4：如何控制 <think> 长度？
A：修改 MAX_THINK_LEN（[`MAX_THINK_LEN`](tools/generate_alpaca.py:49)），默认 1800 字符。

Q5：如何记录更多调试信息？
A：可在 process_record/process_questions_file 中增加打印或额外字段写入 errors.jsonl。

12. 二次开发与扩展点
- 递归扫描 questions 子目录（调整 [`list_question_files`](tools/generate_alpaca.py:59)）
- 参数化输入/输出路径与阈值（添加 argparse）
- 并行处理（多进程/多线程 IO）
- 引入更强分句与中文分词（需第三方库）
- 丰富回答生成策略，分任务模板化（[`build_think_block`](tools/generate_alpaca.py:219), [`build_output_field`](tools/generate_alpaca.py:248)）

至此，你可以按第 6 节“运行指令与参数说明”一步完成从论文文本到 Alpaca 训练数据的生成。若需自定义流程，请参考对应实现函数的行号链接进行修改与扩展。