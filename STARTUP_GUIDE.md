# 一键启动指南

## 🚀 快速启动

### Windows用户
```cmd
双击 start.bat
```

### Linux/Mac用户  
```bash
./start.sh
```

## 📋 启动选项

启动后会显示交互式菜单：

```
🚀 选择启动方式:
=============================================
[1] Web界面 (推荐) - http://localhost:5000
[2] 命令行模式 - 直接处理papers目录
[3] 完整流水线 - 生成问题+Alpaca格式
[4] 演示改进功能
[5] 配置验证
[0] 退出
=============================================
```

### 选项说明

**[1] Web界面** - 最用户友好的方式
- 可视化文件上传和预览
- 实时处理进度显示
- 支持1-500个问题数量选择
- 多语言配置界面
- 结果文件在线下载

**[2] 命令行模式** - 适合批量处理
- 自动处理papers/目录中所有.txt文件
- 输出到questions/目录
- 详细日志显示

**[3] 完整流水线** - 端到端处理
- 生成问题 + 转换为Alpaca训练格式
- 输出到TRANING_DATA/目录
- 包含错误报告和统计信息

**[4] 演示改进功能** - 查看新功能
- 展示智能<think>内容生成
- 演示1-500问题数量控制
- 验证系统改进效果

**[5] 配置验证** - 故障排除
- 检查配置文件加载
- 验证API连接
- 运行系统自检

## 🔧 自动化功能

启动脚本会自动：
- ✅ **检查Python环境** - 验证Python 3.8+和pip
- ✅ **创建虚拟环境** - 隔离项目依赖
- ✅ **安装依赖包** - 自动安装requirements.txt和web_requirements.txt
- ✅ **创建目录结构** - papers/, questions/, logs/, web_temp/等
- ✅ **配置文件初始化** - 复制.env.example到.env
- ✅ **错误处理** - 详细的错误提示和解决建议

## ⚙️ 首次使用准备

1. **配置API密钥** (必需)
   ```bash
   # 编辑 .env 文件，填入你的API密钥
   nano .env  # Linux/Mac
   notepad .env  # Windows
   ```

2. **准备论文文件** (可选)
   ```bash
   # 将.txt格式的论文放入papers目录
   mkdir papers
   # 复制你的论文文件到papers/目录
   ```

3. **双击启动**
   - Windows: 双击 `start.bat`
   - Linux/Mac: 双击 `start.sh` 或运行 `./start.sh`

## 🛠️ 故障排除

### 常见问题

**1. Python未找到**
- Windows: 从 https://python.org 下载安装Python 3.8+
- Ubuntu/Debian: `sudo apt install python3 python3-pip python3-venv`
- macOS: `brew install python3`

**2. 依赖安装失败**
- 检查网络连接
- 手动安装: `pip install -r requirements.txt`
- 使用国内源: `pip install -i https://pypi.tuna.tsinghua.edu.cn/simple -r requirements.txt`

**3. 端口5000被占用**
- Windows: `netstat -ano | findstr :5000`
- Linux/Mac: `lsof -i :5000`
- 关闭占用进程或修改web_app.py中的端口

**4. 权限问题**
- Linux/Mac: `chmod +x start.sh`
- 确保对工作目录有写入权限

## 📱 Web界面功能

启动Web界面后访问 http://localhost:5000 可以：
- 📁 上传多种格式文件（PDF, DOCX, TXT, RTF, MD等）
- 🔢 精准控制问题数量（1-500范围）
- 🌐 选择API提供商（OpenRouter/SiliconFlow/Gemini）
- 🗣️ 配置多语言输出（中文/英文/双语）
- 📊 实时查看处理进度
- 📥 一键下载生成结果

## 🎯 使用建议

- **新用户**: 推荐选择选项[1] Web界面，最直观易用
- **批量处理**: 使用选项[2] 命令行模式，效率更高
- **生产环境**: 使用选项[3] 完整流水线，获得标准化输出
- **调试问题**: 使用选项[5] 配置验证，快速诊断

---
**支持的操作系统**: Windows 10+, Ubuntu 18.04+, macOS 10.14+  
**Python要求**: Python 3.8 或更高版本