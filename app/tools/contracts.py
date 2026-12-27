"""Model-independent tool input contracts."""
from datetime import date
from enum import StrEnum
from typing import Self

from pydantic import BaseModel, ConfigDict, Field, model_validator


class ToolInput(BaseModel):
    model_config = ConfigDict(extra="forbid")


class EmptyInput(ToolInput):
    pass


class Metric(StrEnum):
    REVENUE = "revenue"
    ORDER_COUNT = "order_count"
    SALES_VOLUME = "sales_volume"
    AOV = "aov"


class Dimension(StrEnum):
    TOTAL = "total"
    REGION = "region"
    CATEGORY = "category"
    PRODUCT = "product"
    MONTH = "month"


class MetricInput(ToolInput):
    metric: Metric | None = Field(default=None, description="Omit to list all metrics.")


class DateRange(ToolInput):
    start: date = Field(description="Inclusive ISO date, YYYY-MM-DD")
    end: date = Field(description="Exclusive ISO date, YYYY-MM-DD")

    @model_validator(mode="after")
    def validate_range(self) -> Self:
        if self.start >= self.end:
            raise ValueError("start must precede end")
        if (self.end - self.start).days > 366 * 3:
            raise ValueError("date range must not exceed 1098 days")
        return self


class QueryInput(DateRange):
    metric: Metric = Metric.REVENUE
    group_by: Dimension = Dimension.TOTAL


class CompareInput(ToolInput):
    current: DateRange
    previous: DateRange
    group_by: Dimension = Dimension.REGION
    metric: Metric = Metric.REVENUE

    @model_validator(mode="after")
    def validate_periods(self) -> Self:
        if self.previous.end > self.current.start:
            raise ValueError("previous must end on or before current starts")
        if self.group_by == Dimension.MONTH:
            raise ValueError("month grouping is not supported for period comparison; compare total or another dimension")
        return self
