# Lecture 32 · Power BI Power Query DAX and reporting

## Prerequisites

Review SQL joins and group denominators in Lectures 07 and 28.

## Learning objectives

- Explain star schema grain and one-way filtering.
- Reconcile a context-aware DAX metric with Python and SQL.

## Concepts and terminology

Power Query prepares sources at refresh and assigns types. DAX measures are evaluated at query time under visual, slicer and relationship filters. A fact row describes a defined observation or scenario. A dimension describes a slice such as customer, contract or segment. Establish fact grain and key uniqueness before creating relationships.

Relationships run one way outward from dimensions to facts. Common dimension keys filter different facts without joining fact tables and duplicating amounts. Distinguish the observed label fact from modeled exposure and scenario results. No source event history supports a date dimension or time intelligence.

The Windows Power BI Desktop guide specifies related tables, transformations, measures, six pages and the theme. The Linux reconciliation proves the source exports and computed metrics; authoring/rendering remains an external test.

## Formula or engineering rule

Observed churn proportion = COUNT(observed = true) / (COUNT(observed = true) + COUNT(observed = false)). DAX DIVIDE returns blank when a denominator is zero.

## Worked example

The governed benchmark has 1,869 observed churned out of 7,043 known labels, or 26.536987%. In a visual filtered to contract, both counts recalculate for that contract. Row-level DAX must never average precomputed subgroup proportions.

## Read the RetainIQ implementation

Open [powerbi/measures.dax](../../../powerbi/measures.dax#L2), lines 2–17. This excerpt is from the repository and may rely on surrounding definitions. Read the linked implementation before copying it.

```dax
Total Customers = DISTINCTCOUNT(DimCustomer[customer_ref])

Observed Churned Customers =
    CALCULATE(COUNTROWS(FactPrediction), FILTER(FactPrediction, FactPrediction[observed_churn] == TRUE()))

Observed Retained Customers =
    CALCULATE(COUNTROWS(FactPrediction), FILTER(FactPrediction, FactPrediction[observed_churn] == FALSE()))

Known Outcome Count = [Observed Churned Customers] + [Observed Retained Customers]

Observed Churn Proportion = DIVIDE([Observed Churned Customers], [Known Outcome Count])

Average Monthly Charges = AVERAGE(FactCustomerFinancial[monthly_charges])

Recorded Monthly Charges = SUM(FactCustomerFinancial[monthly_charges])

```

1. DISTINCTCOUNT uses the governed customer dimension for portfolio cardinality.
2. FILTER selects explicit known labels; == prevents blank from being treated as false.
3. Both counts honor the active relationship/filter context.
4. The known-outcome measure assembles a correct denominator.
5. DIVIDE evaluates safely and charge metrics aggregate the financial fact at its declared grain.

The companion guide explains the adjacent workflow and its assumptions. [powerbi/README.md](../../../powerbi/README.md)

## Workflow

```mermaid
flowchart LR
    N0["Governed versioned CSVs"] --> N1
    N1["Power Query types"] --> N2
    N2["Star schema"] --> N3
    N3["DAX filter context"] --> N4
    N4["Power BI visual"]
```

## Common mistakes

- Configuring bidirectional fact-to-fact relationships to make a slicer appear to work.
- Including blank outcomes in the retained count.

## Debugging

Run the reconciliation script and compare unfiltered DAX on Windows first. Then apply a single segment filter and verify row cardinality, strict booleans and direction on each relationship.

## Practice

Construct a three-row fixture with true, false and blank. Predict the churn measure and explain which count from the metric card should accompany it.

### Solution and how to verify it

Known outcomes equal two and the share is 50%. Display the count of two next to the share, while total customers for three distinct customers remains three.

## Interview questions

**When should you use a measure instead of a calculated column?**

Use a measure when a calculation depends on filters or aggregation selected at query time.

**How would you handle a genuine time axis in a later version?**

Define snapshot or event grain and use only genuine dates with a validated date dimension and cohort definitions.

## Quick revision

Power Query shapes the model, dimensions filter facts, and DAX measures calculate in context.
