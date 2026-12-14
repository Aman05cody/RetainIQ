"""Public Phase 6 request and response contracts."""

from datetime import datetime
from typing import Annotated, Literal
from uuid import UUID

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StrictFloat,
    StrictInt,
    StrictStr,
    model_validator,
)


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid")


Category = Annotated[StrictStr, Field(min_length=1, max_length=100)]
Ref = Annotated[str, Field(pattern=r"^(?:[0-9a-fA-F-]{36}|[0-9a-f]{24})$")]
Money = Annotated[
    StrictFloat | StrictInt, Field(ge=0, le=999999999999.99, allow_inf_nan=False)
]
Probability = Annotated[float, Field(ge=0, le=1, allow_inf_nan=False)]


class Features(Input):
    tenure_months: Annotated[StrictInt, Field(ge=0, le=2147483647)] | None = None
    monthly_charges: Money | None = None
    contract: Category | None = None
    phone_service: Category | None = None
    multiple_lines: Category | None = None
    internet_service: Category | None = None
    online_security: Category | None = None
    online_backup: Category | None = None
    device_protection: Category | None = None
    tech_support: Category | None = None
    streaming_tv: Category | None = None
    streaming_movies: Category | None = None


class Case(Features):
    customer_id: Annotated[str, Field(min_length=1, max_length=128)] | None = None


class Filters(Input):
    limit: int = Field(default=25, ge=1, le=100)
    offset: int = Field(default=0, ge=0, le=10_000)
    sort: Literal["id", "tenure", "charges", "risk", "priority"] = "id"
    desc: bool = False
    search: str | None = Field(
        default=None, max_length=64, pattern=r"^[A-Za-z0-9\- ]+$"
    )
    import_id: UUID | None = None
    risk_category: Literal["low", "moderate", "high", "critical"] | None = None
    segment_id: str | None = Field(default=None, pattern=r"^S[0-9]{2}$")
    contract: Category | None = None
    value_tier: Literal["low", "standard", "high", "premium", "unknown"] | None = None
    internet_service: Category | None = None
    min_tenure: int | None = Field(default=None, ge=0, le=2147483647)
    max_tenure: int | None = Field(default=None, ge=0, le=2147483647)
    min_charge: float | None = Field(default=None, ge=0, allow_inf_nan=False)
    max_charge: float | None = Field(default=None, ge=0, allow_inf_nan=False)

    @model_validator(mode="after")
    def ordered(self):
        if (
            self.min_tenure is not None
            and self.max_tenure is not None
            and self.min_tenure > self.max_tenure
        ) or (
            self.min_charge is not None
            and self.max_charge is not None
            and self.min_charge > self.max_charge
        ):
            raise ValueError("Range lower limits cannot exceed the upper limits.")
        return self


class MapQuery(Filters):
    points: int = Field(default=400, ge=1, le=1500)


class PriorityQuery(Filters):
    mode: Literal["propensity", "exposure", "protect", "balanced", "capacity"] = (
        "exposure"
    )
    capacity: int = Field(default=100, ge=0, le=1000)


class RecommendationQuery(Filters):
    limit: int = Field(default=8, ge=1, le=12)


class CustomerCreate(Input):
    source_key: str = Field(
        min_length=1, max_length=96, pattern=r"^[A-Za-z0-9][A-Za-z0-9 ._-]*$"
    )
    features: Features


class Customer(BaseModel):
    customer_ref: str
    import_id: UUID | None = None
    features: Features
    observed_churn: bool | None = None
    total_charges: float | None = None
    currency_code: str | None = None
    propensity: Probability | None = None
    risk_category: str | None = None
    value_tier: str | None = None
    segment_id: str | None = None
    exposure_proxy: float | None = None
    priority_rank: int | None = None


class CustomerPage(BaseModel):
    items: list[Customer]
    offset: int
    limit: int
    next_offset: int | None
    demo: bool


class Contribution(BaseModel):
    feature: str
    value: float


class Explanation(BaseModel):
    scale: str
    baseline: float
    raw_output: float
    positive: list[Contribution]
    negative: list[Contribution]
    all_contributions: dict[str, float]
    summary: str
    max_batch_additivity_residual: float


class Prediction(BaseModel):
    customer_id: str | None = None
    prediction_id: UUID | None = None
    import_id: UUID | None = None
    churn_probability: Probability
    predicted_class: Literal[0, 1]
    risk_category: Literal["low", "moderate", "high", "critical"]
    decision_threshold: Probability
    model_version: str
    prediction_timestamp: datetime
    calibration: str
    scope: Literal["benchmark_churn_propensity"]
    prediction_horizon_days: None = None
    warnings: list[str]
    explanation: Explanation | None = None


