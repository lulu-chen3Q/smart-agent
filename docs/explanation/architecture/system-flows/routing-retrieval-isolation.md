# 路由与检索串台治理

本文说明「商品问句被政策知识库硬凑回答」的成因，以及本仓库的隔离架构与防护层。

## 问题现象

用户说「推荐运动服」时，系统回复退换货/运费政策，而不是商品目录结果。

根因通常叠加：

1. **意图误判**：`PRODUCT` 被标成 `OTHER` / `POLICY` / `PROMOTION`，Supervisor 默认落到 `policy_agent`。
2. **静默回落**：领域 Agent（如 `product`）不可用时，曾回落到 `policy_agent`，用政策 RAG 顶替。
3. **集合串用**：政策走 `knowledge_chunks`，商品走 `product_catalog`；一旦进错 Agent，就会在错误集合上检索。
4. **弱命中硬凑**：政策 Self-RAG / LLM 在低相关 chunk 上仍可能改写成「像回答」的文本。

## 目标架构（分层隔离）

```mermaid
flowchart TB
  U[用户问题] --> R[IntentRouter]
  R --> S[Supervisor]
  S -->|购物启发式纠正| P[product]
  S -->|政策意图| Pol[policy_agent]
  S -->|订单/物流/...| D[领域 Agent]
  P --> PC[(Qdrant product_catalog)]
  Pol --> KC[(Qdrant knowledge_chunks)]
  D --> Tools[领域 Tools / DB]

  subgraph guards [串台防护]
    G1[routing_guards.looks_like_product_query]
    G2[Supervisor: POLICY/OTHER/PROMOTION → product 纠正]
    G3[_NO_POLICY_FALLBACK_AGENTS]
    G4[PolicyAgent 越界拒答]
    G5[ProductTool min_score + not_found 诚实失败]
  end

  S -.-> G1
  S -.-> G2
  S -.-> G3
  Pol -.-> G4
  P -.-> G5
```

## 防护层说明

| 层 | 位置 | 行为 |
|----|------|------|
| 意图纠正 | `@app/agents/supervisor.py` + `@app/agents/routing_guards.py` | `POLICY`/`OTHER`/`PROMOTION` 且像购物问句 → 强制 `product` |
| 禁用回落 | `@app/agents/supervisor.py` `_NO_POLICY_FALLBACK_AGENTS` | `product` 等禁用时**拒绝**静默改走政策 RAG |
| 政策边界 | `@app/agents/policy.py` | 购物问句直接拒答并引导改问商品/政策，不调用政策检索 |
| 商品空结果 | `@app/tools/product_tool.py` + `@app/agents/product.py` | 分数低于阈值或无命中 → `not_found`，明确「未找到」，禁止用政策内容填充 |
| 集合隔离 | Hybrid RAG vs ProductTool | 政策仅 `knowledge_chunks`；商品仅 `product_catalog` |

## 端到端期望路径

```mermaid
sequenceDiagram
    actor User
    participant Router as IntentRouter
    participant Sup as Supervisor
    participant Prod as product
    participant Tool as ProductTool
    participant Q as product_catalog
    participant Pol as policy_agent

    User->>Router: 推荐运动服
    Router-->>Sup: 可能误标 OTHER/POLICY
    Sup->>Sup: looks_like_product_query → 纠正为 product
    Sup->>Prod: 调度
    Prod->>Tool: execute
    Tool->>Q: dense search + min_score
    alt 有相关商品
        Q-->>Tool: products
        Tool-->>Prod: success
        Prod-->>User: 商品列表
    else 无相关 / 弱命中
        Tool-->>Prod: not_found
        Prod-->>User: 诚实未找到（不进政策库）
    end
    Note over Pol: 即使误入 policy_agent，也会越界拒答，不拿政策硬凑
```

## 设计原则

1. **意图可纠正，集合不可混用**：纠正路由；禁止跨 collection 补全答案。
2. **失败要可见**：商品未命中说「未找到」，不要用另一业务域知识顶替。
3. **默认兜底要谨慎**：`OTHER → policy_agent` 适合闲聊/政策模糊问，不适合购物词。
4. **双保险**：Supervisor 纠正 + Policy 拒答，任一层失效仍有下一层兜底。

## 相关代码

- `@app/agents/routing_guards.py` — 共享购物/政策启发式
- `@app/agents/supervisor.py` — 路由表、纠正、禁用回落
- `@app/agents/policy.py` — 越界拒答 + Self-RAG
- `@app/agents/product.py` / `@app/tools/product_tool.py` — 商品检索与空结果话术
- `@docs/explanation/architecture/system-flows/product-query.md` — 商品正常路径
- `@docs/explanation/architecture/system-flows/policy-rag.md` — 政策 RAG 路径
