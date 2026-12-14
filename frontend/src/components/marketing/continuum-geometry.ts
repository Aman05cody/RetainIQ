export const particleCount = 6100;

function random(index: number, salt: number) {
  const value = Math.sin(index * 91.345 + salt * 15.513) * 45758.5453;
  return value - Math.floor(value);
}

export function continuumRoute(t: number, band: number) {
  const angle = t * Math.PI * 2 + band * 0.08;
  const wave = Math.sin(angle);
  const depth = Math.cos(angle);
  const fold = Math.sin(angle * 2 + band * 0.34);
  const radius = 1 + band * 0.052;
  const x = depth * (2.64 + band * 0.12) + wave * 0.99;
  return {
    x,
    y: (wave * 1.37 + fold * 0.43) * radius + x * 0.29,
    z: fold * 0.71 + (band - 3) * 0.16,
    depth,
  };
}

export function continuumParticle(index: number) {
  const t = random(index, 1);
  const { x, y, z, depth } = continuumRoute(t, index % 7);
  const spread = random(index, 4) - 0.5;
  return {
    x: x + spread * (0.14 + 0.16 * depth ** 2),
    y: y + spread * 0.46,
    z: z + spread * 0.51,
    rawX: (random(index, 11) - 0.5) * 8.8,
    rawY: (random(index, 12) - 0.5) * 5.7,
    rawZ: (random(index, 13) - 0.5) * 4.5,
    tone: Math.max(0, Math.min(1, t + spread * 0.2)),
    weight: 0.32 + random(index, 7) ** 3 * 1.43,
  };
}

export const waypointPositions = [
  [-3.12, -0.88, 0.41],
  [-1.71, -1.34, -0.18],
  [0.48, 1.35, 0.84],
  [2.76, 1.24, 0.59],
  [3.24, 0.33, -0.11],
];
