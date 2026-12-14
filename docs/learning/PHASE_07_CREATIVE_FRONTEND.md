# Phase 7 creative frontend

## Run locally on Windows

Start the Phase 6 benchmark API using the database, artifact and demo settings in [the backend guide](PHASE_06_BACKEND_ENGINEERING.md). Start the web project in a new PowerShell window. Node 24 uses `npm.cmd` in Windows shells that restrict script execution.

```powershell
Set-Location frontend
npm.cmd ci
$env:BACKEND_API_URL = 'http://127.0.0.1:8002'
$env:BACKEND_REQUEST_TIMEOUT_MS = '18000'
npm.cmd run dev -- --hostname 127.0.0.1 --port 3000
```

Open `http://localhost:3000/` for the public site. `/diagnostics` contains the existing engineering health screen. `/demo` reads the Phase 6 benchmark. FastAPI Swagger is at `http://127.0.0.1:8002/docs`. Set `SITE_ORIGIN` at build time only for a known website origin, to emit absolute URLs in the sitemap and metadata.

```powershell
npm.cmd run format:check
npm.cmd run lint
npm.cmd run typecheck
npm.cmd run build
npx.cmd playwright install chromium
$env:PLAYWRIGHT_LIVE_DEMO = '1'
npm.cmd run test:e2e
```

Run the technical capture procedure in [frontend performance](../FRONTEND_PERFORMANCE.md). If Next.js is already started locally, set `PLAYWRIGHT_BASE_URL` and Playwright will use that address. Capture and test against the production build when measuring Web Vitals.

## Walk through the system

```mermaid
flowchart LR
  P[App Router route] --> C[Server React markup]
  C --> W[Browser hydration]
  W --> J[Deferred scene and motion]
  W --> D[Showcase request]
  D --> H[Next.js public API handler]
  H --> F[FastAPI demo and SQL RLS]
  F --> R[Validated preview union]
  R --> S[Text, bars, and projection]
```

| Concept | Code to read and how it works | Exercise and common mistake |
| --- | --- | --- |
| React components, state and hooks | `Showcase` maps a tab definition to a semantic button. State tracks the active view. `PreviewPanel` remounts on view and query changes, and effect cleanup aborts old fetches. A discriminant selects the corresponding render branch. | Switch quickly between segments and overview. Avoid letting an older request replace a newer tab’s results. |
| App Router boundaries and TypeScript | Server route files export metadata and compose client islands. `getPreview` consumes generated DTOs and normalizes the fields to `Preview`. Compile-time types describe expected input while runtime guards verify external data. | Remove a field and trace the type error. Avoid sending a workspace token to a public browser component. |
| Tailwind tokens, CSS Grid and Flexbox | Global Tailwind utilities remain available. The marketing CSS adds a localized token system. Desktop nav uses Grid to center links between equally flexible side columns. Action rows use Flexbox to wrap. | Test at 320px. Avoid fixed-width content that ignores intrinsic sizing. |
| Typography, color, UX, and responsive layout | `site.css` clamps display size and adjusts the hero structure at 680px. Semantic risk uses text plus color. Interactive metrics have labels, units and evidence. | Compare a role label in muted text with the same color on an elevated panel. Verify contrast instead of relying on hue. |
| SVG, Canvas and the coordinate system | `write-continuum.mts` projects x/y/z into an SVG viewBox. SVG retains individual vector properties. A canvas exposes a pixel rendering surface, and WebGL lets shaders process geometry on the GPU. | Compare SVG point radii with shader point sizes. A canvas has no inherent chart semantics. Keep a textual alternative. |
| Geometry, materials and lighting | `scene.tsx` creates position and origin buffers. The camera projects the scene, the material uses GLSL, and fragment intensity substitutes simple depth cues for an expensive lighting pass. A mesh couples shape and material. | Change the camera FOV without moving the data. Check the effect on clipping and scale. |
| Buffers, particles and instancing | Buffer attributes pack contiguous point data for one draw call. Instancing is useful when many copies of a solid shape have distinct transforms. A point primitive is sufficient here. | Compare one point cloud with thousands of rendered DOM nodes. Avoid setting React state every frame. |
| Vertex and fragment shaders | `mix` interpolates raw-to-folded position in the vertex stage. Projection determines clip coordinates. The fragment shader uses distance to center to soften each dot. | Change the strength of the z-based intensity. Watch for distracting overdraw and aliasing. |
| Interpolation and easing | `useFrame` updates uniforms and damped rotation using elapsed time. Motion animates panel transitions and GSAP ScrollTrigger runs chapter reveals. These layers target different elements. | Enable reduced motion mid-page. Verify static art, exact layout, and the same actions. Avoid hooking expensive updates directly to scroll handlers. |
| Navigation and pointer events | The mobile disclosure combines a linked ID, `aria-expanded`, Escape, and focus return. The visual layer reads desktop pointer coordinates and clamps drag. Touch stays available for vertical scrolling. | Navigate to demo with the keyboard and select a customer without using the plot. Avoid placing actionable controls inside an aria-hidden visual. |
| SEO and social preview | App Router derives the favicon and Open Graph image from special files. Sitemap URLs come from an explicitly configured origin. Auth availability and diagnostics discourage indexing. | Inspect the document titles and robots policy for two routes. Avoid putting the preview URL in production metadata. |
| Web Vitals and frontend tests | `capture-phase-07.mjs` measures LCP, CLS, resource timings and rAF cadence. Playwright covers actual routing and responsive behavior. axe checks a subset of accessibility rules. | Compare two runs using identical conditions. One headless action cannot establish production INP. |

## Interview checks

| Question | Answer |
| --- | --- |
| Why render the hero’s copy on the server? | The headline and CTA are available immediately. The optional renderer loads later. |
| Why choose a static fallback instead of retrying WebGL? | It preserves the composition, lowers resource use and gives lost contexts a stable recovery state. |
| Why do the model score and raw explanation use separate displays? | Calibration changes the numeric scale. Raw log-odds contributions cannot be read as percentage points. |
| What protects benchmark requests from private routing? | The BFF chooses one literal demo context and a fixed operation set. FastAPI still enforces scoped access. |
| Why use the same scale for both PCA axes? | Independent rescaling would visually stretch the fitted geometry. |
| Does a passing axe run prove WCAG compliance? | It covers detectable rules in the sampled page states. Keyboard, assistive technology, motion and content interpretation still need review. |

Further reading is in the [brand guide](../BRAND_GUIDELINES.md), [design system](../DESIGN_SYSTEM.md), [frontend architecture](../FRONTEND_ARCHITECTURE.md), [Three.js architecture](../THREE_JS_ARCHITECTURE.md), [hero guide](../HERO_VISUALIZATION.md), [motion](../MOTION_DESIGN.md), [WebGL performance](../WEBGL_PERFORMANCE.md), [responsive design](../RESPONSIVE_DESIGN.md), [accessibility](../ACCESSIBILITY.md) and [frontend performance](../FRONTEND_PERFORMANCE.md).
