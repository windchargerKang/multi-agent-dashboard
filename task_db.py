#!/usr/bin/env python3
"""
任务状态数据库 - 使用 SQLite 存储任务进度和状态
"""
import sqlite3
import time
from datetime import datetime
from pathlib import Path

DB_PATH = Path(__file__).parent / "tasks.db"

def init_db():
    """初始化数据库"""
    init_workflow_table()
    init_logs_table()
    
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS tasks (
            task_id TEXT PRIMARY KEY,
            message TEXT,
            description TEXT,
            status TEXT DEFAULT 'pending',
            progress INTEGER DEFAULT 0,
            start_time REAL,
            end_time REAL,
            created_at REAL,
            updated_at REAL
        )
    """)
    conn.commit()
    conn.close()

def create_task(task_id, message, description):
    """创建新任务"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    now = time.time()
    cursor.execute("""
        INSERT INTO tasks (task_id, message, description, status, progress, start_time, end_time, created_at, updated_at)
        VALUES (?, ?, ?, 'running', 0, ?, NULL, ?, ?)
    """, (task_id, message, description, now, now, now))
    conn.commit()
    conn.close()

def update_task_status(task_id, status, progress=None):
    """更新任务状态"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    now = time.time()
    if progress is not None:
        cursor.execute("""
            UPDATE tasks SET status = ?, progress = ?, updated_at = ?, 
            end_time = CASE WHEN ? IN ('completed', 'failed') THEN ? ELSE end_time END
            WHERE task_id = ?
        """, (status, progress, now, status, now, task_id))
    else:
        cursor.execute("""
            UPDATE tasks SET status = ?, updated_at = ?,
            end_time = CASE WHEN ? IN ('completed', 'failed') THEN ? ELSE end_time END
            WHERE task_id = ?
        """, (status, now, status, now, task_id))
    conn.commit()
    conn.close()

def update_task_progress(task_id, progress):
    """更新任务进度"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("UPDATE tasks SET progress = ?, updated_at = ? WHERE task_id = ?", 
                  (progress, time.time(), task_id))
    conn.commit()
    conn.close()

def get_task(task_id):
    """获取任务信息"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM tasks WHERE task_id = ?", (task_id,))
    row = cursor.fetchone()
    conn.close()
    if row:
        return {
            "task_id": row[0],
            "message": row[1],
            "description": row[2],
            "status": row[3],
            "progress": row[4],
            "start_time": row[5],
            "end_time": row[6],
            "created_at": row[7],
            "updated_at": row[8]
        }
    return None

def get_all_tasks():
    """获取所有任务"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM tasks ORDER BY created_at DESC")
    rows = cursor.fetchall()
    conn.close()
    return [
        {
            "task_id": row[0],
            "message": row[1],
            "description": row[2],
            "status": row[3],
            "progress": row[4],
            "start_time": row[5],
            "end_time": row[6],
            "created_at": row[7],
            "updated_at": row[8]
        }
        for row in rows
    ]

def get_running_time(task_id):
    """获取任务运行时长（秒）"""
    task = get_task(task_id)
    if not task:
        return 0
    if task["end_time"]:
        return int(task["end_time"] - task["start_time"])
    if task["start_time"]:
        return int(time.time() - task["start_time"])
    return 0

# ==================== Workflow 表 ====================

