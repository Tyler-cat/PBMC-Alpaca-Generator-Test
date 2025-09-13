#!/bin/bash
# =============================================================================
# PBMC医学论文训练数据生成器 - 一键启动脚本 (Linux/Mac版本)
# =============================================================================

set -e  # 遇到错误时停止执行

# 颜色定义
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
PURPLE='\033[0;35m'
CYAN='\033[0;36m'
NC='\033[0m' # No Color

# 显示标题
echo -e "${BLUE}🧬 PBMC医学论文训练数据生成器${NC}"
echo "============================================="
echo "📅 启动时间: $(date)"
echo "📁 工作目录: $(pwd)"
echo

# 检查Python环境
echo -e "${CYAN}🔍 检查Python环境...${NC}"
if ! command -v python3 &> /dev/null; then
    echo -e "${RED}❌ 未找到Python3，请先安装Python 3.8+${NC}"
    echo "📥 Ubuntu/Debian: sudo apt install python3 python3-pip python3-venv"
    echo "📥 CentOS/RHEL: sudo yum install python3 python3-pip"
    echo "📥 macOS: brew install python3"
    exit 1
fi

PYTHON_VERSION=$(python3 --version 2>&1 | cut -d' ' -f2)
echo -e "${GREEN}✅ Python版本: $PYTHON_VERSION${NC}"

# 检查pip
if ! python3 -m pip --version &> /dev/null; then
    echo -e "${RED}❌ pip不可用，请检查Python安装${NC}"
    exit 1
fi

# 虚拟环境设置
VENV_DIR="venv"
VENV_PYTHON="$VENV_DIR/bin/python"
VENV_PIP="$VENV_DIR/bin/pip"

# 检查或创建虚拟环境
echo
echo -e "${CYAN}🔧 检查虚拟环境...${NC}"
if [ ! -d "$VENV_DIR" ]; then
    echo -e "${YELLOW}📦 创建虚拟环境: $VENV_DIR${NC}"
    python3 -m venv "$VENV_DIR"
    if [ $? -ne 0 ]; then
        echo -e "${RED}❌ 创建虚拟环境失败${NC}"
        exit 1
    fi
    echo -e "${GREEN}✅ 虚拟环境创建完成${NC}"
else
    echo -e "${GREEN}✅ 虚拟环境已存在: $VENV_DIR${NC}"
fi

# 激活虚拟环境
echo -e "${CYAN}🔄 激活虚拟环境...${NC}"
source "$VENV_DIR/bin/activate"

# 升级pip
echo -e "${CYAN}📥 升级pip...${NC}"
"$VENV_PIP" install --upgrade pip > /dev/null 2>&1

# 检查和安装核心依赖
echo
echo -e "${CYAN}📦 检查依赖包...${NC}"

# 检查主要依赖
if ! "$VENV_PYTHON" -c "import aiohttp, pydantic, loguru, tenacity, rich, click" > /dev/null 2>&1; then
    echo -e "${YELLOW}📥 安装核心依赖...${NC}"
    "$VENV_PIP" install -r requirements.txt
    if [ $? -ne 0 ]; then
        echo -e "${RED}❌ 核心依赖安装失败${NC}"
        echo "💡 请检查网络连接或手动安装: pip install -r requirements.txt"
        exit 1
    fi
    echo -e "${GREEN}✅ 核心依赖安装完成${NC}"
else
    echo -e "${GREEN}✅ 核心依赖已安装${NC}"
fi

# 检查Web依赖
WEB_AVAILABLE=1
if ! "$VENV_PYTHON" -c "import flask, flask_socketio, flask_cors" > /dev/null 2>&1; then
    echo -e "${YELLOW}📥 安装Web依赖...${NC}"
    if "$VENV_PIP" install -r web_requirements.txt > /dev/null 2>&1; then
        echo -e "${GREEN}✅ Web依赖安装完成${NC}"
    else
        echo -e "${YELLOW}⚠️  Web依赖安装失败，但核心功能仍可用${NC}"
        echo "💡 手动安装Web依赖: pip install -r web_requirements.txt"
        WEB_AVAILABLE=0
    fi
else
    echo -e "${GREEN}✅ Web依赖已安装${NC}"
fi

# 创建必要目录
echo
echo -e "${CYAN}📁 创建必要目录...${NC}"
mkdir -p papers questions output logs web_temp web_output web_uploads TRANING_DATA
echo -e "${GREEN}✅ 目录创建完成${NC}"

