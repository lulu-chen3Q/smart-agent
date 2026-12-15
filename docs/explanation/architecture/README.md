# 系统架构

本节从宏观到微观介绍 E-commerce Smart Agent 的系统架构。

- [项目骨架：痛点 · 目录 · 流程](./project-skeleton.md) — 新人/汇报速览：解决什么问题、目录骨架、主流程图
- [架构概览](./overview.md) — 整体架构图与各层职责
- [LangGraph 工作流](./langgraph-workflow.md) — Supervisor-based 图编排
- [数据模型](./data-models/) — ERD 与各表字段说明
- [系统交互流程](./system-flows/) — 关键业务场景的时序图
- [路由与检索串台治理](./system-flows/routing-retrieval-isolation.md) — 商品/政策隔离与误路由防护
- [技术栈分层](./tech-stack.md) — 六层技术架构
- [启动流程](./startup-flow.md) — 服务启动依赖
- [CI 与代码质量](./ci-quality.md) — 工具链与流水线
- [统一监控改造方案](../monitoring-unification-plan.md) — 可观测性平台统一规划与分阶段迁移
