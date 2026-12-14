"use client";

import {
  Activity,
  ArrowRight,
  ChartNoAxesCombined,
  CircleHelp,
  Layers3,
  ScanLine,
  Target,
  UserRound,
} from "lucide-react";
import { LazyMotion, domAnimation, m, useReducedMotion } from "motion/react";
import { useEffect, useId, useRef, useState, type FormEvent, type KeyboardEvent } from "react";

import { contracts, defaultPlan, scenarioLimits, type Preview, type View } from "@/lib/preview";
import { PreviewVisual } from "./showcase-visuals";

const tabs = [
  {
    id: "overview",
    label: "Overview",
    icon: Activity,
    title: "Portfolio overview",
    text: "Compare observed churn with model risk across the IBM Telco benchmark.",
  },
  {
    id: "prediction",
    label: "Prediction",
    icon: ScanLine,
    title: "Churn propensity",
    text: "Edit an illustrative feature record to request a fresh score from the calibrated model.",
  },
  {
    id: "explain",
    label: "Explainability",
    icon: CircleHelp,
    title: "What shaped the score?",
    text: "Positive and negative SHAP contributions describe associations on the raw model scale.",
  },
  {
    id: "segments",
    label: "Segments",
    icon: Layers3,
    title: "Customer segments",
    text: "Explore the first two fitted PCA coordinates. The plot preserves relative positions and uses a deterministic sample.",
  },
  {
    id: "profile",
    label: "Customer 360",
    icon: UserRound,
    title: "Customer 360",
    text: "Review a public benchmark profile, its subscription attributes and applicable propensity.",
  },
  {
    id: "exposure",
    label: "Exposure",
    icon: ChartNoAxesCombined,
    title: "Financial exposure",
    text: "The benchmark proxy weights listed monthly charges by propensity. It has no validated revenue-loss horizon.",
  },
  {
    id: "plan",
    label: "Retention",
    icon: Target,
    title: "Retention scenario",
    text: "Adjust cost, capacity, and assumed effectiveness. The scenario estimates contribution within your constraints.",
  },
] as const;

type Result =
  | { status: "loading" }
  | { status: "ready"; value: Preview | null }
  | { status: "error"; error: string };
const initialQueries = {
  prediction: "tenure=24&charge=62&contract=Month-to-month",
  explain: "tenure=24&charge=62&contract=Month-to-month",
};

function PreviewPanel({
  view,
  query,
  onSelectCustomer,
}: {
  view: View;
  query: string;
  onSelectCustomer: (ref: string) => void;
}) {
  const [result, setResult] = useState<Result>({ status: "loading" });
  const [retry, setRetry] = useState(0);
  const reducedMotion = useReducedMotion();

  useEffect(() => {
    const controller = new AbortController();
    const timeout = AbortSignal.timeout(24_000);
    async function load() {
      try {
        const response = await fetch(`/api/public/preview/${view}?${query}`, {
          signal: AbortSignal.any([timeout, controller.signal]),
          cache: "no-store",
        });
        const data: { preview?: Preview | null; error?: string } = await response.json();
        if (!response.ok) throw new Error(data.error ?? "The benchmark preview is unavailable.");
        if (data.preview !== null && data.preview?.kind !== view)
          throw new Error("The preview response could not be read.");
        if (!controller.signal.aborted) setResult({ status: "ready", value: data.preview ?? null });
      } catch (error) {
        if (!controller.signal.aborted) {
          setResult({
            status: "error",
            error: timeout.aborted
              ? "The benchmark request timed out."
              : error instanceof Error
                ? error.message
                : "The benchmark preview is unavailable.",
          });
        }
      }
    }
    void load();
    return () => controller.abort();
  }, [query, view, retry]);

  if (result.status === "loading")
    return (
      <div className="preview-loading" role="status">
        <p>Loading benchmark data…</p>
        <div aria-hidden="true" />
      </div>
    );
  if (result.status === "error") {
    return (
      <div className="preview-message" role="status">
        <p>{result.error}</p>
        <button
          type="button"
          className="site-button button-outlined"
          onClick={() => {
            setResult({ status: "loading" });
            setRetry(retry + 1);
          }}
        >
          Retry preview <ArrowRight size={16} />
        </button>
      </div>
    );
  }
  if (!result.value)
    return (
      <p className="preview-message" role="status">
        No benchmark records are available for this view.
      </p>
    );
  return (
    <LazyMotion features={domAnimation}>
      <m.div
        initial={reducedMotion ? false : { opacity: 0, y: 5 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: reducedMotion ? 0 : 0.22 }}
      >
        <PreviewVisual result={result.value} selectCustomer={onSelectCustomer} />
      </m.div>
    </LazyMotion>
  );
}

