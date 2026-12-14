# Lecture 28 · Dashboard state API integration and visualization

## Prerequisites

Review Lecture 27 and know the difference between an observed proportion and predicted propensity.

## Learning objectives

- Keep reproducible dashboard state in the URL.
- Pair visual summaries with comparable denominators and accessible tables.

## Concepts and terminology

Persistent query parameters make a filter sharable and give browser back/forward navigation meaningful history. The no-store server API client fetches private scoped results without sharing cache entries. UI-only interactions such as point hover belong in client memory.

A KPI needs a population and definition. A bar makes cross-group comparisons easy; a table lets keyboard and screen-reader users inspect precise values. Use a histogram to describe score distribution, with fixed bin boundaries when comparing views. Put units and selected filters in export metadata.

Loading means a response is still pending, empty means a valid query returned no results, and an error means the requested result could not be constructed. Treat each as a different decision for the reader.

## Formula or engineering rule

With known outcomes, group observed churn share equals observed churn count divided by that group's known-outcome count. Display an unavailable result for a zero denominator.

## Worked example

For two illustrative groups, A has 9 churned out of 30 and B 20 out of 100. A has larger observed churn share at 30% versus 20%, while B has more churned customers. The combined share is 29/130 ≈ 22.31%, not the mean of 30% and 20%.

## Read the RetainIQ implementation

Open [frontend/src/lib/workspace/filters.ts](../../../frontend/src/lib/workspace/filters.ts#L9), lines 9–32. This excerpt is from the repository and may rely on surrounding definitions. Read the linked implementation before copying it.

```typescript
export function readFilters(query: Query): CustomerFilters {
  const get = (name: string) => first(query, name);
  const bounded = (name: string, maximum: number) => {
    const raw = get(name);
    if (!raw || !/^\d+(?:\.\d+)?$/.test(raw)) return;
    const value = Number(raw);
    if (Number.isFinite(value) && value <= maximum) return value;
  };
  const search = get("search");
  const segment = get("segment_id");
  let lo = bounded("min_charge", 1e12),
    hi = bounded("max_charge", 1e12);
  if (lo !== undefined && hi !== undefined && lo > hi) [lo, hi] = [hi, lo];
  return {
    limit: 25,
    offset: Math.floor(bounded("offset", 10000) ?? 0),
    search: search && /^[\w -]{1,64}$/.test(search) && !search.includes("_") ? search : undefined,
    contract: contracts.find((value) => value === get("contract")),
    segment_id: segment && /^S[0-9]{2}$/.test(segment) ? segment : undefined,
    risk_category: risks.find((value) => value === get("risk_category")),
    value_tier: (["low", "standard", "high", "premium", "unknown"] as const).find(
      (value) => value === get("value_tier"),
    ),
    sort: (["id", "tenure", "charges", "risk", "priority"] as const).find(
```

1. The first lines read only scalar query input and admit a bounded non-negative decimal.
2. A bad numeric string yields no numeric filter.
3. The range endpoints are normalized if the user entered them backward.
4. The returned search, contract and segment values use constrained formats and allowlists.
5. Fixed page size and bounded offsets keep the response predictable.

The companion guide explains the adjacent workflow and its assumptions. [docs/learning/PHASE_08_ENTERPRISE_APPLICATION.md](../../../docs/learning/PHASE_08_ENTERPRISE_APPLICATION.md)

## Workflow

```mermaid
flowchart LR
    N0["Filter form"] --> N1
    N1["Query parameters"] --> N2
    N2["Typed filter parser"] --> N3
    N3["Scoped API"] --> N4
    N4["Chart and tabular labels"]
```

## Common mistakes

- Averaging group percentages without denominators.
- Showing cached tenant A data after switching to tenant B.

## Debugging

Copy the query string, compare the route's parsed values to the API parameters and check filtered totals. Test empty and error responses independently on desktop and at a narrow viewport.

## Practice

Read the parser and predict the resulting charge range for min_charge=80 and max_charge=20. Propose one title and denominator for a churn comparison chart.

### Solution and how to verify it

The parser swaps the endpoints to 20–80. Use Observed churn share by contract with a known-outcome denominator for each displayed contract. Retain an explicit count or accessible table.

## Interview questions

**When is browser state preferable to URL state?**

Use browser state for transient display interactions, such as the tooltip under a pointer.

**Why include both volume and share on a churn dashboard?**

The same share can represent very different affected customer counts, and operations may need to plan for volume.

## Quick revision

Validate filters in layers, name the calculation and its population, preserve accessibility, and distinguish response states.
