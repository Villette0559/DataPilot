"""Read-only verification against the demo PostgreSQL role."""
from datetime import date
from sqlalchemy import func, select, text
from sqlalchemy.orm import Session
from app.db.session import reader_engine
from app.sales.models import Customer, Order, OrderItem, Product, Region
from app.sales.metrics import growth_rate, sales_by_region


def main() -> None:
    engine = reader_engine()
    try:
        with Session(engine) as session:
            if engine.dialect.name == "postgresql":
                role, readonly = session.execute(text("SELECT current_user, current_setting('transaction_read_only')")).one()
                print(f"role={role}; transaction_read_only={readonly}")
                if readonly != "on":
                    raise RuntimeError("Reader transaction is not read-only")
                for table in ("regions", "customers", "products", "orders", "order_items"):
                    can_select, can_write = session.execute(text("SELECT has_table_privilege(current_user, :t, 'SELECT'), has_table_privilege(current_user, :t, 'INSERT, UPDATE, DELETE, TRUNCATE, TRIGGER, REFERENCES')"), {"t": table}).one()
                    if not can_select or can_write:
                        raise RuntimeError(f"Unexpected table permissions: {table}")
            counts = {m.__tablename__: session.scalar(select(func.count()).select_from(m)) for m in (Region, Customer, Product, Order, OrderItem)}
            print(counts)
            if counts != {"regions": 4, "customers": 40, "products": 8, "orders": 660, "order_items": 1320}:
                raise RuntimeError("Unexpected demo row counts")
            q3 = sales_by_region(session, date(2025, 7, 1), date(2025, 10, 1))
            q4 = sales_by_region(session, date(2025, 10, 1), date(2026, 1, 1))
            print("Q3:", q3, "total:", sum(q3.values()))
            print("Q4:", q4, "total:", sum(q4.values()))
            print("QoQ %:", growth_rate(sum(q4.values()), sum(q3.values())))
            print("Demo verification passed")
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
