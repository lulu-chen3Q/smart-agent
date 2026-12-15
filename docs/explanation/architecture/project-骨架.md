# 项目骨架：痛点 · 目录 · 流程

> 一份面向新人 / 评审 / 汇报的「项目长什么样、解决什么问题、请求怎么走」速览。  
> 细节架构见 [overview.md](./overview.md)；目录细则见 [project-structure.md](../../reference/project-structure.md)。

---

## 1. 一句话定位

**E-commerce Smart Agent** 是一套面向电商场景的全栈智能客服：C 端 SSE 对话 + B 端运营后台，后端以 FastAPI + LangGraph Multi-Agent 编排，叠加记忆、混合 RAG、风控人工审核、内容安全与可观测闭环。

---

## 2. 解决哪些痛点

传统电商客服 / 简易 Chatbot 常见问题，与本项目的对应能力：

| # | 业务 / 工程痛点 | 本项目怎么解 | 关键模块 |
|---|----------------|-------------|---------|
| 1 | **单轮问答无记忆**：用户反复说明订单号、偏好，体验差 | 结构化记忆（画像/偏好/事实/摘要）+ 向量对话记忆，会话前注入 `memory_context` | `@app/memory/`、`memory_node` |
| 2 | **一问多意图**：如「查订单 + 改地址 + 问退货政策」单 Agent 易漏答 | Supervisor 判断意图独立性，串行或 `Send` 并行多专家 Subgraph，再 `synthesis` 融合 | `@app/graph/`、`@app/agents/supervisor.py` |
| 3 | **意图飘 / 不安全输入**：闲聊、越权查他人订单、注入攻击 | 意图管线（分类、多意图、安全、澄清、槽位、话题切换）+ 多租户 `user_id` 隔离 | `@app/intent/`、Invariant 2 |
| 4 | **政策/商品答不准、易幻觉**：纯 LLM 无依据 | Hybrid RAG（稠密+稀疏+重排+改写）+ 政策/商品向量库 | `@app/retrieval/`、Qdrant |
| 5 | **高风险操作无人兜底**：大额退款、投诉一键自动执行风险高 | 金额分级风控 + 人工审核队列（SLA）+ 管理员 WebSocket 通知 | `@app/services/review_queue.py`、Celery |
| 6 | **输出内容不合规 / 泄露 PII**：辱骂、敏感词、卡号手机号外泄 | 4 层输出审核（规则/正则/语义/LLM）+ PII 过滤与审计 | `@app/safety/`、`@app/context/pii_filter.py` |
| 7 | **Agent 行为难调、发版慢**：改 Prompt 要重启、无实验 | B 端 Agent 配置热重载、路由规则、审计日志、A/B 实验 | Admin API、`agent_configs` |
| 8 | **质量黑盒、成本失控**：不知道哪一跳慢、谁在烧 Token | OpenTelemetry 链路 + Prometheus 指标 + Token 分用户/Agent 追踪 + 告警自愈 | `@app/observability/`、`@app/tasks/autoheal*` |
| 9 | **知识更新滞后**：政策 PDF 改了线上仍答旧版 | 知识库上传 → Celery ETL → Qdrant 同步 | `@app/tasks/`、Admin Knowledge |
| 10 | **长上下文贵且噪**：工具观察与历史撑爆窗口 | Token 预算、观察掩码、摘要压缩 | `@app/context/` |

### 痛点 → 能力总览

```mermaid
flowchart LR
    subgraph Pain["业务痛点"]
        P1["无记忆"]
        P2["多意图"]
        P3["幻觉/越权"]
        P4["高风险无人审"]
        P5["质量黑盒"]
    end

    subgraph Cap["系统能力"]
        C1["多层级记忆"]
        C2["Supervisor 编排"]
        C3["Intent + RAG + 租户隔离"]
        C4["风控 + 人工队列"]
        C5["OTel + 评估 + 告警"]
    end

    P1 --> C1
    P2 --> C2
    P3 --> C3
    P4 --> C4
    P5 --> C5
```

