"""Constrained analytics: typed parameters -> SQLAlchemy expressions, no raw SQL input."""
from decimal import Decimal, ROUND_HALF_UP

from sqlalchemy import String, cast, distinct, func, select
from sqlalchemy.orm import Session

from app.sales.metrics import growth_rate
from app.sales.models import Customer, Order, OrderItem, Product, Region
from app.tools.contracts import CompareInput, Dimension, Metric, QueryInput

CENT = Decimal("0.01")


def money(value: object) -> Decimal:
    return Decimal(str(value)).quantize(CENT, rounding=ROUND_HALF_UP)


def metric_value(metric: Metric, revenue, orders: int, volume: int) -> Decimal | int | None:
    if metric == Metric.REVENUE:
        return money(revenue or 0)
    if metric == Metric.ORDER_COUNT:
        return int(orders)
    if metric == Metric.SALES_VOLUME:
        return int(volume or 0)
    return money(Decimal(str(revenue or 0)) / orders) if orders else None


def encode(value: Decimal | int | None) -> str | int | None:
    # Decimal strings preserve exact currency precision in JSON.
    return format(value, "f") if isinstance(value, Decimal) else value


def query_sales(session: Session, args: QueryInput) -> dict:
    dimensions = {
        Dimension.REGION: Region.name,
        Dimension.CATEGORY: Product.category,
        Dimension.PRODUCT: Product.name,
        Dimension.MONTH: func.substr(cast(Order.order_date, String), 1, 7),
    }
    dimension = dimensions.get(args.group_by)
    columns = [func.sum(OrderItem.quantity * OrderItem.unit_price),
               func.count(distinct(Order.id)), func.sum(OrderItem.quantity)]
    if dimension is not None:
        columns.insert(0, dimension)
    stmt = (select(*columns).select_from(OrderItem)
            .join(Order, Order.id == OrderItem.order_id)
            .where(Order.status == "completed", Order.order_date >= args.start,
                   Order.order_date < args.end))
    if args.group_by == Dimension.REGION:
        stmt = stmt.join(Customer, Customer.id == Order.customer_id).join(Region, Region.id == Customer.region_id)
    elif args.group_by in (Dimension.CATEGORY, Dimension.PRODUCT):
        stmt = stmt.join(Product, Product.id == OrderItem.product_id)
    if dimension is not None:
        stmt = stmt.group_by(dimension).order_by(dimension)
    rows = []
    for row in session.execute(stmt):
        group, revenue, orders, volume = ("total", *row) if dimension is None else row
        rows.append({"group": group, "value": encode(metric_value(args.metric, revenue, orders, volume))})
    return {"metric": args.metric.value, "group_by": args.group_by.value,
            "start": args.start.isoformat(), "end": args.end.isoformat(), "rows": rows,
            "scope": "completed orders with matching lines", "currency": "CNY"}


def compare_sales(session: Session, args: CompareInput) -> dict:
    def values(period):
        query = QueryInput(start=period.start, end=period.end, metric=args.metric, group_by=args.group_by)
        return {row["group"]: row["value"] for row in query_sales(session, query)["rows"]}

    current, previous = values(args.current), values(args.previous)
    rows = []
    for group in sorted(current.keys() | previous.keys()):
        # AOV is undefined for an empty group; additive measures and counts are zero.
        default = None if args.metric == Metric.AOV else ("0.00" if args.metric == Metric.REVENUE else 0)
        cur, prev = current.get(group, default), previous.get(group, default)
        delta = percent = None
        if cur is not None and prev is not None:
            delta = Decimal(str(cur)) - Decimal(str(prev))
            percent = growth_rate(Decimal(str(cur)), Decimal(str(prev)))
        rows.append({"group": group, "current": cur, "previous": prev,
                     "change": encode(delta), "change_pct": encode(percent)})
    rows.sort(key=lambda row: (row["change"] is None, Decimal(row["change"] or "0"), row["group"]))
    return {"metric": args.metric.value, "group_by": args.group_by.value,
            "current": args.current.model_dump(mode="json"), "previous": args.previous.model_dump(mode="json"),
            "rows": rows, "note": "Sorted by signed change, ascending; differences do not establish causation."}