export function Showcase({ initial = "overview" }: { initial?: View }) {
  const id = useId();
  const root = useRef<HTMLDivElement>(null);
  const buttons = useRef<Record<string, HTMLButtonElement | null>>({});
  const [view, setView] = useState<View>(initial);
  const [queries, setQueries] = useState<Partial<Record<View, string>>>(initialQueries);
  const [started, setStarted] = useState(false);
  const tab = tabs.find((entry) => entry.id === view)!;
  const query = queries[view] ?? "";

  useEffect(() => {
    if (!root.current) return;
    const observer = new IntersectionObserver(
      ([entry]) => {
        if (entry.isIntersecting) {
          setStarted(true);
          observer.disconnect();
        }
      },
      { rootMargin: "125px" },
    );
    observer.observe(root.current);
    return () => observer.disconnect();
  }, []);

  function handleKeys(event: KeyboardEvent<HTMLButtonElement>, index: number) {
    const directions = { ArrowLeft: -1, ArrowRight: 1 };
    const delta = directions[event.key as keyof typeof directions];
    if (!delta && event.key !== "Home" && event.key !== "End") return;
    event.preventDefault();
    const next =
      event.key === "Home"
        ? 0
        : event.key === "End"
          ? tabs.length - 1
          : (index + delta + tabs.length) % tabs.length;
    setView(tabs[next].id);
    buttons.current[tabs[next].id]?.focus();
  }

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const values = new URLSearchParams();
    for (const [key, value] of new FormData(event.currentTarget))
      if (typeof value === "string") values.set(key, value);
    setQueries((previous) => ({ ...previous, [view]: values.toString() }));
  }

  const values = new URLSearchParams(query);
  return (
    <div className="showcase" ref={root}>
      <div className="showcase-chrome">
        <span>
          <i /> RetainIQ Intelligence
        </span>
        <span className="showcase-source">
          Public benchmark <span className="source-divider">/</span> IBM Telco
        </span>
      </div>
      <div className="showcase-tabs" role="tablist" aria-label="Intelligence previews">
        {tabs.map(({ id: key, label, icon: Icon }, index) => (
          <button
            key={key}
            type="button"
            ref={(element) => {
              buttons.current[key] = element;
            }}
            role="tab"
            tabIndex={key === view ? 0 : -1}
            id={`${id}-${key}`}
            aria-selected={key === view}
            aria-controls={`${id}-panel-${key}`}
            onClick={() => setView(key)}
            onKeyDown={(event) => handleKeys(event, index)}
          >
            <Icon size={15} /> {label}
          </button>
        ))}
      </div>
      {tabs.map(({ id: key }) => (
        <div
          key={key}
          id={`${id}-panel-${key}`}
          role="tabpanel"
          aria-labelledby={`${id}-${key}`}
          hidden={key !== view}
          tabIndex={0}
          className="showcase-body"
        >
          {key === view && (
            <>
              <div className="preview-intro">
                <h3>{tab.title}</h3>
                <p>{tab.text}</p>
              </div>
              {(key === "prediction" || key === "explain" || key === "plan") && (
                <form className="preview-form" onSubmit={submit} key={key}>
                  {key === "plan" ? (
                    (Object.keys(defaultPlan) as (keyof typeof defaultPlan)[]).map((name) => {
                      const titles = {
                        budget: "Budget (units)",
                        cost: "Contact cost",
                        capacity: "Contact capacity",
                        effect: "Assumed effect (%)",
                      };
                      return (
                        <label key={name}>
                          {titles[name]}
                          <input
                            type="number"
                            name={name}
                            required
                            min={scenarioLimits[name][0]}
                            max={scenarioLimits[name][1]}
                            defaultValue={values.get(name) ?? defaultPlan[name]}
                          />
                        </label>
                      );
                    })
                  ) : (
                    <>
                      <label>
                        Tenure (months)
                        <input
                          type="number"
                          required
                          name="tenure"
                          min="1"
                          max="72"
                          defaultValue={values.get("tenure") ?? "24"}
                        />
                      </label>
                      <label>
                        Monthly charge
                        <input
                          type="number"
                          required
                          name="charge"
                          min="18"
                          max="120"
                          defaultValue={values.get("charge") ?? "62"}
                        />
                      </label>
                      <label>
                        Contract
                        <select
                          name="contract"
                          defaultValue={values.get("contract") ?? contracts[0]}
                        >
                          {contracts.map((contract) => (
                            <option key={contract}>{contract}</option>
                          ))}
                        </select>
                      </label>
                    </>
                  )}
                  <button type="submit" className="site-button button-outlined">
                    {key === "plan" ? "Run scenario" : "Update score"}
                    <ArrowRight size={15} />
                  </button>
                </form>
              )}
              {started ? (
                <PreviewPanel
                  key={`${view}:${query}`}
                  view={view}
                  query={query}
                  onSelectCustomer={(reference) => {
                    setQueries((previous) => ({
                      ...previous,
                      profile: `customer=${encodeURIComponent(reference)}`,
                    }));
                    setView("profile");
                    buttons.current.profile?.focus();
                  }}
                />
              ) : (
                <div className="preview-loading" role="status">
                  <p>Benchmark preview</p>
                  <div aria-hidden="true" />
                </div>
              )}
            </>
          )}
        </div>
      ))}
    </div>
  );
}
