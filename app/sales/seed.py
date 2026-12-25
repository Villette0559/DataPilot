"""Deterministic synthetic sales dataset; refuses to overwrite existing data."""
from datetime import date
from decimal import Decimal
import random

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.session import admin_engine
from app.sales.models import Customer, Order, OrderItem, Product, Region

SEED = 2026
REGIONS = ["华东", "华南", "华北", "西南"]
PRODUCTS = [
    ("笔记本", "电子", 5000), ("显示器", "电子", 1200),
    ("键盘", "电子", 200), ("办公椅", "办公", 800),
    ("办公桌", "办公", 1500), ("台灯", "家居", 100),
    ("收纳柜", "家居", 400), ("床品", "家居", 300),
]


def seed_sales(session: Session) -> dict[str, int]:
    """Caller owns transaction. Intended for a freshly migrated demo database."""
    for model in (Region, Customer, Product, Order, OrderItem):
        if session.scalar(select(func.count()).select_from(model)):
            raise ValueError("Sales tables are not empty; seed refused (no data changed).")
    rng = random.Random(SEED)
    region_rows = [Region(name=name) for name in REGIONS]
    session.add_all(region_rows)
    session.flush()
    groups: dict[int, list[Customer]] = {}
    for region in region_rows:
        groups[region.id] = [Customer(name=f"客户-{region.id}-{n:02d}", region_id=region.id) for n in range(1, 11)]
        session.add_all(groups[region.id])
    products = [Product(name=name, category=category) for name, category, _ in PRODUCTS]
    session.add_all(products)
    session.flush()
    prices = {p.id: Decimal(str(spec[2])) for p, spec in zip(products, PRODUCTS, strict=True)}
    orders = items = 0
    for month in range(7, 13):
        counts = (40 if month <= 9 else 20, 30, 25, 25)
        for region, count in zip(region_rows, counts, strict=True):
            for n in range(count):
                status = "cancelled" if n % 10 == 0 else "pending" if n % 10 == 1 else "completed"
                order = Order(customer_id=rng.choice(groups[region.id]).id,
                              order_date=date(2025, month, rng.randint(1, 28)), status=status)
                session.add(order)
                session.flush()
                for product in rng.sample(products, k=2):
                    session.add(OrderItem(order_id=order.id, product_id=product.id,
                                          quantity=rng.randint(1, 3), unit_price=prices[product.id]))
                    items += 1
                orders += 1
    session.flush()
    return {"regions": len(REGIONS), "customers": 40, "products": len(PRODUCTS), "orders": orders, "order_items": items}


def main() -> None:
    engine = admin_engine()
    try:
        with Session(engine) as session, session.begin():
            counts = seed_sales(session)
        print(counts)
    except ValueError as exc:
        raise SystemExit(str(exc)) from exc
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
