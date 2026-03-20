# 🦞 OpenClaw 多代理协同工作流配置

> 基于《OpenClaw 多代理协同工作模式配置指南》配置

## 📋 团队架构

```
                    ┌─────────────┐
                    │    CEO      │ (main)
                    │  总指挥     │
                    └──────┬──────┘
                           │ sessions_spawn
                           ↓
              ┌────────────────────────┐
              │    项目经理            │ (project-manager)
              │    任务协调            │
              └────────┬───────────────┘
                       │
         ┌─────────────┼─────────────┐
         ↓             ↓             ↓
┌─────────────┐ ┌─────────────┐ ┌─────────────┐
│ 产品设计    │ │ 开发工程师  │ │ 测试工程师  │
│(product-    │ │(software-   │ │(test-       │
│ designer)   │ │ engineer)   │ │ engineer)   │
└─────────────┘ └─────────────┘ └─────────────┘
```

## 🔧 配置要点

### 1. 代理隔离 ✅

每个代理拥有完全独立的运行环境：

| 代理 ID | 工作空间 | Agent 目录 |
|--------|----------|-----------|
| `main` | `/Users/zhuifeng/.openclaw/workspace` | `/Users/zhuifeng/.openclaw/agents/main/agent` |
| `project-manager` | `/Users/zhuifeng/.openclaw/workspace-project-manager` | `/Users/zhuifeng/agents/project-manager/agent` |
| `product-designer` | `/Users/zhuifeng/.openclaw/workspace-product-designer` | `/Users/zhuifeng/agents/product-designer/agent` |
| `software-engineer` | `/Users/zhuifeng/.openclaw/workspace-software-engineer` | `/Users/zhuifeng/agents/software-engineer/agent` |
| `test-engineer` | `/Users/zhuifeng/.openclaw/workspace-test-engineer` | `/Users/zhuifeng/agents/test-engineer/agent` |

### 2. 代理间通信 ✅

已在 `openclaw.json` 中配置：

```json
{
  "tools": {
    "agentToAgent": {
      "enabled": true,
      "allow": [
        "main",
        "project-manager",
        "product-designer",
        "software-engineer",
        "test-engineer"
      ]
    }
  }
}
```

### 3. 子代理委派权限 ✅

**CEO (main)** 可以委派给：
- `project-manager`
- `product-designer`
- `software-engineer`
- `test-engineer`

**项目经理 (project-manager)** 可以委派给：
- `software-engineer`
- `test-engineer`
- `product-designer`

## 🚀 工作流程

### 阶段 1：需求接收与规划

```
用户 → CEO → 分析需求 → sessions_spawn → 项目经理
```

CEO 收到需求后：
1. 理解用户意图
2. 拆解为可执行任务
3. 使用 `sessions_spawn` 委派给项目经理

### 阶段 2：任务细化与分配

```
项目经理 → sessions_spawn → 产品设计/开发/测试
```

项目经理收到任务后：
1. 进一步拆解为具体执行单元
2. 使用 `sessions_spawn` 为每个团队创建子任务
3. 并行委派给设计、开发、测试

### 阶段 3：并行执行

```
产品设计 ┐
开发工程师 ├─ 独立会话，并行工作
测试工程师 ┘
```

各团队在各自隔离的会话中独立工作：
- 会话隔离：`agent:<agentId>:subagent:<uuid>`
- 独立上下文：看不到其他代理的消息历史
- 独立工作空间：文件操作在各自沙箱中

### 阶段 4：结果回报

```
各团队 → 宣告步骤 → 项目经理 → 整合 → CEO → 用户
```

每个子代理完成任务后：
1. 系统运行宣告步骤（announce step）
2. 子代理总结工作成果
3. 结果自动发送回父代理的聊天频道

### 阶段 5：整合交付

项目经理收到所有团队回报后：
1. 使用 `sessions_history` 查看详细历史（如需要）
2. 整合所有交付成果
3. 进行质量检查
4. 回报给 CEO

CEO 最终整合：
1. 审查所有交付成果
2. 进行最终质量把关
3. 如需补充，使用 `sessions_send` 发送反馈
4. 生成最终完整的项目交付

## 🛠️ 核心工具使用

