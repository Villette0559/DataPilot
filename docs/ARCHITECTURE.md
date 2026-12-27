# DataPilot 架构设计

## 1. 总体架构（目标态）

```mermaid
flowchart TD
    UI[React 工作台] --> API[FastAPI REST / SSE]
    API --> G[LangGraph Agent 编排]
    G --> T[受控工具层 / MCP]
    T --> DB[(业务数据 PostgreSQL 只读角色)]
    T --> A[统计与报告工具]
    API --> S[(应用状态存储)]
    G --> S
```

当前已实现 FastAPI、配置、销售数据模型、迁移、模拟数据、参考统计及独立工具层；Agent、前端、应用状态存储仍待实现。

## 2. 模块职责（规划）

| 模块 | 职责 |
|---|---|
| core | 类型安全配置与公共运行基础 |
| api | 请求响应、任务管理、SSE 公开事件 |
| agent | State、Node、Edge、规划、执行和结果校验 |
| tools | schema、受限 SQL、确定性分析、报告等工具 |
| persistence | 应用状态、任务及检查点存储；与业务数据访问隔离 |
| evaluation | 固定测试数据、基准、调用追踪与失败分析 |
| frontend | 对话、任务进度、数据结果和产品配置 |

不预先创建没有实际实现的模块。

## 3. 关键架构决策

### ADR-001：模块化单体
先采用单后端应用，减少部署与服务间通信复杂度；通过模块边界为后续工具服务扩展保留空间。

### ADR-002：应用工厂与配置管理
`create_app(settings)` 支持显式注入配置，测试不需要读取真实 `.env`。默认运行从环境变量和项目根目录 `.env` 获取配置；`get_settings()` 按进程缓存，配置变更后需重启进程。

### ADR-003：业务查询与状态写入隔离
后续分析工具使用独立、最小权限的业务数据库只读账号；应用状态使用另一套连接/角色。SQL 解析不是唯一安全边界，需要结合数据库授权、超时、资源限制和允许访问的 schema。

### ADR-004：受控自主执行
先构建单 Agent 多节点图。模型产生计划与工具决策，工具做确定性计算；程序控制预算、终止和权限。无需为展示技术而堆叠多 Agent。

### ADR-005：可验证的交付
报告应引用实际查询与计算结果。SSE 展示用户可理解的任务状态、工具调用与结果摘要，而非模型隐藏推理。效果以可复现数据评测为依据。

## 4. Phase 01 实际实现

`app/core/config.py`：Settings 与缓存工厂。
`app/main.py`：应用工厂、GET /health、默认 OpenAPI 文档。
`tests/test_health.py`：健康检查、显式配置、环境变量配置。

`/health` 仅是进程存活检查，不表示数据库或模型服务已就绪；后续根据实际依赖设计 readiness 检查。

## 5. Phase 02 实际实现

`app/db` 提供 ORM 基类与独立连接工厂；`app/sales` 管理销售业务数据、固定数据生成和参考指标。`compose.yaml` 提供开发用 PostgreSQL；`infra/postgres/reader.sql` 在迁移后建立只读角色。应用状态库保留到 Phase 09，不在本阶段创建。FastAPI 启动不自动迁移或写入销售库。未来 Agent 仅获得 reader 连接，不暴露 admin URL。

## 6. Phase 03 实际实现

`app/tools/contracts.py` 定义 Pydantic 工具输入契约；`semantic.py` 提供受控业务元数据；`analytics.py` 将允许的指标及维度映射为 SQLAlchemy 查询；`registry.py` 完成注册、发现、验证、执行、错误封装和 reader engine 注入。PostgreSQL 工具事务显式只读，跨期比较使用可重复读，设置单语句 5 秒超时。SQLite 测试只验证功能，不证明 PostgreSQL 权限。尚未暴露 HTTP/MCP 接口，不接受任意 SQL。
