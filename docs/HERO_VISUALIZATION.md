# The Intelligence Continuum

Raw positions spread across a 3D volume. Seven parametric bands wrap a folded ribbon and take their shape from sinusoids, a diagonal shear and restrained depth offsets. Fixed salts produce repeatable jitter. A line path connects illustrative waypoints into one composition. The result is a coded metaphor for moving from an unstructured feed to interpretable relationships.

```mermaid
flowchart LR
  A[Deterministic point index] --> B[Raw position and folded destination]
  B --> C[Typed GPU attributes]
  C --> D[Uniform driven interpolation]
  D --> E[Perspective camera and fragment shading]
  B --> F[Static SVG projection]
```

In `continuumParticle`, `t` picks an angular position, `band` offsets the route, and `spread` produces depth and local variation. `x` and `y` combine sinusoids and rotate their visual weight through an x-dependent shear. `z` controls the fold. `rawX`, `rawY`, and `rawZ` establish the dispersed origin. `tone` and `weight` drive the fragment color and point size.

The shader uses `mix(origin, position, formation)`. Its formation curve approaches one exponentially. Scrolling backs off the formation slightly and changes rotation. Pointer movement produces small damped rotations. Desktop drag is clamped and reversible. Touch retains vertical page navigation. The encoded poster is visible before loading and under reduced motion or render failure, with the SVG available as a format fallback.

Run `node --experimental-strip-types scripts/write-continuum.mts` from `frontend` to regenerate the SVG master and optimized WebP poster. The script uses the Sharp image tooling installed with Next.js. The `/intelligence#segments` visualization uses real fitted PCA coordinates and a keyboard profile selector. Its inputs and units are distinct from the decorative hero.
