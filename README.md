# DataPilot — 企业智能数据分析 Agent 工作台

面向企业运营及管理人员的垂直领域 AI Agent 产品原型。目标是将自然语言分析需求转化为可验证的数据查询、统计分析、可视化和报告。

**当前状态：Phase 03 — 数据分析工具层。** 在 Phase 02 的销售数据基础上，新增独立工具注册器、结构化输入契约、业务语义元数据、受控聚合查询及跨期比较。LLM、Agent 编排、前端均未接入。

## 本地运行

推荐 Python 3.12（项目声明支持 3.12 及以上）。以下命令在项目根目录执行。

```bash
python -m venv .venv
```

Windows PowerShell：`.\.venv\Scripts\Activate.ps1`；macOS / Linux：`source .venv/bin/activate`。

```bash
python -m pip install -e ".[dev]"
python -m pytest -q
python -m uvicorn app.main:app --reload --port 8001
```

可选：将 `.env.example` 复制为 `.env` 来覆盖默认配置。默认配置无需 `.env` 即可运行。依赖为兼容范围，尚未锁定完整传递依赖。

- 存活检查：http://127.0.0.1:8001/health
- Swagger：http://127.0.0.1:8001/docs

## 文档

- [产品需求与 MVP](docs/PRD.md)
- [系统架构与关键决策](docs/ARCHITECTURE.md)
- [阶段路线及验收](docs/DEVELOPMENT.md)

目标技术栈：Python、FastAPI、PostgreSQL、SQLAlchemy、Alembic、LangChain、LangGraph、MCP、SQLGlot、Pandas、React、TypeScript、SSE、ECharts、Pytest、Docker Compose。后续按需引入，非当前依赖。

## Phase 02 数据库初始化

```powershell
docker compose up -d --wait
python -m alembic upgrade head
python -m app.sales.seed
docker compose exec -T db psql -U datapilot_owner -d datapilot_sales -f /opt/datapilot/reader.sql
python -m app.sales.verify
python -m alembic check
```

见 [Phase 02 指南](docs/PHASE02.md)；仅用于模拟数据，不用于生产。

## Phase 03 工具演示

在 Phase 02 数据库已初始化且只读账号已授权的前提下：

```powershell
python -m app.sales.verify
python -m app.tools.demo
python -m pytest -q
```

见 [Phase 03 指南](docs/PHASE03.md)。本阶段无新增第三方依赖。
