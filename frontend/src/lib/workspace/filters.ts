import type { CustomerFilters } from "@/lib/api/platform";
import { risks } from "@/components/workspace/primitives";

export type Query = Record<string, string | string[] | undefined>;
export const first = (query: Query, key: string) =>
  typeof query[key] === "string" ? query[key] : undefined;
const contracts = ["Month-to-month", "One year", "Two year"];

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
      (value) => value === get("sort"),
    ),
    desc: get("desc") === "true",
    min_charge: lo,
    max_charge: hi,
    min_tenure: Math.floor(bounded("min_tenure", 2147483647) ?? 0) || undefined,
  };
}
export function queryString(values: Record<string, unknown>) {
  return new URLSearchParams(
    Object.entries(values).flatMap(([key, value]) =>
      value === null || value === undefined || value === "" ? [] : [[key, String(value)]],
    ),
  ).toString();
}
