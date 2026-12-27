from datetime import date
from decimal import Decimal
import json

import pytest
from sqlalchemy.orm import Session

from app.db.base import Base
from app.db.session import make_engine
from app.sales.metrics import sales_by_region
from app.sales.seed import seed_sales
from app.sales.models import Customer, Order, OrderItem, Product, Region
from app.tools.registry import ToolRegistry, ToolSpec, build_registry
from app.tools.contracts import EmptyInput

Q3 = {"start": "2025-07-01", "end": "2025-10-01"}
Q4 = {"start": "2025-10-01", "end": "2026-01-01"}


@pytest.fixture(scope="module")
def engine():
    engine = make_engine("sqlite://")
    Base.metadata.create_all(engine)
    with Session(engine) as session, session.begin():
        seed_sales(session)
    yield engine
    engine.dispose()


@pytest.fixture
def registry(engine):
    return build_registry(engine)


def test_schema_and_discovery(registry):
    schemas = registry.schemas()
    assert {s["name"] for s in schemas} == {"get_schema", "get_metric_definition", "query_sales", "compare_sales"}
    assert all(s["parameters"]["additionalProperties"] is False for s in schemas)
    assert set(registry.invoke("get_schema", {})["data"]["tables"]) == {"regions", "customers", "products", "orders", "order_items"}
    json.dumps(schemas)


def test_metric_definition(registry):
    data = registry.invoke("get_metric_definition", {"metric": "order_count"})["data"]
    assert "DISTINCT" in data["metrics"]["order_count"]["definition"]
    assert data["metrics"]["order_count"]["additive_across_groups"] is False


@pytest.mark.parametrize("metric, expected", [("revenue", "1137200.00"), ("order_count", 234)])
def test_total(registry, metric, expected):
    result = registry.invoke("query_sales", {**Q4, "metric": metric})
    assert result["ok"]
    assert result["data"]["rows"] == [{"group": "total", "value": expected}]


def test_region_matches_independent_reference(registry, engine):
    result = registry.invoke("query_sales", {**Q4, "group_by": "region"})
    with Session(engine) as session:
        reference = sales_by_region(session, date(2025, 10, 1), date(2026, 1, 1))
    assert {r["group"]: Decimal(r["value"]) for r in result["data"]["rows"]} == reference


def test_comparison(registry):
    result = registry.invoke("compare_sales", {"previous": Q3, "current": Q4})
    assert result["ok"]
    rows = result["data"]["rows"]
    assert rows[0] == {"group": "华东", "current": "249100.00", "previous": "538300.00", "change": "-289200.00", "change_pct": "-53.72"}
    assert sum(Decimal(r["change"]) for r in rows) == Decimal("-241000")
    json.dumps(result)


@pytest.mark.parametrize("group_by", ["region", "category", "product", "month"])
def test_revenue_additive(registry, group_by):
    result = registry.invoke("query_sales", {**Q4, "group_by": group_by})
    assert sum(Decimal(r["value"]) for r in result["data"]["rows"]) == Decimal("1137200")


def test_orders_not_double_counted_and_aov(registry):
    def rows(metric, group_by="total"):
        return registry.invoke("query_sales", {**Q4, "metric": metric, "group_by": group_by})["data"]["rows"]
    count = rows("order_count")[0]["value"]
    assert sum(r["value"] for r in rows("order_count", "product")) == 2 * count
    assert Decimal(rows("aov")[0]["value"]) == (Decimal("1137200") / count).quantize(Decimal("0.01"))
    assert rows("sales_volume")[0]["value"] >= 2 * count


@pytest.mark.parametrize("metric, expected", [("revenue", "0.00"), ("order_count", 0), ("aov", None), ("sales_volume", 0)])
def test_empty_period(registry, metric, expected):
    result = registry.invoke("query_sales", {"start": "2024-01-01", "end": "2024-02-01", "metric": metric})
    assert result["data"]["rows"] == [{"group": "total", "value": expected}]


def test_compare_zero_previous(registry):
    result = registry.invoke("compare_sales", {"previous": {"start": "2025-01-01", "end": "2025-02-01"}, "current": Q4})
    assert result["ok"]
    assert all(row["previous"] == "0.00" and row["change_pct"] is None for row in result["data"]["rows"])


@pytest.mark.parametrize("args", [{**Q4, "sql": "DROP TABLE orders"}, {**Q4, "group_by": "orders; DROP TABLE orders"}, {**Q4, "metric": "fake"}, {"start": "2025-01-01", "end": "2025-01-01"}, {"start": "2020-01-01", "end": "2025-01-01"}, {"start": "no-date", "end": "2025-01-01"}])
def test_invalid_input(registry, args):
    result = registry.invoke("query_sales", args)
    assert not result["ok"] and result["error"]["code"] == "invalid_arguments"
    assert result["data"] is None


def test_compare_invalid_periods(registry):
    assert registry.invoke("compare_sales", {"previous": Q4, "current": Q3})["error"]["code"] == "invalid_arguments"
    assert registry.invoke("compare_sales", {"previous": Q3, "current": Q4, "group_by": "month"})["error"]["code"] == "invalid_arguments"


def test_unknown_tool_and_duplicate(registry):
    assert registry.invoke("drop_table", {})["error"]["code"] == "unknown_tool"
    with pytest.raises(ValueError, match="Duplicate"):
        registry.register(ToolSpec("query_sales", "duplicate", EmptyInput, lambda _: {}))


def test_database_error_is_sanitized():
    engine = make_engine("sqlite://")
    try:
        result = build_registry(engine).invoke("query_sales", Q4)
        assert result["error"]["code"] == "database_error"
        assert "SELECT" not in json.dumps(result)
    finally:
        engine.dispose()


def test_unexpected_error_is_sanitized():
    registry = ToolRegistry()
    def fail(_):
        raise RuntimeError("secret credential")
    registry.register(ToolSpec("broken", "test", EmptyInput, fail))
    result = registry.invoke("broken", {})
    assert result["error"]["code"] == "execution_error"
    assert "secret" not in json.dumps(result)
