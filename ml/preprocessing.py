"""One stateless feature step and fold-fitted, named column transformations."""

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import FunctionTransformer, OneHotEncoder, StandardScaler

from retainiq.analysis.features import INPUTS, engineer_features
from retainiq.analysis.dataset import SERVICE

BASE_NUM = ["tenure_months", "monthly_charges"]
BASE_CAT = [field for field in INPUTS if field not in BASE_NUM]
DERIVED_NUM = ["contract_commitment", "service_count", "internet_adopted", "charge_per_adopted_service",
               *[f"{name}_adopted" for name in SERVICE]]
DERIVED_CAT = ["tenure_band", "monthly_charge_band", "contract_tenure"]


def feature_frame(frame, engineered=False):
    raw = frame.loc[:, INPUTS].copy()
    if engineered:
        raw = raw.join(engineer_features(raw))
    numerical = BASE_NUM + (DERIVED_NUM if engineered else [])
    categorical = BASE_CAT + (DERIVED_CAT if engineered else [])
    for name in numerical:
        raw[name] = pd.to_numeric(raw[name], errors="raise").astype(float)
    for name in categorical:
        raw[name] = raw[name].astype(object).where(raw[name].notna(), np.nan)
    return raw


def preprocessing(linear):
    number = Pipeline([
        ("impute", SimpleImputer(strategy="median", keep_empty_features=True)),
        ("scale", StandardScaler() if linear else "passthrough"),
    ])
    category = Pipeline([
        ("impute", SimpleImputer(strategy="constant", fill_value="Missing", keep_empty_features=True)),
        ("encode", OneHotEncoder(handle_unknown="ignore", sparse_output=False)),
    ])
    return ColumnTransformer([
        ("num", number, BASE_NUM), ("cat", category, BASE_CAT),
    ], verbose_feature_names_out=True).set_output(transform="pandas")


def configure_features(pipeline, engineered):
    columns = pipeline.named_steps["encode"]
    num, cat = (item[1] for item in columns.transformers)
    # Rebuild specifications through set_params so sklearn cloning sees the configured lists.
    pipeline.set_params(derive__kw_args={"engineered": engineered}, encode__transformers=[
        ("num", num, BASE_NUM + (DERIVED_NUM if engineered else [])),
        ("cat", cat, BASE_CAT + (DERIVED_CAT if engineered else [])),
    ])
    return pipeline


def pipeline_for(estimator, linear=False, engineered=False):
    pipeline = Pipeline([
        ("derive", FunctionTransformer(feature_frame, kw_args={"engineered": engineered})),
        ("encode", preprocessing(linear)),
        ("model", estimator),
    ])
    return configure_features(pipeline, engineered)


def business_columns(pipeline):
    """Return the source field represented by every transformed column."""
    encoder = pipeline.named_steps["encode"]
    (_, _, numeric), (_, cat, categories) = encoder.transformers_[:2]
    return [*numeric, *[name for name, values in zip(categories, cat.named_steps["encode"].categories_)
                         for _ in values]]
