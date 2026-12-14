import type { ReactNode } from "react";
import { Info, ChevronRight } from "lucide-react";

const decimal = new Intl.NumberFormat("en-US", { maximumFractionDigits: 1 });
export const numeric = (value: unknown) =>
  typeof value === "number" && Number.isFinite(value) ? decimal.format(value) : "—";
export const pct = (value: unknown) =>
  typeof value === "number" && Number.isFinite(value) ? `${decimal.format(value * 100)}%` : "—";
export const label = (value: unknown) =>
  typeof value === "string" && value ? value.replaceAll("_", " ") : "—";
export const risks = ["low", "moderate", "high", "critical"] as const;
export const riskColor: Record<string, string> = {
  low: "#5cd3b0",
  moderate: "#9680fa",
  high: "#f9aa72",
  critical: "#f08098",
};

export function Heading({
  label: title,
  description,
  actions,
}: {
  label: string;
  description: string;
  actions?: ReactNode;
}) {
  return (
    <div className="work-heading">
      <div>
        <h1>{title}</h1>
        <p>{description}</p>
      </div>
      {actions && <div className="work-actions">{actions}</div>}
    </div>
  );
}
export function Panel({
  title,
  description,
  action,
  children,
  className = "",
}: {
  title: string;
  description?: string;
  action?: ReactNode;
  children: ReactNode;
  className?: string;
}) {
  return (
    <section className={`work-panel ${className}`}>
      <header className="panel-head">
        <div>
          <h2>{title}</h2>
          {description && <p>{description}</p>}
        </div>
        {action}
      </header>
      {children}
    </section>
  );
}
export function Empty({ children }: { children: ReactNode }) {
  return (
    <div className="work-empty">
      <Info size={19} />
      <p>{children}</p>
    </div>
  );
}
export function Risk({ value }: { value: unknown }) {
  const name = label(value);
  return (
    <span className={`risk-chip risk-${risks.find((r) => r === name) ?? "unknown"}`}>
      <i />
      {name}
    </span>
  );
}
export function Metric({
  title,
  value,
  note,
  icon,
}: {
  title: string;
  value: string;
  note: string;
  icon?: ReactNode;
}) {
  return (
    <div className="work-metric">
      <div>
        {title}
        {icon && <span>{icon}</span>}
      </div>
      <strong>{value}</strong>
      <small>{note}</small>
    </div>
  );
}
export function Table({
  headers,
  rows,
  empty = "No records available.",
}: {
  headers: string[];
  rows: ReactNode[][];
  empty?: string;
}) {
  return rows.length ? (
    <div className="work-table-scroll">
      <table className="work-table">
        <thead>
          <tr>
            {headers.map((header) => (
              <th key={header} scope="col">
                {header}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((row, index) => (
            <tr key={index}>
              {row.map((cell, col) => (
                <td key={col}>{cell}</td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  ) : (
    <Empty>{empty}</Empty>
  );
}
export function Details({ record }: { record: Record<string, unknown> }) {
  return (
    <dl className="work-definition">
      {Object.entries(record).map(([key, value]) => (
        <div key={key}>
          <dt>{key.replaceAll("_", " ")}</dt>
          <dd>
            {typeof value === "number" ? (
              numeric(value)
            ) : typeof value === "boolean" ? (
              String(value)
            ) : typeof value === "string" ? (
              value
            ) : value ? (
              <details>
                <summary>
                  See values <ChevronRight size={12} />
                </summary>
                <pre>{JSON.stringify(value, null, 2)}</pre>
              </details>
            ) : (
              "—"
            )}
          </dd>
        </div>
      ))}
    </dl>
  );
}
