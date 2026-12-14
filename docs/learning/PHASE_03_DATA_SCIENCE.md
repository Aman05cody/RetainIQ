# Phase 3 learning guide

## Run the experiment

Start in the repository root in Windows PowerShell, with uv and Python 3.11.18 available. The first two data commands are safe to repeat. See [Phase 2 setup](../ETL_PIPELINE.md) if the original data needs to be imported from a local file.

```powershell
Set-Location backend
uv sync --locked --group data --group analysis
uv run --locked --group data python -m retainiq.data.cli acquire
uv run --locked --group data python -m retainiq.data.cli prepare
uv run --locked --group data --group analysis python -m retainiq.analysis.report
uv run --locked --group data --group analysis python -m retainiq.analysis.notebooks
uv run --locked --group data --group analysis pytest
```

For live reconciliation, provision PostgreSQL using the [ETL guide](../ETL_PIPELINE.md), set the authorized operator `DATABASE_URL`, and run this instead of the report command. The same variable enables the actual-analysis reconciliation test. `RETAINIQ_TEST_ADMIN_DSN` enables the Phase 2 local PostgreSQL tests.

```powershell
$env:RETAINIQ_ANALYSIS_IMPORT_ID = $run.import_id
uv run --locked --group data --group analysis python -m retainiq.analysis.report
```

Use the locked backend Python environment as your Jupyter interpreter in VS Code. The command-line notebook runner starts one clean kernel per notebook using that interpreter. Reports and executed notebooks stay under `data/reports/eda/`, figures under `data/reports/figures/`, and split memberships under `data/processed/eda/`. The report and figure outputs require no database connection. The report explicitly marks SQL unverified when no import is requested.

## Explore, summarize, and visualize

EDA means asking structured questions about grain, distribution and relationships before modeling. The first notebook profiles types and cardinality. The second compares missingness, validity and shape, and the third uses univariate, bivariate and multivariate comparisons. One variable describes a distribution, two variables describe a relationship, and several variables can reveal a composition effect.

- The **mean** is Σx/n, the **median** is the sorted middle, and a **mode** is any most-frequent value. The benchmark's mean monthly charge of 64.76 and median 70.35 summarize different properties. See the numeric profile for the first of any tied modes.
- Sample **variance** is Σ(x − mean)²/(n − 1), and standard deviation is its square root. **Skewness** uses the standardized third central moment; **excess kurtosis** uses the standardized fourth moment minus three, with library sample corrections. Recorded cumulative charges show positive skew. Compare median and upper quartile before assuming a normal shape.
- A probability distribution allocates mass or density over outcomes. The outcome bar chart gives empirical class proportions. A histogram allocates observations into bins and a KDE averages local kernels to estimate a smooth shape. A density can suggest shape without establishing the data-generating distribution. Look for bandwidth or binning sensitivity.
- IQR is Q3 − Q1. Flags outside Q1 − 1.5 IQR or Q3 + 1.5 IQR are diagnostic. A z-score is distance from the mean in standard deviations. Its ±3 guideline is weak on skewed, bounded or multimodal data. The benchmark's 11 blank cumulative charges are a zero-tenure pattern. Treat them as missing under the stated contract.
- **Pearson r** is cov(X,Y)/(sX·sY) and summarizes a linear relationship. **Spearman ρ** is Pearson correlation on ranks and measures monotonic association. Compare the two in notebook 03. Use Cramér’s V for categorical association. Arbitrarily converting contract labels to integers before Pearson can create spurious order.
- Matplotlib gives control of axes and exported PNGs. Seaborn adds histograms, KDE, violins and heatmaps. Plotly gives offline hovering and filtering. Read the numerator and denominator of every color cell. See the [visual guide](../VISUALIZATION_GUIDE.md).

## Inference, effect size and common mistakes

