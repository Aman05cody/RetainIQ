"use client";

import dynamic from "next/dynamic";
import Link from "next/link";
import { Component, useMemo, useRef, useState, useSyncExternalStore, type ReactNode } from "react";
import { Empty, label, numeric, pct, riskColor, Risk, Table } from "./primitives";

const Scene = dynamic(() => import("./map-scene"), {
  ssr: false,
  loading: () => <p role="status">Loading 3D renderer…</p>,
});
export type MapPoint = {
  id: string;
  x: number;
  y: number;
  z: number;
  segment: string;
  risk: string;
  tier: string;
  contract: string;
  charge: number | null;
  propensity: number | null;
};
export type Centroid = { id: string; name: string; color: string; x: number; y: number; z: number };
type Mode = "segment" | "risk" | "tier" | "contract";
const subscribe = () => () => {};
const palette = ["#a690fb", "#51d0ce", "#f6b477", "#f48bad", "#92c8ff", "#9cd69d"];

class Surface extends Component<{ children: ReactNode }, { failed: boolean }> {
  state = { failed: false };
  static getDerivedStateFromError() {
    return { failed: true };
  }
  render() {
    return this.state.failed ? (
      <p role="status">3D rendering is unavailable. Use the 2D or table view.</p>
    ) : (
      this.props.children
    );
  }
}

