"use client";

import { PerspectiveCamera } from "@react-three/drei/core/PerspectiveCamera";
import { Canvas, useFrame, useThree } from "@react-three/fiber";
import { useEffect, useMemo, useRef, type RefObject } from "react";
import * as THREE from "three";

import { continuumParticle, particleCount, waypointPositions } from "./continuum-geometry";

type Input = { x: number; y: number; scroll: number; drag: number };
const vertex = `
attribute vec3 origin;
attribute float tone;
attribute float weight;
uniform float formation;
uniform float time;
uniform float ratio;
varying float shade;
varying float intensity;
void main() {
  vec3 pos = mix(origin, position, formation);
  pos.y += sin(time * .49 + position.x * 1.1) * .045;
  vec4 mv = modelViewMatrix * vec4(pos, 1.);
  gl_Position = projectionMatrix * mv;
  gl_PointSize = clamp((1.4 + weight * 2.8) * ratio * (5.4 / -mv.z), 1., 10.);
  shade = tone;
  intensity = clamp(.66 + pos.z * .18 + weight * .14, .2, .95);
}
`;
const fragment = `
varying float shade;
varying float intensity;
void main() {
  float radius = distance(gl_PointCoord, vec2(.5));
  float alpha = 1. - smoothstep(.13,.5,radius);
  vec3 blue = vec3(.61,.51,1.);
  vec3 ice = vec3(.47,.88,1.);
  vec3 color = mix(blue, ice, smoothstep(.35,.89,shade));
  gl_FragColor = vec4(color, alpha * intensity);
}
`;

function Sculpture({
  count,
  input,
  ready,
}: {
  count: number;
  input: RefObject<Input>;
  ready: () => void;
}) {
  const group = useRef<THREE.Group>(null);
  const start = useRef<number | null>(null);
  const material = useRef<THREE.ShaderMaterial>(null);
  const data = useMemo(() => {
    const position = new Float32Array(count * 3);
    const origin = new Float32Array(count * 3);
    const tone = new Float32Array(count);
    const weight = new Float32Array(count);
    for (let i = 0; i < count; i++) {
      const point = continuumParticle(i);
      position.set([point.x, point.y, point.z], i * 3);
      origin.set([point.rawX, point.rawY, point.rawZ], i * 3);
      tone[i] = point.tone;
      weight[i] = point.weight;
    }
    return { position, origin, tone, weight };
  }, [count]);
  const uniforms = useMemo(
    () => ({
      formation: { value: 0.57 },
      time: { value: 0 },
      ratio: { value: 1 },
    }),
    [],
  );
  const routes = useMemo(
    () =>
      new Float32Array(
        waypointPositions.slice(1).flatMap((p, i) => [...waypointPositions[i], ...p]),
      ),
    [],
  );
  useEffect(() => {
    const frame = requestAnimationFrame(ready);
    return () => cancelAnimationFrame(frame);
  }, [ready]);
  useFrame(({ clock, gl }, delta) => {
    const now = clock.elapsedTime;
    start.current ??= now;
    const age = now - start.current;
    const composition = 1 - Math.exp(-age * 2.1);
    if (material.current) {
      const shader = material.current.uniforms;
      shader.formation.value = 0.6 + composition * 0.4 - input.current.scroll * 0.15;
      shader.time.value = now;
      shader.ratio.value = gl.getPixelRatio();
    }
    if (group.current) {
      const rotation = group.current.rotation;
      rotation.x = THREE.MathUtils.damp(rotation.x, input.current.y * 0.16, 4, delta);
      rotation.y = THREE.MathUtils.damp(
        rotation.y,
        input.current.x * 0.19 + input.current.drag + input.current.scroll * 0.19,
        4,
        delta,
      );
    }
  });
  return (
    <group ref={group}>
      <points frustumCulled={false}>
        <bufferGeometry>
          <bufferAttribute attach="attributes-position" args={[data.position, 3]} />
          <bufferAttribute attach="attributes-origin" args={[data.origin, 3]} />
          <bufferAttribute attach="attributes-tone" args={[data.tone, 1]} />
          <bufferAttribute attach="attributes-weight" args={[data.weight, 1]} />
        </bufferGeometry>
        <shaderMaterial
          ref={material}
          vertexShader={vertex}
          fragmentShader={fragment}
          uniforms={uniforms}
          transparent
          depthWrite={false}
        />
      </points>
      <gridHelper args={[13, 18, "#57567d", "#373855"]} position={[0, -1.83, 0]} />
      <lineSegments>
        <bufferGeometry>
          <bufferAttribute attach="attributes-position" args={[routes, 3]} />
        </bufferGeometry>
        <lineBasicMaterial color="#9990de" transparent opacity={0.24} />
      </lineSegments>
      {waypointPositions.map(([x, y, z]) => (
        <mesh key={x} position={[x, y, z]}>
          <sphereGeometry args={[0.035, 8, 8]} />
          <meshBasicMaterial color="#e0d8ff" />
        </mesh>
      ))}
    </group>
  );
}

function FrameBudget({ active }: { active: boolean }) {
  const invalidate = useThree((state) => state.invalidate);
  useEffect(() => {
    if (!active) return;
    invalidate();
    const interval = window.setInterval(invalidate, 1000 / 30);
    return () => window.clearInterval(interval);
  }, [active, invalidate]);
  return null;
}

function WatchContext({ lost }: { lost: (event: Event) => void }) {
  const canvas = useThree(({ gl }) => gl.domElement);
  useEffect(() => {
    canvas.addEventListener("webglcontextlost", lost);
    return () => canvas.removeEventListener("webglcontextlost", lost);
  }, [canvas, lost]);
  return null;
}

export default function Scene({
  count = particleCount,
  active,
  input,
  ready,
  lost,
}: {
  count?: number;
  active: boolean;
  input: RefObject<Input>;
  ready: () => void;
  lost: (event: Event) => void;
}) {
  return (
    <Canvas
      dpr={count === 1800 ? 0.8 : [1, count === particleCount ? 1.5 : 1.15]}
      frameloop="demand"
      gl={{ alpha: true, antialias: false, powerPreference: "low-power" }}
    >
      <FrameBudget active={active} />
      <WatchContext lost={lost} />
      <PerspectiveCamera makeDefault position={[0, 0, 8.0]} fov={45} />
      <Sculpture count={count} input={input} ready={ready} />
    </Canvas>
  );
}
