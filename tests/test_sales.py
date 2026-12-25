from datetime import date
from decimal import Decimal

import pytest
from sqlalchemy import func, inspect, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db.base import Base
from app.db.session import make_engine
from app.sales.metrics import growth_rate, sales_by_region
from app.sales.models import Customer, Order, OrderItem, Product, Region
from app.sales.seed import seed_sales


@pytest.fixture
def db():
    engine = make_engine('sqlite://')
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        yield session
    engine.dispose()


def test_seed_counts_and_refuses_duplicate(db):
    assert seed_sales(db) == {'regions': 4, 'customers': 40, 'products': 8, 'orders': 660, 'order_items': 1320}
    db.commit()
    assert db.scalar(select(func.count()).select_from(Order)) == 660
    assert db.scalar(select(func.count()).select_from(OrderItem)) == 1320
    with pytest.raises(ValueError, match='not empty'):
        seed_sales(db)
    assert db.scalar(select(func.count()).select_from(Order)) == 660


def test_seed_east_decline(db):
    seed_sales(db)
    q3 = sales_by_region(db, date(2025, 7, 1), date(2025, 10, 1))
    q4 = sales_by_region(db, date(2025, 10, 1), date(2026, 1, 1))
    assert len(q3) == len(q4) == 4
    assert sum(q3.values()) == Decimal('1378200.00')
    assert sum(q4.values()) == Decimal('1137200.00')
    assert growth_rate(sum(q4.values()), sum(q3.values())) == Decimal('-17.49')
    assert q4['华东'] < q3['华东']
    assert sum(q4.values()) < sum(q3.values())
    changes = {name: q4[name] - q3[name] for name in q3}
    assert min(changes, key=changes.get) == '华东'


def small_dataset(db):
    db.add(Region(id=1, name='East'))
    db.add(Product(id=1, name='Widget', category='Test'))
    db.flush()
    db.add(Customer(id=1, name='Alice', region_id=1))
    db.flush()
    for id_, day, status in [(1, date(2025, 7, 1), 'completed'), (2, date(2025, 9, 30), 'completed'), (3, date(2025, 10, 1), 'completed'), (4, date(2025, 8, 1), 'pending'), (5, date(2025, 8, 2), 'cancelled')]:
        db.add(Order(id=id_, customer_id=1, order_date=day, status=status))
        db.flush()
        db.add(OrderItem(order_id=id_, product_id=1, quantity=2, unit_price=Decimal('12.50')))
    db.flush()


def test_metric_status_and_date_boundaries(db):
    small_dataset(db)
    assert sales_by_region(db, date(2025, 7, 1), date(2025, 10, 1)) == {'East': Decimal('50.00')}
    assert sales_by_region(db, date(2025, 10, 1), date(2026, 1, 1)) == {'East': Decimal('25.00')}
    assert sales_by_region(db, date(2024, 1, 1), date(2025, 1, 1)) == {}
    with pytest.raises(ValueError):
        sales_by_region(db, date(2025, 1, 1), date(2025, 1, 1))


@pytest.mark.parametrize('current,previous,expected', [('75','100','-25.00'), ('120','100','20.00'), ('0','100','-100.00'), ('1','0',None)])
def test_growth_rate(current, previous, expected):
    assert growth_rate(Decimal(current), Decimal(previous)) == (Decimal(expected) if expected is not None else None)


@pytest.mark.parametrize('quantity,price', [(0,'1'), (1,'-1')])
def test_invalid_line(db, quantity, price):
    small_dataset(db)
    row = db.get(OrderItem, (1, 1))
    row.quantity = quantity
    row.unit_price = Decimal(price)
    with pytest.raises(IntegrityError):
        db.flush()
    db.rollback()


def test_foreign_key(db):
    db.add(Customer(name='Orphan', region_id=999))
    with pytest.raises(IntegrityError):
        db.flush()
    db.rollback()


def test_invalid_order_status(db):
    small_dataset(db)
    db.get(Order, 1).status = 'unknown'
    with pytest.raises(IntegrityError):
        db.flush()
    db.rollback()
