# Marketing design system

| Token | Value | Role |
| --- | --- | --- |
| Night | `#080911` | Page foundation |
| Surface | `#10121f` | Preview panels |
| Paper | `#f6f4fe` | Primary text |
| Quiet | `#a9a9bf` | Supporting text |
| Violet | `#ab9dff` | Primary action and editorial accent |
| Cyan | `#74d6ee` | Focus and signal detail |
| Calm | `#81dac7` | Low-risk cues |
| Risk | `#f69b99` | Higher-risk cues |

`site.css` scopes tokens to `.marketing` and leaves the diagnostics theme intact. The shell clamps content to a maximum of 1,264px and adjusts its gutters at named breakpoints. The marketing layout preloads local Latin WOFF2 fonts through Next.js. The public nav, hero, chapter headers, segmented controls, data readouts and footer share that scale. Editorial groups use rules and whitespace. The benchmark is the primary bordered surface.

Build a new section by choosing a semantic heading and page width first. Use `PageIntro` for public detail routes and `EditorialList` for paired terms and explanations. Set the user’s primary action once per section. Test the smallest and largest widths before tuning the middle.

Exercise. Inspect the primary CTA and outline button in the browser. Change the violet token temporarily and check foreground contrast in both hover and focus states. An accent can look bright on black and still provide insufficient contrast when used as a text background.
