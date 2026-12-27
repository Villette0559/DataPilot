# Phase 03：数据分析工具层

## 目标

在不依赖模型或 Agent 框架的前提下，提供可发现、可校验、可独立测试的数据分析工具。未来 LangChain、LangGraph、MCP 适配器复用这些业务函数和契约。

## 新增模块

| 文件 | 职责 |
|---|---|
| app/tools/contracts.py | Pydantic 输入模型、枚举、时间区间校验 |
| app/tools/semantic.py | 五张表的静态业务元数据、指标定义 |
| app/tools/analytics.py | 聚合查询、跨期差值、变化率 |
| app/tools/registry.py | 工具白名单、JSON Schema、分发、异常封装 |
| app/tools/demo.py | 使用 PostgreSQL reader 演示跨期对比 |
| tests/test_tools.py | 工具功能、边界、安全输入及异常测试 |

## 工具接口

- `get_schema({})`：返回五张销售表的字段、关系及业务规则，不扫描整个数据库。静态元数据需在未来迁移时同步维护。
- `get_metric_definition({"metric": "revenue"})`：指定或列出全部指标。
- `query_sales({"start":"2025-10-01","end":"2026-01-01","metric":"revenue","group_by":"region"})`：按指定时间及一个维度聚合。
- `compare_sales({"previous":{"start":"2025-07-01","end":"2025-10-01"},"current":{"start":"2025-10-01","end":"2026-01-01"}})`：跨期比较，按有符号差值升序排列，默认按地区比较销售额。

所有结果统一 `{"ok": true, "data": {...}, "error": null}` 或 `{"ok": false, "data": null, "error": {...}}`。金额及变化率使用十进制字符串保留精度；计数为整数；无法计算的指标为 null。registry.schemas() 返回通用 JSON Schema 描述，不是某个模型 API 的完整 tool calling payload。

## 统计口径与边界

- 所有工具只统计有匹配明细的已完成订单；日期采用左闭右开 `[start,end)`，每个时间段最多 1098 天。
- `revenue` 为成交金额，`order_count` 为去重订单数，`sales_volume` 为商品数量，`aov` 为成交金额除以去重订单数。
- 商品/类别维度的订单数不可相加为全局订单数；分组客单价不是全订单客单价，不能直接相加。
- 无匹配数据时，总量返回 0，客单价返回 null；分组结果为空，跨期比较缺失分组按指标类型处理。模拟数据覆盖 2025 年 7–12 月，范围外没有记录不代表真实经营活动为零。
- 上期为零时变化率为 null。对比区间不得重叠；暂不要求两段等长，调用方负责选择可比较区间。暂不支持按月进行跨期配对，也不支持多维交叉、任意 SQL 或自由 Python 代码。
- 本阶段将聚合下推 SQL，使用 Decimal 而非 Pandas 做简单差值；复杂统计分析再按需引入 Pandas。

## 安全与生命周期

Pydantic 拒绝未知字段和非法指标/维度，SQLAlchemy 使用程序预定义列、连接和参数绑定。不接受 SQL 字符串，不通过 eval 执行代码。工具使用 Phase 02 reader 连接，PostgreSQL 事务显式只读、可重复读，并设置单语句超时。连接必须保持最小权限；SQLite 单测不验证 PostgreSQL 权限。生产场景需进一步增加结果行数和资源预算，本项目当前固定数据集规模小，不可视为通用查询沙箱。

工具处理器不返回原始数据库异常。工具调用使用独立 session/transaction，engine 由调用方复用并负责释放。普通工具错误以结构化结果反馈，为后续 Agent 的重新规划提供依据。

## 本地运行

在 Phase 02 项目根目录解压增量包，保留 .git、.venv、.env。无需安装新增依赖、重新迁移或重新 seed。

```powershell
python -m pytest -q
python -m app.sales.verify
python -m app.tools.demo
```

若尚未完成 PostgreSQL 真实验收，先按 PHASE02.md 启动已有数据库、完成迁移、空表 seed 和 reader 授权，不要重复 seed 或删除数据库卷。

预期 41 项测试通过。比较结果首行是华东，前期 538300.00、本期 249100.00、变化 -289200.00、变化率 -53.72%。这是销售下降的贡献分析，不是经营原因的因果推断。

交付环境实际执行了 41 项 SQLite/应用测试；未连接真实 PostgreSQL，用户本地需验证 reader 权限及 SQL 执行。此前说明中的华东环比 -53.73% 应修正为 -53.72%。

## 下一阶段

Phase 04 接入 LLM 与结构化输出，将模型生成的参数通过 Pydantic 校验，再交给本阶段工具层执行；先不引入完整 Agent 编排。
