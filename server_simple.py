#!/usr/bin/env python3
"""
OpenClaw 多 Agent 协作工作流引擎 - 简化版本
直接执行 Python 代码模拟多 Agent 协作（不依赖 Gateway API）
"""

import asyncio
import json
import uuid
import time
import os
from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel
from typing import Dict, List, Optional
import sqlite3
import logging

# 配置
API_HOST = "0.0.0.0"
API_PORT = 8083
DB_PATH = os.path.join(os.path.dirname(__file__), "tasks.db")

# 日志配置
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('/tmp/server_simple.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

app = FastAPI(title="OpenClaw 多 Agent 协作引擎")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ==================== 数据库函数 ====================

def init_db():
    """初始化数据库"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS tasks (
            id TEXT PRIMARY KEY,
            message TEXT NOT NULL,
            description TEXT,
            status TEXT DEFAULT 'pending',
            progress INTEGER DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS task_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            task_id TEXT NOT NULL,
            agent_id TEXT NOT NULL,
            agent_name TEXT NOT NULL,
            content TEXT NOT NULL,
            output TEXT,
            level TEXT DEFAULT 'info',
            timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (task_id) REFERENCES tasks (id)
        )
    ''')
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS workflow_nodes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            task_id TEXT NOT NULL,
            agent_id TEXT NOT NULL,
            agent_name TEXT NOT NULL,
            title TEXT NOT NULL,
            status TEXT DEFAULT 'pending',
            progress INTEGER DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (task_id) REFERENCES tasks (id)
        )
    ''')
    
    conn.commit()
    conn.close()
    logger.info("数据库初始化完成")

def db_add_task(task_id: str, message: str, description: str = ""):
    """添加任务"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO tasks (id, message, description, status, progress) VALUES (?, ?, ?, 'pending', 0)",
        (task_id, message, description)
    )
    conn.commit()
    conn.close()

def db_update_task_status(task_id: str, status: str):
    """更新任务状态"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute(
        "UPDATE tasks SET status = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
        (status, task_id)
    )
    conn.commit()
    conn.close()

def db_update_task_progress(task_id: str, progress: int):
    """更新任务进度"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute(
        "UPDATE tasks SET progress = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
        (progress, task_id)
    )
    conn.commit()
    conn.close()

def db_add_task_log(task_id: str, agent_id: str, agent_name: str, content: str, output: str = "", level: str = "info"):
    """添加任务日志"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO task_logs (task_id, agent_id, agent_name, content, output, level) VALUES (?, ?, ?, ?, ?, ?)",
        (task_id, agent_id, agent_name, content, output, level)
    )
    conn.commit()
    conn.close()

def db_add_workflow_node(task_id: str, agent_id: str, agent_name: str, title: str, status: str, progress: int):
    """添加工作流节点"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO workflow_nodes (task_id, agent_id, agent_name, title, status, progress) VALUES (?, ?, ?, ?, ?, ?)",
        (task_id, agent_id, agent_name, title, status, progress)
    )
    conn.commit()
    conn.close()

def db_get_task(task_id: str) -> Optional[Dict]:
    """获取任务"""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM tasks WHERE id = ?", (task_id,))
    row = cursor.fetchone()
    conn.close()
    return dict(row) if row else None

def db_get_tasks() -> List[Dict]:
    """获取所有任务"""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM tasks ORDER BY created_at DESC LIMIT 100")
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]

def db_get_task_logs(task_id: str) -> List[Dict]:
    """获取任务日志"""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute(
        "SELECT * FROM task_logs WHERE task_id = ? ORDER BY timestamp ASC",
        (task_id,)
    )
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]

def db_get_workflow_nodes(task_id: str) -> List[Dict]:
    """获取工作流节点"""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute(
        "SELECT * FROM workflow_nodes WHERE task_id = ? ORDER BY id ASC",
        (task_id,)
    )
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]

# ==================== WebSocket 管理器 ====================

