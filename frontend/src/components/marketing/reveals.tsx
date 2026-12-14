"use client";

import { useEffect } from "react";

export function Reveals() {
  useEffect(() => {
    const preference = matchMedia("(prefers-reduced-motion: reduce)");
    let disposed = false;
    let restore: (() => void) | undefined;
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
              duration: 0.7,
              ease: "power2.out",
              stagger: 0.075,
              scrollTrigger: { trigger: section, start: "top 91%", once: true },
            },
          );
        }
      });
      restore = () => context.revert();
    }
    void activate();
    preference.addEventListener("change", activate);
    return () => {
      disposed = true;
      restore?.();
      preference.removeEventListener("change", activate);
    };
  }, []);
  return null;
}