The null hypothesis is the baseline model of equality or independence. The alternative specifies what differs. A p-value is the probability, under the null and assumptions, of a result at least as extreme as observed. Alpha is the chosen Type I error tolerance before testing. Type I error rejects a true null. Type II error misses a false null; power is 1 minus its probability. A 95% confidence procedure aims to cover a fixed population parameter 95% of repeated samples under its assumptions.

Notebook 05 uses χ² for contract, payment and eligible support. Fisher exact is available for sparse 2 × 2 groups. Welch t compares arithmetic means with unequal group variances. Mann–Whitney U compares ranks and works for bounded, tied tenure. A difference in rank distributions can reflect shape as well as location. For actual data, median tenure was 10 months among churned customers and 38 months among the retained proxy. Verify the U statistic and rank-biserial effect rather than interpreting U as a median test.

The [statistical guide](../STATISTICAL_ANALYSIS.md) gives formulas, assumptions, and the Holm procedure. The worked [report](../EDA_REPORT.md) gives measured statistics and pointwise intervals. Very small p-values can accompany meaningful confounders. Contract selection, price, tenure and support eligibility could affect the same observed outcome. A comparison of contract groups cannot establish that changing contracts changes churn.

## Financial and customer behaviour work

Summing listed monthly charges gives a descriptive snapshot total in source units. Mean charge divides that sum by the number of observed charges. When sorting charges from highest to lowest, the cumulative curve compares concentration to an equal-share reference. The top quintile is the first ceiling(0.20 × n) records. Charge ties at the cutoff have equal financial weight; profile composition uses source key as a stable tiebreaker. Observed churn-associated charges sum charges among rows with a Yes label. They are not receipts, MRR, financial losses, or predicted exposure.

Notebook 04 checks lifecycle and subscription combinations. An observed group with higher churn can motivate auditing histories, but a predictive segment needs evaluated forward scores. BI uses consistent definitions: the Pandas and PostgreSQL checks reconcile counts, label denominators, and financial sums for the same version. SQL stores exact-decimal charge units; Python aggregates integer cents and uses explicit tolerance for averages.

## Prepare future features

A feature transforms known input into a reusable signal. Read the [feature contract](../FEATURE_ENGINEERING.md) and [training-only notebook](../../notebooks/07_feature_engineering.ipynb). For a record with 65.20 listed units and three adopted services, charge per adopted service is 65.20 ÷ 3. It is an arithmetic bundle indicator, not an item price. Train-fold-only preprocessing prevents information from held-out rows influencing transforms. Time alignment prevents taking future account state when predicting. Stratification preserves the imbalanced label proportions; even then an accuracy-only model can favor the majority. See the [evaluation protocol](../LEAKAGE_PREVENTION.md).

## Exercises and interview checks

| Exercise or question | What to check |
| --- | --- |
| Compare mean, median, histogram and quartiles for charges. Why do they differ? | The mean uses magnitudes, the median uses rank, and the plots reveal shape and clusters. A single summary misses mixture. |
| Compute IQR for tenure and inspect points above its upper fence. Should they be removed? | Calculate from quartiles. A flag alone is insufficient evidence of bad data. |
| Compare the contract heatmap within two tenure bands. Is contract causal? | Inspect group sizes and plan mix. Association within strata alone leaves uncontrolled factors. |
| Why does the support denominator exclude no-internet accounts? | The question is conditional on service eligibility. Pooling ineligible records changes the estimand. |
| Why apply Holm instead of comparing five raw p-values to 0.05? | Multiple tests raise false positives across the family. Holm adjusts decisions while preserving an interpretable single family. |
| When use Welch, U, or Fisher exact? | Use Welch for means under unequal variance, U for rank distributions, and Fisher for sparse two-by-two tables. |
| Compute the Pareto curve or rerun one SQL cohort. Why reconcile? | Differences often come from denominators, filters, cohort grain or currency semantics. |
| What would make the current split unsuitable for product evaluation? | Dates, repeated accounts, future feature observations or a changed target require grouping and time-aware validation. |
