# Motion and scroll storytelling

R3F owns the scene’s position and rendering cadence. GSAP owns editorial entrance transforms under `[data-story]`. Motion for React owns the result panel’s transition. CSS owns button hover, navigation feedback and the canvas crossfade. No two systems write the same transform on the same element.

`reveals.tsx` loads GSAP and ScrollTrigger only when motion is allowed. A context captures selectors and effects so unmount and preference changes can revert them. Each chapter reveal uses a small y-offset and eased opacity, triggered as the section reaches the viewport. Pages retain normal scrolling and navigation. There is no pinned content.

`hero-art.tsx` writes inputs to refs. `scene.tsx` damps camera-facing rotation as `target + (current - target) × exp(-speed × delta)`. Delta time makes the approach similar across frame rates. The GPU formation uses exponential ease toward the destination.

Exercise. Toggle reduced motion while the homepage is visible. The poster and all text should remain available and the WebGL canvas should go away. Change the ease constants in a scratch branch and observe whether the effect starts to distract from the CTA.
