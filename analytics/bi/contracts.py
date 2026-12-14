"""Typed offline BI contracts shared by reports and future adapters."""

from dataclasses import dataclass
from math import isfinite
from typing import Literal, TypedDict

Risk = Literal["low", "moderate", "high", "critical"]
PriorityMode = Literal["propensity", "exposure", "protect", "balanced", "capacity"]


@dataclass(frozen=True)
class Filters:
    segment: tuple[str, ...] = ()
    risk: tuple[str, ...] = ()
    contract: tuple[str, ...] = ()
    value: tuple[str, ...] = ()
    internet: tuple[str, ...] = ()
    min_tenure: int = 0
    max_tenure: int | None = None

    def __post_init__(self):
        if self.min_tenure < 0 or self.max_tenure is not None and self.max_tenure < self.min_tenure:
            raise ValueError("Specify a nonnegative ordered tenure range.")


@dataclass(frozen=True)
class Scenario:
    budget: float = 1200
    capacity: int = 100
    cost: float = 12
    effectiveness: float = .15
    months: int = 6
    margin: float = .60
    monthly_discount: float = .01
    monthly_survival: float = .95
    min_propensity: float = .30
    retained_proxy_only: bool = True

    def __post_init__(self):
        from decimal import Decimal

        for value in (self.budget, self.cost):
            if isinstance(value, bool) or not isfinite(value) or not 0 <= value <= 1e12:
                raise ValueError("Budget and cost must be finite nonnegative planning amounts.")
            if Decimal(str(value)) * 100 % 1:
                raise ValueError("Budget and intervention cost support at most two decimals.")
        for value in (self.effectiveness, self.margin, self.monthly_survival, self.min_propensity):
            if not isfinite(value) or not 0 <= value <= 1:
                raise ValueError("Effectiveness, margin, survival and propensity settings are proportions.")
        if (type(self.months) is not int or not 1 <= self.months <= 120
                or type(self.capacity) is not int or self.capacity < 0
                or not isfinite(self.monthly_discount) or not 0 <= self.monthly_discount <= 1):
            raise ValueError("Use 1–120 integer months, nonnegative integer capacity and discount from 0 to 1.")


class MapPoint(TypedDict):
    customer_ref: str
    pc1: float
    pc2: float
    pc3: float
    segment_id: str
    segment_name: str
    propensity: float
    risk_category: Risk
    monthly_charges: float
    tenure_months: int
    contract: str
    value_tier: str
    internet_service: str


class Recommendation(TypedDict):
    action: str
    reason: str
    customer_attributes: dict
    explanation: dict
    priority: str
    assumptions: str
    limitations: str
    human_review_required: bool


class Customer360Record(TypedDict):
    customer_ref: str
    model_version: str
    segmentation_version: str
    profile: dict
    subscription: dict
    financials: dict
    observed_churn: bool | None
    propensity: float
    risk_category: Risk
    explanation: dict | None
    priority: dict
    recommendation: Recommendation
    unavailable: list[str]
    warnings: list[str]


class LookupErrorResult(TypedDict):
    customer_ref: str
    error: dict