class Single(Input):
    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "features": {
                        "customer_id": "illustrative-input",
                        "tenure_months": 24,
                        "monthly_charges": 62.4,
                        "contract": "Month-to-month",
                        "internet_service": "DSL",
                    },
                    "explain": False,
                }
            ]
        },
    )
    features: Case
    explain: bool = False


class Batch(Input):
    records: list[Case] | None = Field(default=None, min_length=1, max_length=256)
    customer_refs: list[Ref] | None = Field(default=None, min_length=1, max_length=256)
    explain: bool = False
    persist: bool = False

    @model_validator(mode="after")
    def exactly_one(self):
        if (self.records is None) == (self.customer_refs is None):
            raise ValueError("Supply records or customer_refs.")
        if self.persist and self.customer_refs is None:
            raise ValueError("Only workspace customer references can be persisted.")
        if self.explain and len(self.records or self.customer_refs) > 32:
            raise ValueError("Batch explanation is limited to 32 records.")
        return self


class ItemError(BaseModel):
    code: str
    message: str
    field: str | None = None


class BatchError(BaseModel):
    error: ItemError


class Predictions(BaseModel):
    items: list[Prediction | BatchError]


class FileReport(Input):
    kind: Literal["customers", "predictions", "analytics", "churn", "segments", "exposure", "retention", "model"] = "analytics"
    format: Literal["csv", "json", "pdf"] = "json"
    filters: Filters = Field(default_factory=Filters)


class Job(BaseModel):
    id: UUID
    status: Literal["queued", "running", "completed", "failed", "cancelled"]
    kind: str
    attempts: int
    created_at: datetime
    updated_at: datetime
    result: dict | None = None
    error_code: str | None = None


class ReportRecord(BaseModel):
    id: UUID
    kind: str
    format: str
    created_at: datetime
    expires_at: datetime


class Budget(Input):
    budget: float = Field(default=1200, ge=0, le=1e12, allow_inf_nan=False)
    capacity: int = Field(default=100, ge=0, le=1000)
    cost: float = Field(default=12, ge=0, le=1e12, allow_inf_nan=False)
    effectiveness: Probability = 0.15
    months: int = Field(default=6, ge=1, le=120)
    margin: Probability = 0.60
    monthly_discount: Probability = 0.01
    monthly_survival: Probability = 0.95
    min_propensity: Probability = 0.30
    retained_proxy_only: bool = True
    filters: Filters = Field(default_factory=Filters)


class WhatIf(Input):
    customer_ref: Ref | None = None
    features: Features | None = None
    changes: Features
    explain: bool = True
    financial_assumptions: Budget | None = None

    @model_validator(mode="after")
    def source(self):
        if (self.customer_ref is None) == (self.features is None):
            raise ValueError("Supply a customer reference or feature record.")
        if (
            not self.changes.model_fields_set
            or "tenure_months" in self.changes.model_fields_set
        ):
            raise ValueError(
                "Change only actionable subscription, package or price inputs."
            )
        return self


class WhatIfResult(BaseModel):
    original: Prediction
    modified: Prediction
    probability_delta: float
    original_exposure_proxy: float | None
    modified_exposure_proxy: float | None
    contribution_deltas: dict[str, float]
    financial_scenario: dict | None = None
    applied_modifications: dict
    warnings: list[str]
    scope: str


class SnapshotAnalytics(BaseModel):
    metric_scope: str
    unit: str
    currency_code: None = None
    history: str
    import_id: UUID | None = None
    run_id: UUID | None = None
    model_version: str | None
    segmentation_version: str | None = None
    demo: bool
    metrics: dict
    groups: list[dict] = Field(default_factory=list)


class Customer360Response(BaseModel):
    customer: Customer
    demo: bool
    latest_prediction: Prediction | None = None
    model_version: str | None = None
    segmentation_version: str | None = None
    recommendation: dict | None = None
    explanation: Explanation | None = None
    unavailable: list[str]
    warnings: list[str]


class Projection(BaseModel):
    pc1: float
    pc2: float
    pc3: float
    segment_id: str
    segmentation_version: str
    warnings: list[str] = Field(default_factory=list)


class MapResult(BaseModel):
    schema_version: str
    demo: bool
    total: int
    sample_count: int
    segmentation_version: str
    explained_variance_ratio: list[float]
    points: list[dict]
    segments: list[dict]
    coordinate_ranges: dict


class ModelMetadata(BaseModel):
    version: str
    family: str
    data_sha256: str
    calibration: str
    threshold: float
    feature_set: str
    limitations: list[str]
