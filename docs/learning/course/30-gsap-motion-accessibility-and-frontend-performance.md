# Lecture 30 · GSAP Motion accessibility and frontend performance

## Prerequisites

Know a React effect and basic CSS transitions. Review the browser/client boundary in Lecture 27.

## Learning objectives

- Explain when RetainIQ uses GSAP and Motion.
- Measure static load and design equivalent reduced-motion and keyboard paths.

## Concepts and terminology

GSAP controls scroll-driven story reveals with a cleanup context. Motion manages selected view transitions in the marketing showcase. Essential content must render with normal readable styles if scripting, WebGL or motion support is absent.

The user's prefers-reduced-motion choice can change during a session. Query it before activating effects, respond to changes, and cancel scoped effects on unmount. Verify visible focus, keyboard order, links, touch targets and readable overflow at narrow widths.

LCP measures a render milestone, CLS measures layout instability, and INP measures responsiveness across interactions. A single simulated Chromium run is a useful regression sample and cannot estimate a field percentile.

## Formula or engineering rule

CLS sums instability scores within qualifying windows, with each shift score equal to impact fraction × distance fraction.

## Worked example

An illustrative shift with 0.50 impact and 0.20 distance contributes 0.10. In Phase 9 static homepage smoke samples, LCP was 1.144 s desktop and 0.668 s mobile, with CLS zero in each sample.

## Read the RetainIQ implementation

Open [frontend/src/components/marketing/reveals.tsx](../../../frontend/src/components/marketing/reveals.tsx#L10), lines 10–28. This excerpt is from the repository and may rely on surrounding definitions. Read the linked implementation before copying it.

```tsx
    async function activate() {
      restore?.();
      if (preference.matches) return;
      const [{ gsap }, { ScrollTrigger }] = await Promise.all([
        import("gsap"),
        import("gsap/ScrollTrigger"),
      ]);
      if (disposed || preference.matches) return;
      gsap.registerPlugin(ScrollTrigger);
      const context = gsap.context(() => {
        for (const section of document.querySelectorAll<HTMLElement>("[data-story]")) {
          const targets = [...section.querySelectorAll<HTMLElement>("[data-reveal]")];
          if (!targets.length) continue;
          gsap.fromTo(
            targets,
            { y: 16, opacity: 0.55 },
            {
              y: 0,
              opacity: 1,
```

1. Activate first restores any earlier animation context.
2. A reduced-motion preference skips imports and motion initialization.
3. Parallel imports defer the GSAP modules until needed.
4. A second preference check after the await handles slow loads and teardown.
5. gsap.context scopes generated effects; the story and reveal selectors mark which sections receive animation.

The companion guide explains the adjacent workflow and its assumptions. [docs/learning/PHASE_07_CREATIVE_FRONTEND.md](../../../docs/learning/PHASE_07_CREATIVE_FRONTEND.md)

## Workflow

```mermaid
flowchart LR
    N0["Server-rendered content"] --> N1
    N1["Motion preference"] --> N2
    N2["Deferred animation code"] --> N3
    N3["Scoped effect"] --> N4
    N4["Cleanup and static path"]
```

## Common mistakes

- Reading user preference only at initial mount.
- Comparing one Lighthouse-style run directly with field Core Web Vitals.

## Debugging

Use browser devtools to emulate reduced motion and navigate with Tab/Enter. Resize the viewport and compare scroll position, font and layout shift. Inspect network waterfall before deciding that a slow reveal caused a high LCP.

## Practice

List what happens if a user enables reduced motion while GSAP downloads. Then identify two controls to exercise without a mouse.

### Solution and how to verify it

The second preference check returns before registering the effect. The event also calls activate, which restores prior effects before checking the new value. Test the navigation menu and a showcase tab using keyboard focus.

## Interview questions

**Why clean up GSAP context on unmount?**

Cleanup removes listeners and restores inline styles across route changes.

**How would you measure performance on the target laptop?**

Record multiple cold and warm loads and interaction traces on physical hardware with the intended display scale and power settings.

## Quick revision

Motion adds guidance, semantics preserve access, and measurement depends on workload and device.