# 检查配置文件
echo
echo -e "${CYAN}⚙️  检查配置文件...${NC}"
if [ ! -f ".env" ]; then
    if [ -f ".env.example" ]; then
        echo -e "${YELLOW}📋 复制配置文件模板...${NC}"
        cp ".env.example" ".env"
        echo -e "${YELLOW}⚠️  请编辑 .env 文件并配置你的API密钥${NC}"
        echo "🔑 需要配置的API密钥:"
        echo "   - OPENROUTER_API_KEY (推荐)"
        echo "   - SILICONFLOW_API_KEY (国内)"
        echo "   - GEMINI_API_KEY (Google)"
    else
        echo -e "${RED}❌ 未找到 .env.example 模板文件${NC}"
    fi
else
    echo -e "${GREEN}✅ 配置文件存在: .env${NC}"
fi

# 显示启动选项
show_menu() {
    echo
    echo -e "${BLUE}🚀 选择启动方式:${NC}"
    echo "============================================="
    echo "[1] Web界面 (推荐) - http://localhost:5000"
    echo "[2] 命令行模式 - 直接处理papers目录"
    echo "[3] 完整流水线 - 生成问题+Alpaca格式"
    echo "[4] 演示改进功能"
    echo "[5] 配置验证"
    echo "[0] 退出"
    echo "============================================="
}

# 主菜单循环
while true; do
    show_menu
    read -p "请选择 [1-5, 0退出]: " CHOICE
    
    case $CHOICE in
        1)
            echo
            echo -e "${CYAN}🌐 启动Web界面...${NC}"
            if [ $WEB_AVAILABLE -eq 0 ]; then
                echo -e "${RED}❌ Web依赖未安装，无法启动Web界面${NC}"
                echo "💡 请运行: pip install -r web_requirements.txt"
                read -p "按回车键继续..."
                continue
            fi
            
            echo -e "${GREEN}📍 访问地址: http://localhost:5000${NC}"
            echo -e "${YELLOW}🛑 按 Ctrl+C 停止服务器${NC}"
            echo "💡 如果出现端口冲突，请检查5000端口是否被占用"
            echo
            
            "$VENV_PYTHON" start_web_app.py
            ;;
        2)
            echo
            echo -e "${CYAN}💻 启动命令行模式...${NC}"
            echo "📂 将处理 papers/ 目录中的所有 .txt 文件"
            echo "📤 输出将保存到 questions/ 目录"
            echo
            
            if ! ls papers/*.txt > /dev/null 2>&1; then
                echo -e "${YELLOW}⚠️  papers/ 目录中没有找到 .txt 文件${NC}"
                echo "📝 请将论文文本文件放入 papers/ 目录后重试"
                read -p "按回车键继续..."
                continue
            fi
            
            echo -e "${CYAN}🔄 开始处理...${NC}"
            "$VENV_PYTHON" -m src.main -i ./papers -o ./questions -v
            echo
            echo -e "${GREEN}✅ 处理完成！查看 questions/ 目录获取结果${NC}"
            read -p "按回车键继续..."
            ;;
        3)
            echo
            echo -e "${CYAN}🔄 启动完整流水线...${NC}"
            echo "📋 将执行: 扫描论文 → 生成问题 → 转换Alpaca格式"
            echo
            
            if ! ls papers/*.txt > /dev/null 2>&1; then
                echo -e "${YELLOW}⚠️  papers/ 目录中没有找到 .txt 文件${NC}"
                echo "📝 请将论文文本文件放入 papers/ 目录后重试"
                read -p "按回车键继续..."
                continue
            fi
            
            echo -e "${CYAN}🚀 执行流水线 (中文输出)...${NC}"
            "$VENV_PYTHON" tools/pipeline.py --force --think-lang zh --output-lang zh --tail 3
            echo
            echo -e "${GREEN}✅ 流水线执行完成！查看 TRANING_DATA/ 目录获取结果${NC}"
            read -p "按回车键继续..."
            ;;
        4)
            echo
            echo -e "${CYAN}🧪 演示改进功能...${NC}"
            "$VENV_PYTHON" demo_improvements.py
            echo
            read -p "按回车键继续..."
            ;;
        5)
            echo
            echo -e "${CYAN}🔍 验证系统配置...${NC}"
            "$VENV_PYTHON" debug_config_loading.py
            echo
            echo -e "${CYAN}🧪 运行系统测试...${NC}"
            "$VENV_PYTHON" test_improvements.py
            echo
            read -p "按回车键继续..."
            ;;
        0)
            echo
            echo -e "${GREEN}👋 感谢使用PBMC医学论文训练数据生成器！${NC}"
            echo "📧 问题反馈: https://github.com/your-repo/issues"
            sleep 1
            exit 0
            ;;
        *)
            echo -e "${RED}❌ 无效选择，请重新输入${NC}"
            ;;
    esac
done