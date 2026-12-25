"""Reference metrics for future Agent evaluation, not an Agent tool yet."""
from datetime import date
from decimal import Decimal
from sqlalchemy import func, select
from sqlalchemy.orm import Session
from app.sales.models import Customer, Order, OrderItem, Region


def sales_by_region(session: Session, start: date, end: date) -> dict[str, Decimal]:
    """Completed order line revenue (CNY), interval [start, end)."""
    if start >= end:
        raise ValueError("start must precede end")
    stmt = (select(Region.name, func.sum(OrderItem.quantity * OrderItem.unit_price))
            .select_from(OrderItem).join(Order, Order.id == OrderItem.order_id)
            .join(Customer, Customer.id == Order.customer_id)
            .join(Region, Region.id == Customer.region_id)
            .where(Order.status == "completed", Order.order_date >= start, Order.order_date < end)
            .group_by(Region.name).order_by(Region.name))
    return {name: Decimal(value).quantize(Decimal("0.01")) for name, value in session.execute(stmt)}


def growth_rate(current: Decimal, previous: Decimal) -> Decimal | None:
    """Percent change; undefined when previous is zero."""
    if previous == 0:
        return None
    return ((current - previous) / previous * 100).quantize(Decimal("0.01"))