### sessions_spawn - 创建子代理

```javascript
{
  "tool": "sessions_spawn",
  "task": "根据以下需求制定详细的项目执行方案：[需求描述]",
  "label": "项目规划会话",
  "agentId": "project-manager",
  "cleanup": "keep"
}
```

参数说明：
- `task` (必需): 任务描述
- `label` (可选): 会话标签
- `agentId` (可选): 目标代理 ID（需要在 allowAgents 列表中）
- `cleanup`: `delete` | `keep`（默认 keep）

### sessions_send - 代理间通信

```javascript
{
  "tool": "sessions_send",
  "sessionKey": "agent:project-manager:subagent:abc-123",
  "message": "开发模块 X 需要补充单元测试，请协调处理",
  "timeoutSeconds": 300
}
```

参数说明：
- `sessionKey` (必需): 目标会话键
- `message` (必需): 消息内容
- `timeoutSeconds` (可选): 等待超时时间（0 = 即发即忘）

行为模式：
- `timeoutSeconds = 0`: 即发即忘，立即返回
- `timeoutSeconds > 0`: 等待 N 秒后返回结果
- 超时后：`{ runId, status: "timeout", error }`

### sessions_history - 查看会话历史

```javascript
{
  "tool": "sessions_history",
  "sessionKey": "agent:developer:subagent:abc-123",
  "limit": 50,
  "includeTools": true
}
```

## 📊 状态监控

### 查看运行中的代理

```javascript
{
  "tool": "sessions_list",
  "limit": 20,
  "activeMinutes": 30
}
```

### 检查子代理状态

```javascript
{
  "tool": "subagents",
  "action": "list",
  "recentMinutes": 60
}
```

## ⚠️ 注意事项

### 1. 必须显式启用跨代理通信

```json
"tools": {
  "agentToAgent": {
    "enabled": true,  // 必须为 true！
    "allow": [...]
  }
}
```

### 2. 认证信息隔离

每个代理的认证配置存储在各自的目录：
```
~/.openclaw/agents/<agentId>/agent/auth-profiles.json
```

**不要**在不同代理间复用 `agentDir`，否则会导致认证/会话冲突。

### 3. 子代理限制

- 子代理不能嵌套委派（不能 spawn 子代理）
- 子代理默认没有会话工具（`sessions_send`, `sessions_spawn`）
- 子代理会话 60 分钟后自动归档

### 4. 宣告是异步的

子代理完成后的回报是尽力而为（best-effort），网关重启可能导致宣告丢失。

### 5. 工具策略是安全关键

通过 `agents.list[].tools.allow/deny` 精确控制每个代理的能力边界。

## 🎯 最佳实践

### 1. 隔离性保障

- ✅ 为每个代理配置独立的工作空间
- ✅ 使用沙箱限制敏感代理的工具访问
- ✅ 配置 `sessionToolsVisibility: "spawned"` 限制会话可见性

### 2. 协同效率

- ✅ CEO 和项目经理使用更强大的模型
- ✅ 执行型代理可使用较快的模型
- ✅ 设置合理的 `runTimeoutSeconds` 避免长时间挂起

### 3. 错误处理

- ✅ 检查子代理的 `status` 字段（success/error/timeout）
- ✅ 使用 `sessions_history` 查看失败任务的详细日志
- ✅ 配置自动归档清理完成的子代理会话

## 📁 项目文件

| 文件 | 说明 |
|------|------|
| `SOUL.md` | 角色定义和工作流程 |
| `USER.md` | 用户信息 |
| `AGENTS.md` | 团队协作规范 |
| `TOOLS.md` | 工具使用指南 |
| `MEMORY.md` | 长期记忆（仅 CEO） |
| `memory/YYYY-MM-DD.md` | 每日工作日志 |
| `HEARTBEAT.md` | 心跳任务配置 |

## 🔗 相关文档

- [OpenClaw 官方文档](https://docs.openclaw.ai)
- [多代理协同指南](/concepts/multi-agent.md)
- [Sub-agents 工具](/tools/subagents.md)
- [Sessions 工具](/concepts/session-tool.md)

---

*配置时间：2026-03-19*
*配置版本：v1.0*
