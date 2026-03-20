# 快速启动指南

## 🚀 一键启动（推荐）

```bash
# 1. 解压到任意目录
tar -xzf multi-agent-dashboard.tar.gz
cd multi-agent-dashboard-release

# 2. 运行部署脚本
chmod +x deploy.sh
./deploy.sh

# 3. 打开浏览器访问
# http://localhost:8083
```

## 📱 手动启动

```bash
# 1. 解压
tar -xzf multi-agent-dashboard.tar.gz
cd multi-agent-dashboard-release

# 2. 创建并激活虚拟环境
python3 -m venv venv
source venv/bin/activate

# 3. 安装依赖
pip install -r requirements.txt

# 4. 启动服务器
python server_simple.py

# 5. 打开浏览器访问
# http://localhost:8083
```

## 📋 功能说明

### 创建任务
1. 在左侧"创建任务"区域输入任务描述
2. 点击"下发任务"按钮
3. 系统自动启动多 Agent 协作

### 查看任务
- 左侧"任务历史"查看所有任务
- 顶部输入任务 ID 点击"切换"查看详情
- 中间区域显示协作流程
- 右侧显示 Agent 状态和日志

### 实时功能
- WebSocket 实时推送 Agent 状态
- 毫秒级更新日志和进度
- 自动重连机制

## 🔧 常见问题

**端口被占用？**
```bash
# 停止占用进程
lsof -i :8083
kill <PID>
```

**无法访问？**
```bash
# 检查服务器状态
ps aux | grep server_simple
# 查看日志
tail -f /tmp/server_simple.log
```

## 📞 技术支持

遇到问题请查看 README.md 或提交 Issue。