---

## 3. 项目目录骨架

```text
E-commerce-Smart-Agent/
├── app/                      # FastAPI 后端（async-first）
│   ├── api/                  # REST / SSE / Admin 路由
│   ├── agents/               # 专家 Agent（order/product/cart/...）
│   ├── graph/                # LangGraph 编译、节点、checkpoint、并行 Send
│   ├── intent/               # 意图识别管线
│   ├── memory/               # 结构化 + 向量记忆
│   ├── retrieval/            # Hybrid RAG
│   ├── tools/                # Agent 可调用工具
│   ├── safety/               # 输出内容审核
│   ├── confidence/           # 置信度信号
│   ├── context/              # Token 预算 / PII
│   ├── services/             # 退款、告警、审核队列、在线评估等
│   ├── tasks/                # Celery：记忆/知识/退款/评估/自愈
│   ├── observability/        # 追踪、指标、Token
│   ├── models/ · schemas/    # 数据模型与 API Schema
│   ├── core/                 # 配置、DB、Redis、LLM、缓存、安全
│   └── websocket/            # 实时连接管理
├── frontend/
│   └── src/apps/
│       ├── customer/         # C 端聊天（SSE）
│       └── admin/            # B 端运营后台
├── tests/                    # pytest（覆盖率门禁 ≥75%）
├── migrations/               # Alembic
├── scripts/                  # seed / ETL / 评估脚本
├── data/                     # 政策、商品等静态种子
├── docs/                     # Diátaxis 文档
├── docker-compose.yaml
├── start.sh / start_worker.sh
└── AGENTS.md                 # AI 协作规范入口
```

### 分层职责（读代码顺序）

| 层 | 路径 | 职责 |
|----|------|------|
| 接入 | `api/` · `websocket/` · `frontend/` | 鉴权、SSE 流式聊、管理端、实时推送 |
| 编排 | `graph/` · `agents/` · `intent/` | 意图 → Supervisor → 专家 → 融合 → 评估 → 决策 |
| 能力 | `tools/` · `retrieval/` · `memory/` · `safety/` · `confidence/` · `context/` | 查库/检索/记忆/审核/置信度/上下文裁剪 |
| 业务服务 | `services/` · `tasks/` | 退款规则、审核 SLA、异步副作用、自愈 |
| 基础设施 | `core/` · `observability/` · `models/` | 配置、DB/Redis、LLM、缓存、追踪指标 |

---

## 4. 系统总览流程

### 4.1 一次用户聊天（端到端）

```mermaid
sequenceDiagram
    actor User as 用户
    participant UI as Customer App
    participant API as FastAPI /chat SSE
    participant G as LangGraph
    participant Mem as Memory
    participant Ag as Expert Agents
    participant Safe as Safety
    participant Celery as Celery

    User->>UI: 发送消息
    UI->>API: POST /api/v1/chat
    API->>G: astream_events(thread_id)
    G->>G: router_node（意图/澄清/安全）
    G->>Mem: memory_node 加载画像与对话记忆
    G->>G: supervisor 串行或并行调度
    G->>Ag: 专家 Subgraph + Tools / RAG
    Ag-->>G: 各专家回复
    G->>G: synthesis_node 融合
    G->>Safe: 4 层输出审核 + PII
    G->>G: evaluator → decider
    alt 低置信度
        G-->>G: 回 router 重试
    else 高风险需人工
        G->>Celery: 入审核队列 / 通知管理员
        API-->>UI: 等待审核状态
    else 直接回复
        G->>Celery: 异步摘要与事实抽取
        API-->>UI: SSE 流式文本
    end
    UI-->>User: 展示回复 / 卡片
```

### 4.2 LangGraph 主工作流

