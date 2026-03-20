#!/bin/bash

# 多 Agent 协作控制台 - 一键部署脚本
# Multi-Agent Dashboard - One-Click Deployment Script

set -e

echo "========================================"
echo "  多 Agent 协作控制台 - 部署脚本"
echo "  Multi-Agent Dashboard Deploy"
echo "========================================"
echo ""

# 检查 Python 版本
echo "🔍 检查 Python 环境..."
if ! command -v python3 &> /dev/null; then
    echo "❌ 错误：未找到 Python3，请先安装 Python 3.8+"
    exit 1
fi

PYTHON_VERSION=$(python3 -c 'import sys; print(f"{sys.version_info.major}.{sys.version_info.minor}")')
echo "✅ Python 版本：$PYTHON_VERSION"

# 检查是否已创建虚拟环境
if [ ! -d "venv" ]; then
    echo ""
    echo "📦 创建虚拟环境..."
    python3 -m venv venv
    echo "✅ 虚拟环境创建完成"
fi

# 激活虚拟环境
echo ""
echo "🔄 激活虚拟环境..."
source venv/bin/activate
echo "✅ 虚拟环境已激活"

# 安装依赖
echo ""
echo "📥 安装 Python 依赖..."
pip install --upgrade pip -q
pip install -r requirements.txt -q
echo "✅ 依赖安装完成"

# 检查文件
echo ""
echo "📁 检查项目文件..."
if [ ! -f "server_simple.py" ]; then
    echo "❌ 错误：未找到 server_simple.py"
    exit 1
fi
if [ ! -f "bigscreen_v4.html" ]; then
    echo "❌ 错误：未找到 bigscreen_v4.html"
    exit 1
fi
echo "✅ 项目文件检查通过"

# 检查端口
PORT=8083
echo ""
echo "🔌 检查端口 $PORT 是否可用..."
if lsof -i :$PORT > /dev/null 2>&1; then
    echo "⚠️  警告：端口 $PORT 已被占用"
    read -p "是否停止占用进程并继续？(y/n) " -n 1 -r
    echo
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        PIDS=$(lsof -ti :$PORT)
        kill -9 $PIDS
        echo "✅ 已停止占用进程"
    else
        echo "❌ 部署中止"
        exit 1
    fi
fi
echo "✅ 端口 $PORT 可用"

# 启动服务器
echo ""
echo "🚀 启动服务器..."
echo "💡 提示：按 Ctrl+C 停止服务器"
echo ""
echo "========================================"
echo "  🎉 部署完成！"
echo "========================================"
echo ""
echo "📊 访问控制台：http://localhost:$PORT"
echo "📝 日志文件：/tmp/server_simple.log"
echo ""

# 后台启动或前台启动
if [ "$1" == "--daemon" ]; then
    nohup python server_simple.py > /tmp/server_simple.log 2>&1 &
    sleep 2
    echo "✅ 服务器已在后台启动"
    echo "📊 访问：http://localhost:$PORT"
    echo "📝 查看日志：tail -f /tmp/server_simple.log"
else
    python server_simple.py
fi
