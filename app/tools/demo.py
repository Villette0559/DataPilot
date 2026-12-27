"""Run tools directly without an LLM: python -m app.tools.demo"""
import json

from app.db.session import reader_engine
from app.tools.registry import build_registry


def main() -> None:
    engine = reader_engine()
    try:
        registry = build_registry(engine)
        result = registry.invoke("compare_sales", {"previous": {"start": "2025-07-01", "end": "2025-10-01"}, "current": {"start": "2025-10-01", "end": "2026-01-01"}, "group_by": "region", "metric": "revenue"})
        print(json.dumps(result, ensure_ascii=False, indent=2))
        if not result["ok"]:
            raise SystemExit(1)
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
