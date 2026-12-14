# Lecture 29 · Three.js WebGL GLSL particle systems and PCA

## Prerequisites

Review PCA in Lecture 21. Identify React component state and props from Lecture 27.

## Learning objectives

- Trace normalized PCA positions into typed WebGL buffers.
- Describe shader stages and the fallback required for integrated graphics.

## Concepts and terminology

A PCA coordinate locates a customer in a lower-dimensional representation of observed features. Nearby projected points may hide differences along discarded axes. The analytics map receives computed points; the homepage particle continuum is a separate visual composition.

Three.js manages GPU geometry, shaders and scene state. React Three Fiber connects React components to those resources. A vertex shader transforms a point into clip coordinates and chooses its pixel size. The fragment shader computes color and rounds the visible point using distance from its center.

Batch point attributes into typed arrays to avoid one React mesh per customer. Bound device pixel ratio, use demand rendering, and offer the equivalent 2D and tabular data when WebGL is unavailable or context is lost.

## Formula or engineering rule

N positions require 3N Float32 values × 4 bytes. Color adds another 3N floats and size adds N. The GPU may reasonably allocate additional internal memory.

## Worked example

With an illustrative 400 rows, positions require 4,800 bytes, RGB shades 4,800 bytes and sizes 1,600 bytes, for 11,200 bytes of packed attributes before renderer overhead.

## Read the RetainIQ implementation

Open [frontend/src/components/workspace/map-scene.tsx](../../../frontend/src/components/workspace/map-scene.tsx#L29), lines 29–48. This excerpt is from the repository and may rely on surrounding definitions. Read the linked implementation before copying it.

```tsx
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
```

1. UseMemo allocates contiguous float arrays when its dependencies change.
2. Each array offset index times three keeps x/y/z or r/g/b together.
3. Scaling all positions with a shared factor retains relative geometry.
4. Selected points use a distinct color and size; optional weighting affects size only.
5. The dependency list recreates the packed data when selection, scale or points change.

The companion guide explains the adjacent workflow and its assumptions. [docs/learning/PHASE_07_CREATIVE_FRONTEND.md](../../../docs/learning/PHASE_07_CREATIVE_FRONTEND.md)

## Workflow

```mermaid
flowchart LR
    N0["Scoped PCA points"] --> N1
    N1["Packed buffers"] --> N2
    N2["Vertex transform"] --> N3
    N3["Fragment color"] --> N4
    N4["WebGL canvas or 2D view"]
```

## Common mistakes

- Reading projected distance as a causal relationship.
- Requiring a canvas for access to tabular customer information.

## Debugging

Inspect row identity at the selected point and verify it matches the corresponding table entry. Toggle the 2D view and use the browser tests that emulate WebGL loss. If frames stall on real hardware, measure with the target device, then review pixels and point counts.

## Practice

Calculate attribute bytes for 1,000 rows and describe what must happen when the map loses its GPU context.

### Solution and how to verify it

The size is seven floats per row or 28,000 bytes. The context-loss listener signals the parent to show the fallback. Registered browser listeners must be removed when their component unmounts.

## Interview questions

**Why use demand rendering here?**

The data view is mostly static between interactions, so rendering only as needed reduces GPU work.

**Why avoid a separate mesh for each point?**

A batch reduces geometry and draw overhead while preserving per-point attributes.

## Quick revision

PCA supplies positions, buffer geometry packs attributes, GLSL defines appearance and the fallback preserves data access.