def init_workflow_table():
    """初始化 workflow 表"""
    conn = sqlite3.connect(DB_PATH)
    try:
        cursor = conn.cursor()
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS workflow_nodes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                task_id TEXT NOT NULL,
                agent_id TEXT NOT NULL,
                agent_name TEXT NOT NULL,
                action TEXT NOT NULL,
                status TEXT,
                progress INTEGER,
                timestamp TEXT NOT NULL,
                FOREIGN KEY (task_id) REFERENCES tasks (task_id)
            )
        ''')
        conn.commit()
    except Exception as e:
        print(f"⚠️ workflow 表创建失败：{e}")
    finally:
        conn.close()

def add_workflow_node(task_id, agent_id, agent_name, action, status=None, progress=0, timestamp=None):
    """添加 workflow 节点"""
    if timestamp is None:
        timestamp = datetime.now().isoformat()
    
    conn = sqlite3.connect(DB_PATH)
    try:
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO workflow_nodes (task_id, agent_id, agent_name, action, status, progress, timestamp)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', (task_id, agent_id, agent_name, action, status, progress, timestamp))
        conn.commit()
    except Exception as e:
        print(f"⚠️ 添加 workflow 节点失败：{e}")
    finally:
        conn.close()

def get_workflow_nodes(task_id):
    """获取任务的 workflow 节点"""
    conn = sqlite3.connect(DB_PATH)
    try:
        cursor = conn.cursor()
        cursor.execute('''
            SELECT agent_id, agent_name, action, status, progress, timestamp
            FROM workflow_nodes
            WHERE task_id = ?
            ORDER BY timestamp ASC
        ''', (task_id,))
        rows = cursor.fetchall()
        return [
            {
                "agentId": row[0],
                "agentName": row[1],
                "action": row[2],
                "status": row[3],
                "progress": row[4],
                "timestamp": row[5]
            }
            for row in rows
        ]
    except Exception as e:
        print(f"⚠️ 获取 workflow 节点失败：{e}")
        return []
    finally:
        conn.close()

# ==================== Task Logs 表 ====================

def init_logs_table():
    """初始化 task_logs 表"""
    conn = sqlite3.connect(DB_PATH)
    try:
        cursor = conn.cursor()
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS task_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                task_id TEXT NOT NULL,
                agent_id TEXT NOT NULL,
                agent_name TEXT NOT NULL,
                content TEXT NOT NULL,
                output TEXT,
                level TEXT DEFAULT 'info',
                timestamp TEXT NOT NULL,
                FOREIGN KEY (task_id) REFERENCES tasks (task_id)
            )
        ''')
        conn.commit()
    except Exception as e:
        print(f"⚠️ task_logs 表创建失败：{e}")
    finally:
        conn.close()

def add_task_log(task_id, agent_id, agent_name, content, output="", level="info", timestamp=None):
    """添加任务日志"""
    if timestamp is None:
        timestamp = datetime.now().isoformat()
    
    conn = sqlite3.connect(DB_PATH)
    try:
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO task_logs (task_id, agent_id, agent_name, content, output, level, timestamp)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', (task_id, agent_id, agent_name, content, output, level, timestamp))
        conn.commit()
    except Exception as e:
        print(f"⚠️ 添加任务日志失败：{e}")
    finally:
        conn.close()

def get_task_logs(task_id, limit=100):
    """获取任务日志"""
    conn = sqlite3.connect(DB_PATH)
    try:
        cursor = conn.cursor()
        cursor.execute('''
            SELECT agent_id, agent_name, content, output, level, timestamp
            FROM task_logs
            WHERE task_id = ?
            ORDER BY timestamp DESC
            LIMIT ?
        ''', (task_id, limit))
        rows = cursor.fetchall()
        return [
            {
                "agentId": row[0],
                "agentName": row[1],
                "content": row[2],
                "output": row[3],
                "level": row[4],
                "timestamp": row[5]
            }
            for row in reversed(rows)  # 按时间正序返回
        ]
    except Exception as e:
        print(f"⚠️ 获取任务日志失败：{e}")
        return []
    finally:
        conn.close()

def add_indexes():
    """添加数据库索引"""
    conn = sqlite3.connect(DB_PATH)
    try:
        cursor = conn.cursor()
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_workflow_task_id ON workflow_nodes(task_id)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_logs_task_id ON task_logs(task_id)")
        conn.commit()
        print("✓ 数据库索引添加成功")
    except Exception as e:
        print(f"⚠️ 添加索引失败：{e}")
    finally:
        conn.close()

if __name__ == "__main__":
    init_db()
    add_indexes()
    print("数据库初始化成功")
