"use client";

import { Canvas } from "@react-three/fiber";
import { OrbitControls } from "@react-three/drei/core/OrbitControls";
import { useEffect, useMemo, useState } from "react";
import { Color } from "three";
import type { Centroid, MapPoint } from "./map-view";

export default function MapScene({
  points,
  centroids,
  colors,
  selected,
  select,
  scale,
  weighted,
  lost,
}: {
  points: MapPoint[];
  centroids: Centroid[];
  colors: string[];
  selected: string | null;
  select: (id: string) => void;
  scale: number;
  weighted: boolean;
  lost: () => void;
}) {
  const [hover, setHover] = useState<MapPoint | null>(null);
  const geometry = useMemo(() => {
    const positions = new Float32Array(points.length * 3);
    const shades = new Float32Array(points.length * 3);
    const sizes = new Float32Array(points.length);
    points.forEach((point, index) => {
      positions.set([point.x / scale, point.y / scale, point.z / scale], index * 3);
      new Color(point.id === selected ? "#ffffff" : colors[index]).toArray(shades, index * 3);
      sizes[index] =
        point.id === selected
          ? 11
          : weighted
            ? Math.min(9, 3 + Math.sqrt(point.charge ?? 0) * 0.45)
            : 5;
    });
    return { positions, shades, sizes };
  }, [points, colors, selected, scale, weighted]);
  return (
    <div className="map-scene">
      <Canvas
        dpr={[1, 1.25]}
        frameloop="demand"
        camera={{ position: [1.8, 1.25, 2.1], fov: 38 }}
        gl={{ powerPreference: "low-power" }}
        onCreated={({ raycaster }) => {
          raycaster.params.Points = { threshold: 0.035 };
        }}
      >
        <WatchContext lost={lost} />
        <axesHelper args={[1.08]} />
        <gridHelper args={[2, 10, "#444864", "#25283a"]} position={[0, -1.05, 0]} />
        <points
          onPointerMove={(event) =>
            setHover(event.index === undefined ? null : (points[event.index] ?? null))
          }
          onPointerOut={() => setHover(null)}
          onClick={(event) => {
            if (event.index !== undefined && points[event.index]) select(points[event.index].id);
          }}
        >
          <bufferGeometry>
            <bufferAttribute attach="attributes-position" args={[geometry.positions, 3]} />
            <bufferAttribute attach="attributes-shade" args={[geometry.shades, 3]} />
            <bufferAttribute attach="attributes-size" args={[geometry.sizes, 1]} />
          </bufferGeometry>
          <shaderMaterial
            transparent
            depthWrite={false}
            vertexShader={`
          attribute vec3 shade;attribute float size;varying vec3 tone;
          void main(){tone=shade;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);gl_PointSize=size;}
        `}
            fragmentShader={`
          varying vec3 tone;void main(){float r=distance(gl_PointCoord,vec2(.5));gl_FragColor=vec4(tone,1.-smoothstep(.29,.5,r));}
        `}
          />
        </points>
        {centroids.map((center) => (
          <mesh key={center.id} position={[center.x / scale, center.y / scale, center.z / scale]}>
            <octahedronGeometry args={[0.027]} />
            <meshBasicMaterial color={center.color} />
          </mesh>
        ))}
        <OrbitControls makeDefault enableDamping enablePan minDistance={0.8} maxDistance={8} />
      </Canvas>
      {hover && (
        <div className="map-tooltip">
          {hover.id.slice(0, 12)} · {hover.segment} · {hover.risk}
        </div>
      )}
    </div>
  );
}

import { useThree } from "@react-three/fiber";
function WatchContext({ lost }: { lost: () => void }) {
  const element = useThree((state) => state.gl.domElement);
  useEffect(() => {
    const handler = (event: Event) => {
      event.preventDefault();
      lost();
    };
    element.addEventListener("webglcontextlost", handler);
    return () => element.removeEventListener("webglcontextlost", handler);
  }, [element, lost]);
  return null;
}
