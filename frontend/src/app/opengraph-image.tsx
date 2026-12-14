import { ImageResponse } from "next/og";

import { continuumParticle } from "@/components/marketing/continuum-geometry";

export const alt = "RetainIQ · See the signals. Retain what matters.";
export const size = { width: 1200, height: 630 };
export const contentType = "image/png";

export default function OpenGraphImage() {
  const particles = Array.from({ length: 680 }, (_, index) => continuumParticle(index));
  return new ImageResponse(
    <div
      style={{
        display: "flex",
        flexDirection: "column",
        justifyContent: "center",
        width: "100%",
        height: "100%",
        position: "relative",
        backgroundColor: "#090a14",
        color: "#f6f3ff",
        padding: 78,
      }}
    >
      <svg
        aria-hidden="true"
        width="640"
        height="570"
        viewBox="0 0 640 570"
        style={{ position: "absolute", right: 0, top: 35 }}
      >
        {particles.map((p, index) => (
          <circle
            key={index}
            cx={318 + p.x * 67}
            cy={285 - p.y * 89}
            r={p.weight * 1.9}
            fill={p.tone < 0.55 ? "#aa98ff" : "#7fe1f4"}
            opacity={0.61}
          />
        ))}
      </svg>
      <div style={{ display: "flex", fontSize: 29, fontWeight: 700, marginBottom: 35 }}>
        RetainIQ
      </div>
      <div
        style={{
          display: "flex",
          flexDirection: "column",
          fontSize: 72,
          letterSpacing: -5,
          lineHeight: 1.04,
          fontWeight: 700,
        }}
      >
        <span>See the signals.</span>
        <span style={{ color: "#ac9dff" }}>Retain what</span>
        <span style={{ color: "#ac9dff" }}>matters.</span>
      </div>
      <p style={{ fontSize: 25, color: "#bbb7cc" }}>Customer Intelligence, Reimagined.</p>
    </div>,
    size,
  );
}