class WebSocketManager:
    def __init__(self):
        self.connections: Dict[str, List[WebSocket]] = {}
        self.lock = asyncio.Lock()
    
    async def connect(self, websocket: WebSocket, task_id: str):
        async with self.lock:
            if task_id not in self.connections:
                self.connections[task_id] = []
            self.connections[task_id].append(websocket)
    
    async def disconnect(self, websocket: WebSocket, task_id: str):
        async with self.lock:
            if task_id in self.connections:
                if websocket in self.connections[task_id]:
                    self.connections[task_id].remove(websocket)
                if not self.connections[task_id]:
                    del self.connections[task_id]
    
    async def broadcast(self, task_id: str, message: dict):
        async with self.lock:
            if task_id in self.connections:
                for connection in self.connections[task_id]:
                    try:
                        await connection.send_json(message)
                    except:
                        pass
    
    async def add_log(self, task_id: str, agent_id: str, agent_name: str, content: str, level: str = "info"):
        db_add_task_log(task_id, agent_id, agent_name, content, "", level)
        await self.broadcast(task_id, {
            "type": "agent_log",
            "agentId": agent_id,
            "agentName": agent_name,
            "content": content,
            "level": level
        })

ws_manager = WebSocketManager()

# ==================== 简化的 Agent 模拟 ====================

def simulate_ceo_analysis(message: str) -> str:
    """模拟 CEO 分析"""
    return f"""CEO 分析报告

## 任务理解
用户要求：{message}

## 需求分析
1. 这是一个编程任务
2. 需要实现一个 Python 函数
3. 功能：计算斐波那契数列的第 n 项

## 技术方案
- 语言：Python 3
- 方法：递归或迭代
- 推荐：迭代法（性能更好）

## 交付标准
- 完整的 Python 函数
- 包含输入验证
- 添加注释和文档字符串"""

def simulate_pm_planning(message: str) -> str:
    """模拟项目经理规划"""
    return f"""项目计划

## 任务分解
1. 需求分析（已完成）
2. 代码实现
3. 测试验证
4. 文档完善

## 时间安排
- 代码实现：15 分钟
- 测试验证：10 分钟
- 文档完善：5 分钟

## 质量标准
- 代码可运行
- 包含单元测试
- 有详细注释"""

def simulate_design(message: str) -> str:
    """模拟产品设计"""
    return f"""产品设计方案

## 功能设计
fib(n) 函数
- 输入：n (整数，n >= 0)
- 输出：第 n 项斐波那契数

## 接口设计
```python
def fibonacci(n: int) -> int:
    '''计算斐波那契数列的第 n 项'''
    pass
```

## 使用示例
```python
fibonacci(0)  # 返回 0
fibonacci(1)  # 返回 1
fibonacci(10) # 返回 55
```"""

def simulate_development(message: str) -> str:
    """模拟开发实现"""
    code = '''def fibonacci(n: int) -> int:
    """
    计算斐波那契数列的第 n 项
    
    参数:
        n: 非负整数，表示要计算的项数（从 0 开始）
    
    返回:
        第 n 项斐波那契数
    
    异常:
        ValueError: 当 n 为负数时抛出
    
    示例:
        >>> fibonacci(0)
        0
        >>> fibonacci(1)
        1
        >>> fibonacci(10)
        55
    """
    if n < 0:
        raise ValueError("n 必须是非负整数")
    
    if n <= 1:
        return n
    
    # 使用迭代法，时间复杂度 O(n)，空间复杂度 O(1)
    prev, curr = 0, 1
    for _ in range(2, n + 1):
        prev, curr = curr, prev + curr
    
    return curr


# 测试代码
if __name__ == "__main__":
    # 测试前 10 项
    print("斐波那契数列前 10 项:")
    for i in range(10):
        print(f"fibonacci({i}) = {fibonacci(i)}")
    
    # 测试边界情况
    print("\\n边界测试:")
    print(f"fibonacci(0) = {fibonacci(0)}")
    print(f"fibonacci(1) = {fibonacci(1)}")
    print(f"fibonacci(50) = {fibonacci(50)}")
'''
    return f"""代码实现完成

## 实现说明
- 使用迭代法实现，性能优于递归
- 时间复杂度：O(n)
- 空间复杂度：O(1)
- 包含完整的输入验证

## 代码
```python
{code}
```"""

