# Phase 02：企业业务数据建模与指标体系

## 目标与范围

为后续 Text-to-SQL 和 Agent 评测建立可重复、可验证的单一可信销售数据源。当前只有关系型业务数据及参考统计，不包含 LLM、LangGraph、通用 SQL 执行器、完整语义层或应用状态数据库。

## 数据模型

```mermaid
erDiagram
    REGIONS ||--o{ CUSTOMERS : contains
    CUSTOMERS ||--o{ ORDERS : places
    ORDERS ||--o{ ORDER_ITEMS : includes
    PRODUCTS ||--o{ ORDER_ITEMS : referenced_by
```

订单明细粒度为一个订单中的一种商品，复合主键 `(order_id, product_id)`，数量合并到 quantity。订单记录交易日期和状态；商品单价在交易明细中保留历史快照。客户归属地区在本模拟数据中保持不变，不处理历史地区迁移。当前没有退款、折扣、成本、多币种或配送数据。

## 指标口径（后续语义层的输入）

| 指标 | 口径 |
|---|---|
| 销售额 | completed 订单明细 sum(quantity * unit_price)，CNY |
| 订单数 | completed 的不同订单 ID 数量；全量统计需明确包含其他状态 |
| 销量 | completed 订单明细 sum(quantity) |
| 客单价 | 销售额 / 已完成订单数，分母为 0 返回空值 |
| 季度环比 | (本季度销售额 - 上季度销售额) / 上季度销售额 * 100，分母为 0 返回空值 |
| 地区贡献 | 本期该地区销售额减上期该地区销售额 |

时间区间左闭右开。当前仅实现销售额按地区汇总和环比函数，其他指标为后续阶段的定义。无数据与零值需区分。避免一对多 JOIN 后重复统计订单数。金额使用 Numeric/Decimal，不能依赖浮点近似。

## 本地运行

在原项目根目录覆盖 Phase 02 文件，不覆盖 `.git`、`.venv` 或真实 `.env`。默认数据库端口 5433（避免常见 5432 冲突），容器只绑定本地地址。默认凭证仅用于本地模拟数据；生产环境必须重新设置权限、凭证和网络策略。若已有 `.env`，检查其中的 SALES_ADMIN_URL、SALES_READ_URL 是否与 `.env.example` 一致，或保留默认值。

```powershell
python -m pip install -e ".[dev]"
docker compose up -d --wait
python -m alembic upgrade head
python -m app.sales.seed
docker compose exec -T db psql -U datapilot_owner -d datapilot_sales -f /opt/datapilot/reader.sql
python -m app.sales.verify
python -m alembic check
python -m pytest -q
```

如果 Compose 不支持 --wait，先 `docker compose up -d`，再用 `docker compose ps` 确认 healthy 后执行迁移。迁移和 seed 使用管理员连接，verify 使用独立 reader 连接。默认容器管理员为本地开发用超级用户，不应用于 Agent。reader 默认事务只读，另有表级 SELECT 权限约束和 5 秒默认语句超时；未来 SQL 工具仍需额外校验与预算。脚本应在迁移后运行，并在未来添加业务表后重新审查授权。

seed 只允许空业务表，拒绝覆盖已有数据；不要反复运行。数据库卷停止容器后仍保留。`docker compose down` 停止容器，不删除数据。不要使用 `down -v`，除非明确需要销毁整个模拟数据库。

## 可复现数据与参考结果

固定随机种子 2026，交易日期 2025-07-01 至 2025-12-28；Q3/Q4 业务统计使用 [7月1日,10月1日) 和 [10月1日,次年1月1日)。地区 4、客户 40、商品 8、订单 660（含未完成与取消）、明细 1320。每个月华东订单数前三个月 40、后三个月 20，其他地区数量保持不变。金额随商品组合、数量和状态变化。

| 地区 | Q3 销售额 | Q4 销售额 |
|---|---:|---:|
| 华东 | 538300 | 249100 |
| 华北 | 274000 | 297000 |
| 华南 | 330900 | 330000 |
| 西南 | 235000 | 261100 |
| 合计 | 1378200 | 1137200 |

环比 -17.49%。华东为最大负贡献地区；这是模拟数据中的描述性分解，不是现实经营因果推断。数据已在 SQLite 环境生成并复核；目标 PostgreSQL 的实际运行由本地 verify 验收。

## 测试和限制

pytest 使用 SQLite 验证迁移往返、模型约束、固定数据和指标函数；SQLite 不等同于 PostgreSQL，无法证明 PostgreSQL 权限及 Numeric 行为。另可执行 `python -m alembic upgrade head --sql` 预览 PostgreSQL DDL。Docker/PostgreSQL 和 reader 权限请在本地通过上述命令实测。

## 下一阶段

将 schema 描述、受控查询与统计计算抽象为确定性工具，并定义输入输出和错误契约；暂不由模型自由执行 SQL。
