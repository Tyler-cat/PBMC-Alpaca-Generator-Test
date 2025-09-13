#!/bin/bash
# PBMC医学论文训练数据生成器 - Web应用启动脚本 (Linux/Mac)

set -e  # 遇到错误时停止执行

# 颜色定义
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# 项目目录
PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$PROJECT_DIR"

echo
echo "========================================================"
echo "      🧬 PBMC医学论文训练数据生成器 - Web应用启动器"
echo "========================================================"
echo

# 检查Python
if ! command -v python3 &> /dev/null; then
    echo -e "${RED}❌ 错误: 未找到Python3，请先安装Python 3.8+${NC}"
    echo "   Ubuntu/Debian: sudo apt install python3 python3-pip python3-venv"
    echo "   CentOS/RHEL: sudo yum install python3 python3-pip"
    echo "   macOS: brew install python3"
    exit 1
fi

echo -e "${GREEN}✅ Python版本信息:${NC}"
python3 --version

# 检查虚拟环境
if [ ! -d "venv" ]; then
    echo
    echo -e "${YELLOW}📦 虚拟环境不存在，正在创建...${NC}"
    python3 -m venv venv
    if [ $? -ne 0 ]; then
        echo -e "${RED}❌ 创建虚拟环境失败${NC}"
        exit 1
    fi
    echo -e "${GREEN}✅ 虚拟环境创建成功${NC}"
fi

# 激活虚拟环境
echo
echo -e "${BLUE}🔄 激活虚拟环境...${NC}"
source venv/bin/activate
if [ $? -ne 0 ]; then
    echo -e "${RED}❌ 激活虚拟环境失败${NC}"
    exit 1
fi

echo -e "${GREEN}✅ 虚拟环境已激活: $VIRTUAL_ENV${NC}"

# 升级pip
echo
echo -e "${BLUE}📈 升级pip...${NC}"
python -m pip install --upgrade pip --quiet

# 检查并创建web_requirements.txt
if [ ! -f "web_requirements.txt" ]; then
    echo -e "${YELLOW}📝 创建web_requirements.txt文件...${NC}"
    cat > web_requirements.txt << EOF
flask==2.3.3
flask-socketio==5.3.6
flask-cors==4.0.0
werkzeug==2.3.7
python-socketio==5.9.0
eventlet==0.33.3
PyPDF2==3.0.1
python-docx==0.8.11
striprtf==0.0.26
markupsafe==2.1.3
EOF
    echo -e "${GREEN}✅ web_requirements.txt已创建${NC}"
fi

# 安装Web依赖
echo
echo -e "${BLUE}📦 安装Web应用依赖...${NC}"
pip install -r web_requirements.txt --quiet
if [ $? -ne 0 ]; then
    echo -e "${YELLOW}⚠️  使用国内镜像重试...${NC}"
    pip install -r web_requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple --quiet
    if [ $? -ne 0 ]; then
        echo -e "${RED}❌ 依赖安装失败，请检查网络连接${NC}"
        exit 1
    fi
fi
echo -e "${GREEN}✅ Web应用依赖安装完成${NC}"

# 检查核心依赖
if [ -f "requirements.txt" ]; then
    echo
    echo -e "${BLUE}📦 检查核心应用依赖...${NC}"
    pip install -r requirements.txt --quiet
    if [ $? -ne 0 ]; then
        echo -e "${YELLOW}⚠️  核心依赖安装失败，Web应用将以模拟模式运行${NC}"
    else
        echo -e "${GREEN}✅ 核心应用依赖安装完成${NC}"
    fi
fi

# 创建必要目录
echo
echo -e "${BLUE}📁 创建必要目录...${NC}"
mkdir -p web_temp web_output web_uploads logs
echo -e "${GREEN}✅ 目录创建完成${NC}"

# 检查环境配置
echo
echo -e "${BLUE}⚙️  检查环境配置...${NC}"
if [ ! -f ".env" ]; then
    if [ -f ".env.example" ]; then
        echo -e "${YELLOW}📝 复制环境配置模板...${NC}"
        cp .env.example .env
        echo -e "${GREEN}✅ .env文件已创建，请根据需要修改API配置${NC}"
    else
        echo -e "${YELLOW}⚠️  未找到.env配置文件，Web应用将使用默认配置${NC}"
    fi
else
    echo -e "${GREEN}✅ 环境配置文件存在${NC}"
fi

# 启动Web应用
echo
echo "========================================================"
echo "                   🚀 启动Web应用"
echo "========================================================"
echo
echo -e "${BLUE}📍 访问地址: http://localhost:5000${NC}"
echo -e "${BLUE}📍 局域网地址: http://$(hostname).local:5000${NC}"
echo
echo -e "${YELLOW}💡 使用说明:${NC}"
echo "   1. 打开浏览器访问上述地址"
echo "   2. 上传论文文件（支持PDF、DOCX、TXT等格式）"
echo "   3. 配置生成参数并开始处理"
echo "   4. 下载生成的Alpaca训练数据"
echo
echo -e "${RED}🛑 按 Ctrl+C 停止服务器${NC}"
echo "========================================================"

# 设置退出处理
cleanup() {
    echo
    echo -e "${YELLOW}🔄 Web应用已停止${NC}"
    echo
    
    # 询问是否保持虚拟环境激活
    read -p "是否保持虚拟环境激活？(y/N): " keep_env
    if [[ $keep_env =~ ^[Yy]$ ]]; then
        echo
        echo -e "${GREEN}✅ 虚拟环境保持激活状态${NC}"
        echo -e "${YELLOW}💡 手动停用: deactivate${NC}"
        echo -e "${YELLOW}💡 重新启动: python web_app.py${NC}"
        exec $SHELL
    else
        echo
        echo -e "${YELLOW}🔄 停用虚拟环境...${NC}"
        deactivate
        echo -e "${GREEN}✅ 已停用虚拟环境${NC}"
    fi
    
    echo
    echo -e "${BLUE}👋 感谢使用PBMC医学论文训练数据生成器！${NC}"
    exit 0
}

trap cleanup SIGINT

# 启动应用
python web_app.py