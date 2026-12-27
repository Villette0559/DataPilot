"""Small framework-independent registry; later adapters can wrap it for LLMs/MCP."""
import logging
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from pydantic import BaseModel, ValidationError
from sqlalchemy import Engine, text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.tools.analytics import compare_sales, query_sales
from app.tools.contracts import CompareInput, EmptyInput, MetricInput, QueryInput
from app.tools.semantic import get_metric_definition, get_schema

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class ToolSpec:
    name: str
    description: str
    input_model: type[BaseModel]
    handler: Callable[[Any], dict]


class ToolRegistry:
    def __init__(self) -> None:
        self._tools: dict[str, ToolSpec] = {}

    def register(self, tool: ToolSpec) -> None:
        if tool.name in self._tools:
            raise ValueError(f"Duplicate tool: {tool.name}")
        self._tools[tool.name] = tool

    def schemas(self) -> list[dict]:
        return [{"name": t.name, "description": t.description,
                 "parameters": t.input_model.model_json_schema()}
                for t in self._tools.values()]

    def invoke(self, name: str, arguments: dict) -> dict:
        tool = self._tools.get(name)
        if tool is None:
            return self._error("unknown_tool", "Tool is not registered")
        try:
            args = tool.input_model.model_validate(arguments)
        except ValidationError as exc:
            details = [{"field": ".".join(map(str, e["loc"])), "message": e["msg"]}
                       for e in exc.errors(include_input=False, include_context=False, include_url=False)]
            return self._error("invalid_arguments", "Tool input validation failed", details)
        try:
            return {"ok": True, "data": tool.handler(args), "error": None}
        except SQLAlchemyError:
            logger.warning("Database execution failed for tool %s", name)
            return self._error("database_error", "Database query failed; check reader connection and schema")
        except Exception:
            logger.error("Unexpected failure in tool %s", name)
            return self._error("execution_error", "Tool execution failed")

    @staticmethod
    def _error(code: str, message: str, details: list | None = None) -> dict:
        return {"ok": False, "data": None,
                "error": {"code": code, "message": message, "details": details or []}}


def build_registry(engine: Engine) -> ToolRegistry:
    """Inject the sales reader engine; caller owns engine lifetime."""
    def db_handler(func):
        def run(args):
            with Session(engine) as session, session.begin():
                if engine.dialect.name == "postgresql":
                    session.execute(text("SET TRANSACTION READ ONLY, ISOLATION LEVEL REPEATABLE READ"))
                    session.execute(text("SET LOCAL statement_timeout = '5s'"))
                return func(session, args)
        return run

    registry = ToolRegistry()
    registry.register(ToolSpec("get_schema", "Get curated sales schema and business rules", EmptyInput, get_schema))
    registry.register(ToolSpec("get_metric_definition", "Get sales metric definitions", MetricInput, get_metric_definition))
    registry.register(ToolSpec("query_sales", "Aggregate completed sales for a date interval and allowed dimension", QueryInput, db_handler(query_sales)))
    registry.register(ToolSpec("compare_sales", "Compare two non-overlapping periods by signed change and percent", CompareInput, db_handler(compare_sales)))
    return registry