export function MapView({
  points,
  centroids,
  variance,
  base,
  total,
}: {
  points: MapPoint[];
  centroids: Centroid[];
  variance: number[];
  base: string;
  total: number;
}) {
  const interactive = useSyncExternalStore(
    subscribe,
    () => true,
    () => false,
  );
  const [mode, setMode] = useState<Mode>("segment");
  const [display, setDisplay] = useState<"plot" | "3d" | "table">("plot");
  const [filter, setFilter] = useState("");
  const [search, setSearch] = useState("");
  const [minExposure, setMinExposure] = useState("");
  const [selected, setSelected] = useState<string | null>(null);
  const [weighted, setWeighted] = useState(false);
  const [reset, setReset] = useState(0);
  const [notice, setNotice] = useState("");
  const region = useRef<HTMLDivElement>(null);
  const categories = useMemo(
    () => Array.from(new Set(points.map((point) => point[mode]))).sort(),
    [points, mode],
  );
  const visible = points.filter(
    (point) =>
      (!filter || point[mode] === filter) &&
      point.id.includes(search.toLowerCase()) &&
      (!minExposure ||
        (point.charge !== null &&
          point.propensity !== null &&
          point.charge * point.propensity >= Number(minExposure))),
  );
  const colors = visible.map((point) =>
    mode === "risk"
      ? (riskColor[point.risk] ?? "#a8a9ba")
      : palette[categories.indexOf(point[mode]) % palette.length],
  );
  const scale = Math.max(
    1e-9,
    ...points.flatMap((p) => [Math.abs(p.x), Math.abs(p.y), Math.abs(p.z)]),
  );
  const selection = points.find((p) => p.id === selected);
  function open3d() {
    if (matchMedia("(prefers-reduced-motion: reduce)").matches) {
      setNotice("Reduced-motion preference is active. The projection and table remain available.");
      return;
    }
    if (!document.createElement("canvas").getContext("webgl2")) {
      setNotice("WebGL2 is unavailable. Showing the 2D projection.");
      setDisplay("plot");
      return;
    }
    setNotice("");
    setDisplay("3d");
  }
  const px = (n: number) => 290 + (n / scale) * 120;
  const py = (n: number) => 149 - (n / scale) * 120;
  return (
    <div ref={region} className="map-workbench">
      <div className="work-form">
        <label>
          Colour by
          <select
            value={mode}
            onChange={(e) => {
              setMode(e.target.value as Mode);
              setFilter("");
            }}
          >
            <option value="segment">Segment</option>
            <option value="risk">Churn risk</option>
            <option value="tier">Value tier</option>
            <option value="contract">Contract</option>
          </select>
        </label>
        <label>
          Legend filter
          <select value={filter} onChange={(e) => setFilter(e.target.value)}>
            <option value="">All</option>
            {categories.map((value) => (
              <option key={value}>{value}</option>
            ))}
          </select>
        </label>
        <label>
          Find customer
          <input value={search} onChange={(e) => setSearch(e.target.value)} maxLength={36} />
        </label>
        <label>
          Min. exposure
          <input
            type="number"
            min="0"
            step=".01"
            value={minExposure}
            onChange={(e) => setMinExposure(e.target.value)}
          />
        </label>
        <label className="work-checkbox">
          <input
            type="checkbox"
            checked={weighted}
            onChange={(e) => setWeighted(e.target.checked)}
          />{" "}
          Size by charge
        </label>
      </div>
      <div className="work-actions" aria-label="Projection views">
        <button
          type="button"
          className={`work-button ${display === "plot" ? "primary" : ""}`}
          aria-pressed={display === "plot"}
          onClick={() => {
            setDisplay("plot");
            setNotice("");
          }}
        >
          2D projection
        </button>
        <button
          type="button"
          className={`work-button ${display === "3d" ? "primary" : ""}`}
          aria-pressed={display === "3d"}
          onClick={open3d}
        >
          3D view
        </button>
        <button
          type="button"
          className={`work-button ${display === "table" ? "primary" : ""}`}
          aria-pressed={display === "table"}
          onClick={() => setDisplay("table")}
        >
          Data table
        </button>
        {display === "3d" && (
          <button type="button" className="work-button" onClick={() => setReset(reset + 1)}>
            Reset camera
          </button>
        )}
        <button
          type="button"
          className="work-button"
          onClick={() => {
            if (document.fullscreenElement)
              void document.exitFullscreen().catch(() => setNotice("Fullscreen is unavailable."));
            else
              void region.current
                ?.requestFullscreen()
                .catch(() => setNotice("Fullscreen is unavailable."));
          }}
        >
          Toggle fullscreen
        </button>
      </div>
      {notice && (
        <p className="work-alert" role="status">
          {notice}
        </p>
      )}
      <p className="work-muted">
        Showing {visible.length} of {points.length} sampled points from {numeric(total)} eligible
        records. PCA variance {variance.map(pct).join(" · ")}. Projection preserves the fitted
        coordinates.
      </p>
      {!visible.length ? (
        <Empty>No matching points.</Empty>
      ) : display === "3d" ? (
        <Surface>
          <Scene
            key={reset}
            points={visible}
            centroids={centroids}
            colors={colors}
            selected={selected}
            select={setSelected}
            scale={scale}
            weighted={weighted}
            lost={() => {
              setNotice("The WebGL context was lost. Showing the 2D projection.");
              setDisplay("plot");
            }}
          />
        </Surface>
      ) : display === "plot" ? (
        <svg
          viewBox="0 0 580 298"
          className="map-plot"
          role="img"
          aria-label="Customer PCA projection showing PC1 and PC2"
        >
          <path
            d="M36 149H544M290 22V276M36 89H544M36 209H544M180 22V276M400 22V276"
            stroke="#33364b"
            fill="none"
          />
          <text x="522" y="273">
            PC1
          </text>
          <text x="298" y="25">
            PC2
          </text>
          {visible.map((point, i) => (
            <circle
              key={point.id}
              cx={px(point.x)}
              cy={py(point.y)}
              fill={colors[i]}
              opacity={point.id === selected ? 1 : 0.7}
              r={
                point.id === selected
                  ? 6
                  : weighted
                    ? Math.min(5, 1.5 + Math.sqrt(point.charge ?? 0) * 0.28)
                    : 2.5
              }
              onClick={() => setSelected(point.id)}
              aria-label={`${point.id} · ${point.segment} · ${point.risk}`}
            />
          ))}
          {centroids.map((c) => (
            <path
              key={c.id}
              d={`M${px(c.x) - 5} ${py(c.y)}h10m-5 -5v10`}
              stroke={c.color}
              fill="none"
              strokeWidth="2"
              aria-label={`${c.name} centroid`}
            />
          ))}
        </svg>
      ) : (
        <Table
          headers={["Customer", "Segment", "Risk", "PC1", "PC2", "PC3"]}
          rows={visible.slice(0, 100).map((p) => [
            <button key="select" className="panel-link" onClick={() => setSelected(p.id)}>
              {p.id.slice(0, 12)}
            </button>,
            p.segment,
            <Risk key="risk" value={p.risk} />,
            numeric(p.x),
            numeric(p.y),
            numeric(p.z),
          ])}
        />
      )}
      <div className="work-form">
        <label>
          Customer on map
          <select
            disabled={!interactive}
            value={selected && visible.some((p) => p.id === selected) ? selected : ""}
            onChange={(e) => setSelected(e.target.value || null)}
          >
            <option value="">Choose a point</option>
            {visible.map((p) => (
              <option key={p.id} value={p.id}>
                {p.id.slice(0, 12)} · {p.segment}
              </option>
            ))}
          </select>
        </label>
        {selection && (
          <div>
            <strong>{selection.id}</strong>
            <p>
              {selection.segment} · {label(selection.contract)} · {pct(selection.propensity)}{" "}
              propensity
            </p>
            <Link
              className="panel-link"
              href={`${base}/customers/${encodeURIComponent(selection.id)}`}
            >
              Open Customer 360
            </Link>
          </div>
        )}
      </div>
    </div>
  );
}
