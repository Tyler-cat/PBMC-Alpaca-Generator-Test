# PBMC Question Generator - Web Application

一个美观的网页应用，专为PBMC（外周血单核细胞）和免疫细胞研究论文设计，支持多种格式文件上传、在线预览、智能问题生成和Alpaca格式训练数据输出。

## ✨ 主要功能

### 📁 多格式文件支持
- **PDF文档** (.pdf) - 智能提取文本内容
- **Word文档** (.docx, .doc) - 完整格式解析
- **文本文件** (.txt) - 直接文本处理  
- **富文本格式** (.rtf) - 格式化文本提取
- **Markdown文件** (.md) - 标记语言解析
- **HTML文件** (.html, .htm) - 网页内容提取

### 👁️ 在线预览功能
- 文件上传后即时预览内容
- 多文件标签页浏览
- 文本提取质量验证
- 大文件快速预览支持

### 🤖 智能问题生成
- 基于AI模型的智能分析
- PBMC相关领域专业化
- 支持中文、英文、双语输出
- 可配置问题生成数量
- 质量自动评估和筛选

### 📊 实时进度跟踪
- WebSocket实时通信
- 详细的处理阶段显示
- 进度百分比可视化
- 错误状态及时反馈

### 📥 数据导出下载
- **Alpaca格式训练数据** - 直接用于模型微调
- **处理报告** - 详细统计和分析结果
- **错误日志** - 调试和问题诊断
- 批量文件打包下载

### 🔒 安全可靠
- 本地处理不泄露数据
- 文件格式安全检查
- 任务状态完整跟踪
- 错误恢复机制

## 🚀 快速开始

### 环境要求
- Python 3.8+
- 推荐使用虚拟环境

### 安装依赖

1. **安装Web应用依赖**
```bash
pip install -r web_requirements.txt
```

2. **安装核心功能依赖**
```bash
pip install -r requirements.txt
```

### 启动应用

1. **使用启动脚本（推荐）**
```bash
python start_web_app.py
```

2. **直接启动**
```bash
python web_app.py
```

3. **访问应用**
   - 打开浏览器访问: http://localhost:5000
   - 或访问局域网地址: http://[your-ip]:5000

## 📖 使用指南

### 1. 文件上传
- 点击"开始上传"或拖拽文件到上传区域
- 支持批量选择多个文件
- 自动过滤不支持的格式
- 显示文件大小和上传状态

### 2. 内容预览
- 上传完成后点击"预览文件"
- 切换标签页查看不同文件
- 验证文本提取质量
- 确认内容完整性

### 3. 配置参数
- **思考语言**: AI分析过程使用的语言
- **输出语言**: 最终问题答案的语言
- **问题数量**: 每篇论文生成的问题数量

### 4. 开始处理
- 点击"开始处理"启动任务
- 实时查看处理进度
- 自动跳转到任务管理页面

### 5. 结果下载
- **Alpaca数据**: 用于模型训练的标准格式
- **处理报告**: 包含统计信息和质量分析
- **错误日志**: 处理过程中的异常信息（如有）

## 🏗️ 架构设计

### 技术栈
- **后端**: Flask + Flask-SocketIO + asyncio
- **前端**: Bootstrap 5 + JavaScript + Socket.IO
- **文件处理**: PyPDF2, python-docx, python-rtf
- **异步处理**: 多线程 + 事件循环

### 目录结构
```
web/
├── templates/          # HTML模板
│   ├── base.html      # 基础模板
│   ├── index.html     # 首页
│   ├── upload.html    # 上传页面
│   └── jobs.html      # 任务管理
├── static/            # 静态资源
│   ├── css/
│   │   └── style.css  # 样式文件
│   └── js/
│       └── main.js    # JavaScript工具
├── file_processor.py  # 文件处理器
└── progress_tracker.py # 进度跟踪器

web_integration.py     # 集成桥接模块
web_app.py            # Flask主应用
start_web_app.py      # 启动脚本
web_requirements.txt  # Web依赖
```

### 核心模块

#### WebIntegration 
- 任务创建和管理
- 与PBMC生成器集成
- 异步处理协调
- 文件和结果管理

#### WebFileProcessor
- 多格式文件解析
- 文本内容提取
- 格式兼容性检查
- 错误处理和恢复

#### ProgressTracker
- 实时状态跟踪
- WebSocket通信
- 进度计算和展示
- 错误状态管理

## 🔧 配置说明

### 环境变量
可通过环境变量覆盖默认配置:

```bash
# Web服务配置
export FLASK_HOST=0.0.0.0
export FLASK_PORT=5000
export FLASK_DEBUG=False

# 文件大小限制
export MAX_CONTENT_LENGTH=104857600  # 100MB

# 处理参数
export DEFAULT_QUESTIONS_PER_PAPER=35
export DEFAULT_THINK_LANG=zh
export DEFAULT_OUTPUT_LANG=zh
```

### 存储目录
应用会自动创建以下目录:
- `web_temp/` - 临时文件和任务数据
- `web_output/` - 处理结果和输出文件
- `web_uploads/` - 上传文件缓存

## 📊 API接口

### 文件上传
```http
POST /upload
Content-Type: multipart/form-data

files: 文件列表
```

### 任务状态查询
```http
GET /jobs/{job_id}
```

### 文件预览
```http
GET /jobs/{job_id}/preview/{file_index}
```

### 开始处理
```http
POST /jobs/{job_id}/process
Content-Type: application/json

{
  "think_lang": "zh",
  "output_lang": "zh", 
  "questions_per_paper": 35
}
```

### 文件下载
```http
GET /download/{job_id}/{file_type}

file_type: alpaca | summary | errors
```

## 🛠️ 故障排除

### 常见问题

1. **启动失败**
   - 检查Python版本 (>=3.8)
   - 确认依赖包已安装
   - 验证端口5000是否被占用

2. **文件上传失败**
   - 确认文件格式受支持
   - 检查文件大小 (<100MB)
   - 验证网络连接稳定

3. **处理失败**
   - 查看错误日志
   - 确认.env配置正确
   - 检查API密钥有效性

4. **预览显示异常**
   - 检查文件编码格式
   - 确认文件未损坏
   - 验证格式转换正常

### 日志查看
```bash
# Web应用日志
tail -f logs/web_app.log

# 处理任务日志  
tail -f logs/processing.log
```

## 🔄 与核心系统集成

Web应用通过`web_integration.py`与现有PBMC问题生成器集成:

1. **配置兼容** - 共享.env配置文件
2. **模块复用** - 使用现有的文件处理、问题生成逻辑
3. **结果格式** - 保持与CLI版本输出一致
4. **错误处理** - 统一的异常处理机制

## 📈 性能优化

- **异步处理** - 避免阻塞用户界面
- **进度反馈** - 实时显示处理状态
- **资源管理** - 自动清理临时文件
- **错误恢复** - 处理异常情况
- **缓存机制** - 避免重复文件处理

## 🤝 贡献指南

1. Fork 项目
2. 创建特性分支
3. 提交更改
4. 推送到分支
5. 创建Pull Request

## 📄 许可证

本项目采用 MIT 许可证 - 详见 [LICENSE](LICENSE) 文件

## 🆘 技术支持

如有问题或建议，请:
1. 查看[故障排除](#-故障排除)章节
2. 检查现有[Issues](../../issues)
3. 创建新的Issue描述问题
4. 联系开发团队获取支持

---

**PBMC Question Generator Web Application** - 让AI驱动的医学文献分析更简单、更高效！