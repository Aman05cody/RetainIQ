# IBM Telco data dictionary

Source grain is one pseudonymous customer per published CSV record. The [machine-readable schema](../backend/retainiq/data/telco.schema.json) pins the exact header, types, allowed categories and source checksum. The source has 21 columns. The identifier and outcome are excluded as predictors, leaving 19 candidate source attributes before fairness, leakage and availability review.

In this table **required** means an invalid or missing value excludes that row. **Snapshot** means present in the source with no independently verified prediction-time cutoff. **Verify** means use for future modeling only after establishing a genuine pre-outcome cutoff. All spending values are in source charge units with unknown currency.

| Source → cleaned column | Class and description | Type, unit and values | Missing policy | Business and ML relevance, prediction-time availability and leakage |
| --- | --- | --- | --- | --- |
| `customerID` → `source_customer_key` | Identifier for source record matching | String, 4 digits, dash, 5 uppercase letters | Required | Stable per source and tenant. Exclude from models to prevent memorization. Available for linkage at ingestion. |
| `gender` → `gender` | Demographic gender category | Category, Female or Male | Required | Fairness and descriptive grouping. Sensitive and limited categories. Snapshot, restrict model use. |
| `SeniorCitizen` → `senior_citizen` | Demographic senior indicator | Integer flag, 0 or 1 | Required | Equity measurement. Potential sensitive proxy, snapshot only. |
| `Partner` → `partner` | Demographic partner flag | Category, Yes or No | Required | Descriptive grouping. Sensitive household proxy, snapshot only. |
| `Dependents` → `dependents` | Demographic dependents flag | Category, Yes or No | Required | Descriptive grouping. Sensitive household proxy, snapshot only. |
| `tenure` → `tenure_months` | Historical behavior, reported service duration | Nonnegative integer, months | Required | Lifecycle comparison and possible stability signal. Verify whether measured at churn or before scoring. Contains no start date. |
| `PhoneService` → `phone_service` | Service adoption, phone subscription | Category, Yes or No | Required | Bundling and adoption. Verify service state before outcome. |
| `MultipleLines` → `multiple_lines` | Service adoption, additional phone lines | Category, Yes, No, or No phone service | Required | Bundling and service depth. Structural ineligibility is valid. Verify timing. |
| `InternetService` → `internet_service` | Subscription attribute, connection type | Category, DSL, Fiber optic, or No | Required | Product mix. Verify pre-outcome availability and avoid using cancellations recorded after cutoff. |
| `OnlineSecurity` → `online_security` | Service adoption, security add-on | Category, Yes, No, or No internet service | Required | Security adoption among internet accounts. Verify timing. |
| `OnlineBackup` → `online_backup` | Service adoption, backup add-on | Category, Yes, No, or No internet service | Required | Backup adoption and bundle depth. Verify timing. |
| `DeviceProtection` → `device_protection` | Service adoption, protection add-on | Category, Yes, No, or No internet service | Required | Protection uptake. Verify timing. |
| `TechSupport` → `tech_support` | Service adoption, technical support add-on | Category, Yes, No, or No internet service | Required | Support subscription uptake. This field gives no ticket count. Verify timing. |
| `StreamingTV` → `streaming_tv` | Service adoption, television streaming | Category, Yes, No, or No internet service | Required | Streaming uptake. This field gives no viewing volume. Verify timing. |
| `StreamingMovies` → `streaming_movies` | Service adoption, movie streaming | Category, Yes, No, or No internet service | Required | Streaming bundle depth. Verify timing. |
| `Contract` → `contract` | Subscription attribute, contract term | Category, Month-to-month, One year, or Two year | Required | Churn comparison across contract terms. Verify whether the reported term predates outcome. |
| `PaperlessBilling` → `paperless_billing` | Financial attribute, billing preference | Category, Yes or No | Required | Billing adoption. Verify preference at the cutoff. |
| `PaymentMethod` → `payment_method` | Financial attribute, payment category | Category, Bank transfer (automatic), Credit card (automatic), Electronic check, or Mailed check | Required | Billing segmentation. This field has no payment credentials. Verify pre-outcome method. |
| `MonthlyCharges` → `monthly_charges` | Financial attribute, reported monthly charge | Nonnegative decimal, 2 fractional digits, charge units per month | Required | Charge distribution and descriptive exposure. Verify timing and currency before monetary prediction. |
| `TotalCharges` → `total_charges` | Financial attribute, reported cumulative charges | Nonnegative decimal, 2 fractional digits, charge units | NULL permitted only at tenure zero | Customer value proxy. High timing risk from post-cutoff or final charges. No default imputation. |
| `Churn` → `observed_churn` | Target, publisher label | Boolean in storage, source Yes or No | Required | Label only. No observed timestamp or verified horizon exists. Exclude from features. |

ETL adds a positive CSV record ordinal `source_row` for lineage, distinct from customer identity. PostgreSQL adds internal UUIDs and ingestion timestamps. `feature_as_of`, `observed_at` and `currency_code` remain NULL for this benchmark. Predictions carry their own explicit horizon, timestamp, model version and probability in a separate table.
