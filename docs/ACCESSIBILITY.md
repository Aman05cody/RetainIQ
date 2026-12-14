# Phase 7 accessibility

The site has a skip link, semantic landmarks, visible focus, labeled inputs, descriptive CTAs, and native heading hierarchy. The mobile disclosure supports touch, keyboard dismissal and focus return. Tabs provide roving tab stops, Arrow Left/Right, Home and End. The segment plot has a text summary, segment metadata and a native customer selector for keyboard access. Bars include their numerical labels and signed contributions.

Reduced motion turns off the hero scene and editorial motion. The decorative canvas is hidden from assistive technology and requires no pointer interaction for essential content. The software renderer starts on a static poster with an enable control. The same button keeps focus as it becomes a pause control. Users can also reset orientation. Analytics loaders and errors use status regions and the error UI offers retry.

Use a keyboard to open the menu, cancel it with Escape and return to the trigger. Tab to the live demo, navigate the preview using arrows, and open a sampled Customer 360 profile without a mouse. Turn off WebGL and repeat. Run the axe checks in `frontend/e2e/phase-07.spec.ts`. Automated checks cover some WCAG criteria. Manual assistive-technology and contrast review remain part of release validation.