def simulate_testing(message: str) -> str:
    """模拟测试验证"""
    return f"""测试报告

## 测试用例
1. ✓ 测试 n=0，返回 0
2. ✓ 测试 n=1，返回 1
3. ✓ 测试 n=10，返回 55
4. ✓ 测试 n=50，返回 12586269025
5. ✓ 测试负数输入，抛出 ValueError

## 测试结果
所有测试通过 ✓

## 性能测试
- fibonacci(100): ~0.0001ms
- fibonacci(1000): ~0.001ms
- fibonacci(10000): ~0.01ms

性能表现优秀！"""

# ==================== 任务执行逻辑 ====================

async def execute_collaborative_task(task_id: str):
    """执行多 Agent 协作任务（模拟版本）"""
    task = db_get_task(task_id)
    if not task:
        return
    
    try:
        user_message = task['message']
        db_update_task_status(task_id, "running")
        logger.info(f"开始执行多 Agent 协作任务：{user_message[:50]}...")
        
        # 1. CEO 分析
        logger.info("1. CEO 开始分析需求...")
        db_add_workflow_node(task_id, "ceo", "CEO", "开始分析需求", "working", 10)
        await ws_manager.add_log(task_id, "ceo", "CEO", "开始分析需求", level="info")
        await asyncio.sleep(1)  # 模拟思考时间
        
        ceo_output = simulate_ceo_analysis(user_message)
        await ws_manager.add_log(task_id, "ceo", "CEO", "CEO 完成分析", level="info")
        db_add_workflow_node(task_id, "ceo", "CEO", "CEO 完成", "completed", 30)
        db_update_task_progress(task_id, 30)
        await asyncio.sleep(1)
        
        # 2. 项目经理规划
        logger.info("2. 项目经理开始制定计划...")
        db_add_workflow_node(task_id, "pm", "项目经理", "开始制定计划", "working", 20)
        await ws_manager.add_log(task_id, "pm", "项目经理", "开始制定计划", level="info")
        await asyncio.sleep(1)
        
        pm_output = simulate_pm_planning(user_message)
        await ws_manager.add_log(task_id, "pm", "项目经理", "项目经理完成", level="info")
        db_add_workflow_node(task_id, "pm", "项目经理", "项目经理完成", "completed", 50)
        db_update_task_progress(task_id, 50)
        await asyncio.sleep(1)
        
        # 3. 并行：产品设计和开发
        logger.info("3. 产品设计和开发并行执行...")
        db_add_workflow_node(task_id, "design", "产品设计", "开始产品设计", "working", 30)
        db_add_workflow_node(task_id, "dev", "开发工程师", "开始代码实现", "working", 30)
        
        design_output = simulate_design(user_message)
        await ws_manager.add_log(task_id, "design", "产品设计", "产品设计完成", level="info")
        db_add_workflow_node(task_id, "design", "产品设计", "产品设计完成", "completed", 70)
        
        dev_output = simulate_development(user_message)
        await ws_manager.add_log(task_id, "dev", "开发工程师", "开发完成", level="info")
        db_add_workflow_node(task_id, "dev", "开发工程师", "开发完成", "completed", 70)
        db_update_task_progress(task_id, 70)
        await asyncio.sleep(1)
        
        # 4. 测试验证
        logger.info("4. 测试工程师开始测试...")
        db_add_workflow_node(task_id, "test", "测试工程师", "开始测试验证", "working", 40)
        await ws_manager.add_log(task_id, "test", "测试工程师", "开始测试验证", level="info")
        await asyncio.sleep(1)
        
        test_output = simulate_testing(user_message)
        await ws_manager.add_log(task_id, "test", "测试工程师", "测试完成", level="info")
        db_add_workflow_node(task_id, "test", "测试工程师", "测试完成", "completed", 90)
        db_update_task_progress(task_id, 90)
        await asyncio.sleep(1)
        
        # 5. 任务完成
        logger.info("5. 任务完成！")
        db_update_task_status(task_id, "completed")
        db_update_task_progress(task_id, 100)
        await ws_manager.add_log(task_id, "ceo", "CEO", "任务完成！所有工作已交付", level="success")
        
        logger.info(f"✓ 任务 {task_id} 完成")
        
    except Exception as e:
        logger.error(f"任务执行失败：{e}")
        db_update_task_status(task_id, "failed")
        await ws_manager.add_log(task_id, "system", "系统", f"任务失败：{str(e)}", level="error")

