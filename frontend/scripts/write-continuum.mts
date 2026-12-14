import { writeFileSync } from "node:fs";
import sharp from "sharp";
import { fileURLToPath } from "node:url";
import {
  continuumParticle,
  continuumRoute,
  waypointPositions,
} from "../src/components/marketing/continuum-geometry.ts";

const project = (x: number, y: number, z: number) => [
  490 + x * 109 * (1 + z * 0.038),
  296 - y * 106 * (1 + z * 0.038) + z * 11,
];
const points = Array.from({ length: 5300 }, (_, index) => continuumParticle(index))
  .sort((a, b) => a.z - b.z)
  .map(({ x, y, z, tone, weight }, index) => {
    const [cx, cy] = project(x, y, z);
    const color = tone < 0.29 ? "#b3a5ff" : tone < 0.62 ? "#8174ff" : "#7fe1f4";
    return `<circle cx="${cx.toFixed(1)}" cy="${cy.toFixed(1)}" r="${(weight * (index % 71 === 0 ? 2.3 : 0.93)).toFixed(2)}" fill="${color}" opacity="${Math.min(0.92, 0.32 + weight * 0.34).toFixed(2)}"/>`;
  });
const paths = [0, 1, 3, 5, 6].map((band) => {
  const route = Array.from({ length: 161 }, (_, step) => {
    const { x, y, z } = continuumRoute(step / 160, band);
    return project(x, y, z)
      .map((value) => value.toFixed(1))
      .join(" ");
  }).join(" L");
  return `<path d="M${route}" stroke="url(#current)" fill="none" stroke-width=".9" opacity=".66"/>`;
});
const rings = waypointPositions.map(([x, y, z]) => {
  const [cx, cy] = project(x, y, z);
  return `<g fill="none" stroke="#c9c0ff" stroke-opacity=".65"><circle cx="${cx}" cy="${cy}" r="7"/><circle cx="${cx}" cy="${cy}" r="3" fill="#f0ebff"/><path d="M${cx - 13} ${cy}h4m18 0h4 M${cx} ${cy - 13}v4m0 18v4"/></g>`;
});
writeFileSync(
  new URL("../public/brand/continuum.svg", import.meta.url),
  `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 960 590">
<defs><linearGradient id="current" x1="0" y1="1" x2="1" y2="0"><stop stop-color="#7ce6f7" stop-opacity=".04"/><stop offset=".48" stop-color="#8f8bfc" stop-opacity=".3"/><stop offset=".87" stop-color="#bba4ff" stop-opacity=".65"/><stop offset="1" stop-color="#8ddbfc" stop-opacity=".23"/></linearGradient><pattern id="grid" width="44" height="44" patternUnits="userSpaceOnUse"><path d="M44 0H0v44" fill="none" stroke="#8583af" stroke-opacity=".15"/></pattern><radialGradient id="fade"><stop offset=".22" stop-color="white"/><stop offset=".92" stop-color="white" stop-opacity=".45"/><stop offset="1" stop-color="white" stop-opacity="0"/></radialGradient><mask id="m"><rect width="960" height="590" fill="url(#fade)"/></mask></defs>
<g mask="url(#m)"><path d="M48 329L365 140 901 251 594 503Z" fill="url(#grid)" stroke="#8982b8" stroke-opacity=".22"/><path d="M86 395L783 213M159 463L869 257M335 96l291 443M174 139l290 389" fill="none" stroke="#9494be" stroke-opacity=".2" stroke-dasharray="5 8"/><ellipse cx="487" cy="304" rx="406" ry="166" transform="rotate(-19 487 304)" fill="none" stroke="#9483e7" stroke-opacity=".34"/><ellipse cx="487" cy="304" rx="422" ry="181" transform="rotate(-19 487 304)" fill="none" stroke="#9494be" stroke-opacity=".16"/></g>
${paths.join("")}${points.join("")}${rings.join("")}
</svg>`,
);

await sharp(fileURLToPath(new URL("../public/brand/continuum.svg", import.meta.url)), {
  density: 120,
})
  .resize({ width: 1040 })
  .webp({ quality: 74, alphaQuality: 78 })
  .toFile(fileURLToPath(new URL("../public/brand/continuum.webp", import.meta.url)));
