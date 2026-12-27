"""Curated business metadata. Never inspect or expose unrelated DB schemas."""
from app.tools.contracts import EmptyInput, Metric, MetricInput

METRICS = {
    Metric.REVENUE: {"name": "销售额", "definition": "SUM(quantity * unit_price) for completed order lines", "unit": "CNY", "additive_across_groups": True},
    Metric.ORDER_COUNT: {"name": "订单数", "definition": "COUNT(DISTINCT order_id) for completed orders with matching lines", "unit": "orders", "additive_across_groups": False},
    Metric.SALES_VOLUME: {"name": "销量", "definition": "SUM(quantity) for completed order lines", "unit": "items", "additive_across_groups": True},
    Metric.AOV: {"name": "客单价", "definition": "Revenue / distinct completed orders with matching lines; null if no orders", "unit": "CNY/order", "additive_across_groups": False},
}


def get_schema(_: EmptyInput) -> dict:
    return {
        "tables": {
            "regions": {"columns": {"id": "integer PK", "name": "string unique"}},
            "customers": {"columns": {"id": "integer PK", "name": "string", "region_id": "integer FK regions.id"}},
            "products": {"columns": {"id": "integer PK", "name": "string unique", "category": "string"}},
            "orders": {"columns": {"id": "integer PK", "customer_id": "integer FK customers.id", "order_date": "date", "status": "completed | pending | cancelled"}},
            "order_items": {"columns": {"order_id": "integer PK/FK orders.id", "product_id": "integer PK/FK products.id", "quantity": "positive integer", "unit_price": "decimal(12,2), historical CNY price"}},
        },
        "grain": "one order/product pair per order_items row",
        "rules": ["Only completed orders count", "Date intervals are [start, end)", "Use order_items.unit_price, not current product prices", "Region is customer region in this demo", "Synthetic data covers 2025-07 through 2025-12"],
    }


def get_metric_definition(args: MetricInput) -> dict:
    keys = [args.metric] if args.metric is not None else list(Metric)
    return {"metrics": {key.value: dict(METRICS[key]) for key in keys}, "date_interval": "[start, end)", "growth_rate": "(current - previous) / previous * 100; null if previous is zero or undefined", "grouping_note": "Order count and AOV cannot be summed across product/category groups; an order may contain multiple products."}