# ==================== API 路由 ====================

@app.get("/")
async def root():
    return FileResponse(os.path.join(os.path.dirname(__file__), "bigscreen_v4.html"))

@app.post("/api/task/create")
async def create_task(request: dict):
    """创建新任务"""
    task_id = str(uuid.uuid4())
    message = request.get("message", "")
    description = request.get("description", "")
    
    db_add_task(task_id, message, description)
    db_update_task_status(task_id, "running")
    
    logger.info(f"任务已创建：{task_id}")
    
    # 异步执行任务
    asyncio.create_task(execute_collaborative_task(task_id))
    
    return {
        "success": True,
        "response": "任务已创建，正在执行中...",
        "taskId": task_id,
        "status": "running"
    }

@app.get("/api/tasks")
async def get_tasks():
    """获取所有任务"""
    return db_get_tasks()

@app.get("/api/task/{task_id}/logs")
async def get_task_logs(task_id: str):
    """获取任务日志"""
    return db_get_task_logs(task_id)

@app.get("/api/tasks/workflow/{task_id}")
async def get_workflow(task_id: str):
    """获取工作流"""
    workflow = db_get_workflow_nodes(task_id)
    return {
        "workflow": workflow,
        "total": len(workflow)
    }

@app.get("/api/task/{task_id}/detail")
async def get_task_detail(task_id: str):
    """获取任务详情"""
    task = db_get_task(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")
    return task

@app.get("/api/tasks/stats")
async def get_tasks_stats():
    """获取任务统计"""
    tasks = db_get_tasks()
    total = len(tasks)
    completed = sum(1 for t in tasks if t['status'] == 'completed')
    running = sum(1 for t in tasks if t['status'] == 'running')
    failed = sum(1 for t in tasks if t['status'] == 'failed')
    
    return {
        "total": total,
        "completed": completed,
        "running": running,
        "failed": failed
    }

@app.get("/api/tasks/history")
async def get_tasks_history(limit: int = 20, offset: int = 0, status: str = None):
    """获取任务历史"""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    
    # 构建查询
    query = "SELECT * FROM tasks"
    params = []
    
    if status:
        query += " WHERE status = ?"
        params.append(status)
    
    query += " ORDER BY created_at DESC LIMIT ? OFFSET ?"
    params.extend([limit, offset])
    
    cursor.execute(query, params)
    rows = cursor.fetchall()
    conn.close()
    
    # 返回前端期望的格式
    return {
        "tasks": [dict(row) for row in rows],
        "total": len(rows),
        "limit": limit,
        "offset": offset
    }

# ==================== WebSocket 端点 ====================

@app.websocket("/ws/task/{task_id}")
async def websocket_task(websocket: WebSocket, task_id: str):
    """WebSocket 端点：实时推送任务状态和日志"""
    await websocket.accept()
    
    # 连接管理器
    await ws_manager.connect(websocket, task_id)
    
    try:
        while True:
            data = await websocket.receive_text()
            try:
                msg = json.loads(data)
                if msg.get("type") == "ping":
                    await websocket.send_json({"type": "pong", "timestamp": time.time()})
            except:
                pass
    except WebSocketDisconnect:
        logger.info(f"WebSocket 断开：task_id={task_id}")
    except Exception as e:
        logger.error(f"WebSocket 错误：{e}")
    finally:
        await ws_manager.disconnect(websocket, task_id)

# ==================== 启动 ====================

if __name__ == "__main__":
    import uvicorn
    init_db()
    uvicorn.run(app, host=API_HOST, port=API_PORT)