```mermaid
flowchart TB
    START([START]) --> ROUTER[router_node<br/>意图 / 澄清 / 安全]
    ROUTER --> MEMORY[memory_node<br/>结构化 + 向量记忆]
    MEMORY --> SUP[supervisor_node<br/>串行 / 并行计划]

    SUP -->|串行或 Send 并行| AGENTS[专家 Subgraphs<br/>policy · order · product · cart<br/>logistics · account · payment · complaint]
    AGENTS --> SYN[synthesis_node]
    SYN --> EVAL[evaluator_node]
    EVAL -->|低置信度| ROUTER
    EVAL -->|通过| DEC[decider_node]

    DEC -->|正常结束| END1([END 回复用户])
    DEC -->|需人工审核| END2([END 挂起审核])
```

### 4.3 高风险退款 / 审核分支

```mermaid
flowchart LR
    U[用户申请退款] --> OA[order / refund 工具]
    OA --> RULE[退款规则引擎<br/>金额分级]
    RULE -->|低风险| AUTO[自动处理 + 通知]
    RULE -->|高风险| Q[人工审核队列<br/>SLA]
    Q --> ADM[Admin 审核]
    ADM -->|通过| PAY[执行退款 Celery]
    ADM -->|驳回| REJ[回复用户驳回原因]
```

### 4.4 运行时依赖拓扑

```mermaid
flowchart TB
    subgraph Clients
        C[Customer SPA]
        A[Admin SPA]
    end

    subgraph App["FastAPI :8000"]
        API[API + SSE + WS]
        LG[LangGraph Runtime]
        API --> LG
    end

    subgraph Data
        PG[(PostgreSQL)]
        RD[(Redis<br/>缓存 / Checkpoint / Broker)]
        QD[(Qdrant<br/>知识 / 商品 / 对话向量)]
    end

    subgraph Async
        CW[Celery Worker + Beat]
    end

    subgraph Ext
        LLM[LLM / Embedding API]
    end

    C --> API
    A --> API
    LG --> PG
    LG --> RD
    LG --> QD
    LG --> LLM
    API --> CW
    CW --> PG
    CW --> RD
    CW --> QD
```

---

## 5. 专家 Agent 与典型场景

| Agent | 典型用户话术 | 主要依赖 |
|-------|-------------|---------|
| `order` | 查订单、申请退货 | PostgreSQL orders / refunds |
| `product` | 搜商品、比参数 | product_catalog 向量 + tools |
| `cart` | 加购、改数量 | Redis `cart:{user_id}` |
| `logistics` | 物流轨迹 | 物流工具 / 订单状态 |
| `payment` | 支付状态、发票 | 支付相关服务 |
| `account` | 改地址、账号信息 | 用户与地址模型 |
| `policy` | 退换货政策 | knowledge_chunks RAG |
| `complaint` | 投诉升级 | complaint tickets + 审核 |

多意图示例：「帮我查一下昨天的订单物流，顺便看看能不能退」→ Supervisor 可并行/串行调度 `order` + `logistics` + `policy`，再融合回复。

---

## 6. 本地怎么跑起来（骨架级）

```bash
# 基础设施 + 后端 + 前端构建
./start.sh

# Celery（记忆抽取、知识同步、退款、自愈等）
./start_worker.sh
```

| 入口 | URL |
|------|-----|
| API / OpenAPI | http://localhost:8000 / `/docs` |
| C 端聊天 | http://localhost:8000/app |
| B 端后台 | http://localhost:8000/admin |

更细的命令与环境变量见 [quickstart](../../tutorials/quickstart.md)、[environment-variables](../../reference/environment-variables.md)。

---

## 7. 延伸阅读

| 主题 | 文档 |
|------|------|
| 整体架构大图 | [overview.md](./overview.md) |
| 工作流节点细节 | [langgraph-workflow.md](./langgraph-workflow.md) |
| 分场景时序（订单/退款/RAG/记忆…） | [system-flows/](./system-flows/) |
| 目录树全文 | [project-structure.md](../../reference/project-structure.md) |
| 技术栈分层 | [tech-stack.md](./tech-stack.md) |
| 数据模型 | [data-models/](./data-models/) |
| Agent 协作规范 | [AGENTS.md](../../../AGENTS.md) |
