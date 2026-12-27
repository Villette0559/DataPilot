# DataPilot 开发路线

| Phase | 交付内容 | 状态 |
|---|---|---|
| 01 | 基础应用、配置、文档、测试 | 用户本地3项测试通过 |
| 02 | 业务数据建模、迁移、模拟销售数据 | 用户本地15项测试通过，PostgreSQL verify 尚未确认 |
| 03 | schema、查询、统计工具 | 增量交付，待用户本地验收 |
| 04 | LLM 接入、结构化输出 | 规划 |
| 05 | LangGraph 基础 Agent | 规划 |
| 06 | Text-to-SQL、安全校验 | 规划 |
| 07 | 任务规划、重规划、评估节点 | 规划 |
| 08 | MCP 工具服务与客户端 | 规划 |
| 09 | 状态持久化、SSE、取消恢复 | 规划 |
| 10 | React 前端工作台 | 规划 |
| 11 | 可视化、报告、配置界面 | 规划 |
| 12 | Agent 评测、追踪、策略对比 | 规划 |
| 13 | Docker、CI、演示与交付 | 规划 |

## Phase 01 验收

在项目根目录、独立虚拟环境中执行：

```bash
python -m pip install -e ".[dev]"
python -m pytest -v
python -m uvicorn app.main:app --reload --port 8001
```

预期三条测试通过，`GET /health` 返回 status=ok、service=datapilot、version=0.1.0（默认配置），`/docs` 正常访问。以本机真实结果为准。

## Git 策略

首次基础版本可直接提交 main。此后从最新 main 创建功能分支；每阶段测试通过并审查差异后合并 main。保留必要分支和清晰提交记录，不提交 `.env` 或虚拟环境。

## 本阶段学习重点

Application Factory、依赖显式注入、Pydantic Settings 配置优先级、pyproject.toml、可编辑安装、存活检查与就绪检查的区别、PRD 与 MVP 边界。

## Phase 02

见 [PHASE02.md](PHASE02.md)：数据模型、指标定义、运行命令和验收。

## Phase 03

见 [PHASE03.md](PHASE03.md)。增量包仅含新增及修改文件，解压至原项目根目录。
