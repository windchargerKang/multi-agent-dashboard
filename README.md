# 多 Agent 协作控制台

一个基于 FastAPI 和 WebSocket 的多智能体协作可视化控制台，支持实时任务监控、协作流程可视化和 Agent 状态追踪。

<img width="4624" height="2544" alt="4f1aaf54-eff5-479b-9f8b-78d85dc44d1d" src="https://github.com/user-attachments/assets/7e2eb894-3de9-4c4c-93a2-010c1cdb39f0" />



## 🚀 功能特性

- ✅ **任务管理** - 创建、查看和管理多 Agent 协作任务
- ✅ **实时协作流程** - 可视化展示 CEO、项目经理、产品设计、开发工程师、测试工程师的协作流程
- ✅ **Agent 状态监控** - 实时显示各个 Agent 的工作状态、进度和日志
- ✅ **WebSocket 实时推送** - 毫秒级实时更新 Agent 状态和日志
- ✅ **任务历史** - 查看历史任务记录和统计信息

## 📋 系统要求

- Python 3.8+
- macOS / Linux / Windows

## 🛠️ 安装步骤

### 方式一：使用部署脚本（推荐）

```bash
# 1. 解压软件包
unzip multi-agent-dashboard.zip -d multi-agent-dashboard
cd multi-agent-dashboard

# 2. 运行部署脚本
chmod +x deploy.sh
./deploy.sh

# 3. 访问控制台
# 打开浏览器访问 http://localhost:8083
```

### 方式二：手动安装

```bash
# 1. 创建虚拟环境
python3 -m venv venv
source venv/bin/activate  # macOS/Linux
# 或
venv\Scripts\activate     # Windows

# 2. 安装依赖
pip install fastapi uvicorn websockets

# 3. 启动服务器
python server_simple.py

# 4. 访问控制台
# 打开浏览器访问 http://localhost:8083
```

## 📁 项目结构

```
multi-agent-dashboard/
├── README.md              # 项目说明
├── deploy.sh              # 一键部署脚本
├── requirements.txt       # Python 依赖
├── server_simple.py       # 后端服务
├── task_db.py            # 数据库模块
├── bigscreen_v4.html      # 前端控制台
└── tasks.db              # SQLite 数据库（运行时生成）
```

## 🎮 使用说明

### 创建任务

1. 打开浏览器访问 `http://localhost:8083`
2. 在左侧"创建任务"区域输入任务描述
3. 点击"下发任务"按钮
4. 系统会自动创建任务并启动多 Agent 协作

### 切换任务

1. 在顶部 header 的任务 ID 框中输入任务 ID
2. 点击"切换"按钮
3. 查看该任务的协作流程、Agent 状态和日志

### 查看任务历史

1. 在左侧"任务历史"区域查看所有任务
2. 点击任意任务查看详情
3. 可以使用状态过滤（全部/运行中/已完成/失败）

## 🔧 配置说明

### 端口配置

- **HTTP API**: `8083`
- **WebSocket**: `8083`

如需修改端口，编辑 `server_simple.py` 文件：

```python
API_HOST = "0.0.0.0"
API_PORT = 8083  # 修改此处
```

### 数据库

数据库文件 `tasks.db` 会自动在运行目录创建，使用 SQLite 存储：
- 任务信息
- 任务日志
- 工作流节点

## 📊 API 接口

| 接口 | 方法 | 说明 |
|------|------|------|
| `/` | GET | 控制台页面 |
| `/api/task/create` | POST | 创建任务 |
| `/api/tasks` | GET | 获取任务列表 |
| `/api/tasks/history` | GET | 获取任务历史 |
| `/api/tasks/stats` | GET | 获取任务统计 |
| `/api/task/{id}/detail` | GET | 获取任务详情 |
| `/api/task/{id}/logs` | GET | 获取任务日志 |
| `/api/tasks/workflow/{id}` | GET | 获取工作流 |
| `/ws/task/{id}` | WS | WebSocket 实时推送 |

## 🐛 常见问题

### WebSocket 连接失败

检查服务器是否正常运行：
```bash
ps aux | grep "server_simple.py"
```

### 端口被占用

修改端口号或停止占用端口的进程：
```bash
lsof -i :8083
kill <PID>
```

### 数据库错误

删除数据库文件重新创建：
```bash
rm tasks.db
python server_simple.py
```

## 📝 版本历史

### v4.0 (2026-03-20)
- ✅ 完整的多 Agent 协作流程
- ✅ 实时 WebSocket 推送
- ✅ 协作流程可视化
- ✅ Agent 状态监控
- ✅ 任务历史和管理
- ✅ 数据统计模块

## 📄 许可证

MIT License

## 🤝 技术支持

如有问题，请提交 Issue 或联系开发者。
