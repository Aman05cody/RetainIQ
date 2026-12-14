# Frontend performance

Public editorial HTML renders on the server. The hero contains a lightweight CSS and SVG fallback, then imports Three.js and R3F when eligible. Routes that omit `HeroArt` omit that scene. Variable fonts are local. Charts use SVG or CSS bars with visible text and don't load a chart framework for the bounded preview.

Core Web Vitals describe visual loading (LCP), unexpected layout movement (CLS), and observed interaction latency (INP). Use an interaction sample or field telemetry for the third metric. `scripts/capture-phase-07.mjs` records the software default page's LCP, cumulative shifts without recent input and transferred JavaScript. It then enables the 3D scene to record script size and browser animation-frame cadence separately. A short dev-environment run does not establish a production percentile.

Run after building and starting the production server. On Windows configure the demo API in the server terminal. In a second PowerShell with working Chromium automation run from `frontend`.

```powershell
$env:PLAYWRIGHT_BASE_URL = 'http://127.0.0.1:3000'
npx.cmd playwright install chromium
node scripts/capture-phase-07.mjs
node scripts/measure-static.mjs
```

Output screenshots and measurements are written to `frontend/test-results/phase-07/` by default. Set `RETAINIQ_CAPTURE_DIR` to relocate them. On a Linux system with installed Chromium, set `PLAYWRIGHT_CHROMIUM_PATH` to the executable. Set `PLAYWRIGHT_SOFTWARE_GL=1` only when explicitly measuring the software WebGL path.

## Observations on the preview machine

A two-CPU Linux x86-64 environment on an AMD EPYC 7763 host ran Chromium 156.0.8078.79 at 1440 × 950. The opt-in capture forced ANGLE SwiftShader to exercise the software tier. It recorded 228,315 bytes of transferred JavaScript before loading 3D and 469,998 bytes after loading it. In this run Chromium recorded 37.32 s LCP and 0.0007 CLS for the static default. The opted-in hero returned a browser rAF median interval of 150 ms and p95 of 766.6 ms across 36 intervals. These timings describe a resource-constrained headless environment. They leave the software 3D experience below a smooth rendering target and justify leaving it opt-in. Field INP and performance on a physical Windows integrated GPU remain unmeasured.

A separate static pass with WebGL disabled traced the largest contentful candidate to the SVG poster. The final layout prefers an encoded WebP from the original SVG to reduce browser vector painting cost. The SVG remains the vector master and a fallback for browsers without the selected format. See [the recording used to tune the software renderer](assets/phase-07/software-browser-run.json).

The final static check disabled GPU and WebGL, used reduced motion and preloaded the two Latin WOFF2 faces. It measured 3.67 s LCP at 1440 × 950 and 2.93 s at 390 × 844, with zero observed layout shift in either navigation. An earlier mobile pass measured 0.224 layout shift before font preloading and fixed headline line breaks. The final two samples transferred 114,046 bytes each for the WebP poster, including response overhead. The 2.5 s LCP optimization target remains open. See [final static timings](assets/phase-07/static-browser-run.json).

## Browser captures

| Desktop | Mobile | Benchmark and pricing |
| --- | --- | --- |
| [Homepage](assets/phase-07/desktop-home.jpg) · [Static rendition](assets/phase-07/desktop-static.jpg) | [Homepage](assets/phase-07/mobile-home.jpg) | [Portfolio overview](assets/phase-07/showcase.jpg) |
| [Full homepage](assets/phase-07/desktop-page.jpg) | [Full homepage](assets/phase-07/mobile-page.jpg) | [SHAP](assets/phase-07/shap.jpg) |
| [Animated hero capture](assets/phase-07/hero.jpg) | [Open menu](assets/phase-07/mobile-navigation.jpg) | [Customer segments](assets/phase-07/segments.jpg) |
|  |  | [Exposure](assets/phase-07/exposure.jpg) |
|  |  | [Retention scenario](assets/phase-07/retention.jpg) |
|  |  | [Pricing](assets/phase-07/pricing.jpg) |
|  |  | [Live demo](assets/phase-07/demo.jpg) |
