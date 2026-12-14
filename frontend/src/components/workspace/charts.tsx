"use client";

import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

type Datum = { name: string; amount: number; color: string };
export function CompareChart({ data, legend }: { data: Datum[]; legend: string }) {
  if (!data.length) return <p className="work-empty">No values are available.</p>;
  return (
    <div className="work-chart" aria-label={legend}>
      <div aria-hidden="true">
        <ResponsiveContainer width="100%" height={228}>
          <BarChart
            data={data}
            margin={{ top: 10, right: 4, left: 0, bottom: 4 }}
            barCategoryGap={25}
          >
            <CartesianGrid stroke="var(--work-border)" vertical={false} strokeDasharray="4 5" />
            <XAxis
              dataKey="name"
              axisLine={false}
              tickLine={false}
              tick={{ fill: "var(--work-muted)", fontSize: 11 }}
            />
            <YAxis
              width={47}
              axisLine={false}
              tickLine={false}
              tick={{ fill: "var(--work-muted)", fontSize: 10 }}
            />
            <Tooltip
              cursor={{ fill: "var(--work-border)" }}
              contentStyle={{
                background: "var(--work-raised)",
                border: "1px solid var(--work-border)",
                color: "var(--work-text)",
              }}
            />
            <Bar
              name={legend}
              dataKey="amount"
              radius={[5, 5, 0, 0]}
              maxBarSize={72}
              isAnimationActive={false}
            >
              {data.map((item) => (
                <Cell key={item.name} fill={item.color} />
              ))}
            </Bar>
          </BarChart>
        </ResponsiveContainer>
      </div>
      <ul className="chart-summary">
        {data.map((item) => (
          <li key={item.name}>
            <i style={{ background: item.color }} />
            <span>{item.name}</span>
            <strong>{item.amount.toLocaleString("en-US", { maximumFractionDigits: 1 })}</strong>
          </li>
        ))}
      </ul>
    </div>
  );
}
export function RiskChart({ data, total }: { data: Datum[]; total: string }) {
  if (!data.length) return <p className="work-empty">No risk predictions are available.</p>;
  return (
    <div className="risk-chart">
      <div className="risk-donut">
        <div aria-hidden="true">
          <ResponsiveContainer width="100%" height={177}>
            <PieChart>
              <Pie
                data={data}
                dataKey="amount"
                nameKey="name"
                innerRadius="68%"
                outerRadius="91%"
                paddingAngle={3}
                stroke="none"
                isAnimationActive={false}
              >
                {data.map((item) => (
                  <Cell key={item.name} fill={item.color} />
                ))}
              </Pie>
              <Tooltip
                contentStyle={{ background: "var(--work-raised)", color: "var(--work-text)" }}
              />
            </PieChart>
          </ResponsiveContainer>
        </div>
        <div className="donut-center">
          <strong>{total}</strong>
          <small>Customers</small>
        </div>
      </div>
      <ul className="chart-summary">
        {data.map((item) => (
          <li key={item.name}>
            <i style={{ background: item.color }} />
            <span>{item.name}</span>
            <strong>{item.amount.toLocaleString("en-US")}</strong>
          </li>
        ))}
      </ul>
    </div>
  );
}

export function Curve({
  points,
  title,
  xLabel,
  yLabel,
}: {
  points: [number, number][];
  title: string;
  xLabel: string;
  yLabel: string;
}) {
  if (!points.length) return <p className="work-empty">Curve samples are unavailable.</p>;
  const size = 200;
  const offset = 25;
  const plot = points.map(([x, y]) => `${x * size + offset},${(1 - y) * size + offset}`).join(" ");
  return (
    <>
      <svg
        viewBox="0 0 250 252"
        className="evaluation-curve"
        role="img"
        aria-label={`${title}. Horizontal axis ${xLabel}. Vertical axis ${yLabel}.`}
      >
        <path d="M25 25v200h200M25 125h200M125 25v200" fill="none" stroke="var(--work-border)" />
        <polyline points={plot} fill="none" stroke="#a78bfa" strokeWidth="2" />
        <text x="25" y="242" fill="var(--work-muted)" fontSize="9">
          {xLabel}
        </text>
        <text x="25" y="15" fill="var(--work-muted)" fontSize="9">
          {yLabel}
        </text>
      </svg>
      <details>
        <summary>Sample points</summary>
        <div className="work-table-scroll">
          <table className="work-table">
            <thead>
              <tr>
                <th>{xLabel}</th>
                <th>{yLabel}</th>
              </tr>
            </thead>
            <tbody>
              {points.map(([x, y], i) => (
                <tr key={i}>
                  <td>{x.toFixed(4)}</td>
                  <td>{y.toFixed(4)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </details>
    </>
  );
}
