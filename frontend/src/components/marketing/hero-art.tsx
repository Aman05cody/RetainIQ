"use client";

import { Pause, Play, RotateCcw } from "lucide-react";
import dynamic from "next/dynamic";
import { Component, useCallback, useEffect, useRef, useState, type ReactNode } from "react";

const Scene = dynamic(() => import("./scene"), { ssr: false });

class SceneBoundary extends Component<{ children: ReactNode }, { failed: boolean }> {
  state = { failed: false };
  static getDerivedStateFromError() {
    return { failed: true };
  }
  render() {
    return this.state.failed ? null : this.props.children;
  }
}

export function HeroArt() {
  const region = useRef<HTMLDivElement>(null);
  const input = useRef({ x: 0, y: 0, scroll: 0, drag: 0 });
  const drag = useRef<{ start: number; angle: number } | null>(null);
  const [settings, setSettings] = useState({ enabled: false, compact: false, software: false });
  const [onscreen, setOnscreen] = useState(false);
  const [visited, setVisited] = useState(false);
  const [visible, setVisible] = useState(true);
  const [paused, setPaused] = useState(false);
  const [optedIn, setOptedIn] = useState(false);
  const [ready, setReady] = useState(false);
  const onReady = useCallback(() => setReady(true), []);
  const onLost = useCallback((event: Event) => {
    event.preventDefault();
    setReady(false);
    setSettings({ enabled: false, compact: false, software: false });
  }, []);

  useEffect(() => {
    const regionElement = region.current;
    if (!regionElement) return;
    const motion = matchMedia("(prefers-reduced-motion: reduce)");
    const compact = matchMedia("(max-width: 767px), (pointer: coarse)");
    function configure() {
      const probe = !motion.matches
        ? document.createElement("canvas").getContext("webgl2", { powerPreference: "low-power" })
        : null;
      const enabled = probe !== null;
      const extension = probe?.getExtension("WEBGL_debug_renderer_info");
      const renderer = extension
        ? String(probe?.getParameter(extension.UNMASKED_RENDERER_WEBGL))
        : "";
      const software = /swiftshader|llvmpipe|software rasterizer/i.test(renderer);
      probe?.getExtension("WEBGL_lose_context")?.loseContext();
      if (!enabled) setReady(false);
      setSettings({ enabled, compact: compact.matches, software });
    }
    const canIdle = typeof requestIdleCallback === "function";
    const idle = canIdle
      ? requestIdleCallback(configure, { timeout: 850 })
      : window.setTimeout(configure, 50);
    const observer = new IntersectionObserver(([entry]) => {
      setOnscreen(entry.isIntersecting);
      if (entry.isIntersecting) setVisited(true);
    });
    observer.observe(regionElement);
    const visibility = () => setVisible(!document.hidden);
    const scroll = () => {
      input.current.scroll = Math.max(
        0,
        Math.min(window.scrollY / (regionElement.offsetHeight || 1), 1),
      );
    };
    motion.addEventListener("change", configure);
    compact.addEventListener("change", configure);
    document.addEventListener("visibilitychange", visibility);
    window.addEventListener("scroll", scroll, { passive: true });
    visibility();
    scroll();
    return () => {
      if (canIdle) cancelIdleCallback(idle);
      else window.clearTimeout(idle);
      observer.disconnect();
      document.removeEventListener("visibilitychange", visibility);
      window.removeEventListener("scroll", scroll);
      compact.removeEventListener("change", configure);
      motion.removeEventListener("change", configure);
    };
  }, []);

  const interactive = settings.enabled && (!settings.software || optedIn);
  return (
    <div
      ref={region}
      className="hero-art"
      data-renderer={ready && interactive ? "webgl" : "static"}
      data-graphics-tier={
        settings.software ? "software" : settings.compact ? "compact" : "standard"
      }
    >
      <div className="art-coordinate art-corner-tl" aria-hidden="true">
        FIG. 01 <span> / </span> CONTINUUM
      </div>
      <div className="art-coordinate art-corner-tr" aria-hidden="true">
        SIGNAL FIELD <i />
      </div>
      <div className="art-visual" aria-hidden="true">
        <div className="art-wash" />
        <div className="art-poster" />
        <div
          className={ready && interactive ? "art-canvas is-rendering" : "art-canvas"}
          onPointerDown={(event) => {
            if (!ready || event.pointerType === "touch") return;
            drag.current = { start: event.clientX, angle: input.current.drag };
            event.currentTarget.setPointerCapture(event.pointerId);
          }}
          onPointerUp={() => {
            drag.current = null;
          }}
          onPointerCancel={() => {
            drag.current = null;
          }}
          onPointerMove={(event) => {
            if (!ready || event.pointerType === "touch") return;
            const bounds = event.currentTarget.getBoundingClientRect();
            input.current.x = ((event.clientX - bounds.left) / bounds.width) * 2 - 1;
            input.current.y = ((event.clientY - bounds.top) / bounds.height) * 2 - 1;
            if (drag.current) {
              input.current.drag = Math.max(
                -0.62,
                Math.min(0.62, drag.current.angle + (event.clientX - drag.current.start) * 0.003),
              );
            }
          }}
          onPointerLeave={() => {
            input.current.x = 0;
            input.current.y = 0;
          }}
        >
          {interactive && visited && (
            <SceneBoundary>
              <Scene
                count={settings.software ? 1800 : settings.compact ? 2600 : undefined}
                active={visible && onscreen && !paused}
                input={input}
                ready={onReady}
                lost={onLost}
              />
            </SceneBoundary>
          )}
        </div>
      </div>
      <div className="art-coordinate art-corner-bl" aria-hidden="true">
        <span>X</span> / <span>Y</span> / <span>Z</span>
      </div>
      {settings.enabled && (settings.software || ready) && (
        <div className="art-controls">
          <button
            type="button"
            aria-label={
              settings.software && !optedIn
                ? "Enable 3D artwork"
                : !ready
                  ? "Loading 3D artwork"
                  : paused
                    ? "Play hero animation"
                    : "Pause hero animation"
            }
            aria-disabled={optedIn && !ready}
            onClick={() => {
              if (!interactive) setOptedIn(true);
              else if (ready) setPaused(!paused);
            }}
          >
            {paused || !ready ? <Play size={14} /> : <Pause size={14} />}
          </button>
          {ready && (
            <button
              type="button"
              aria-label="Reset sculpture orientation"
              onClick={() => {
                input.current.drag = 0;
              }}
            >
              <RotateCcw size={14} />
            </button>
          )}
        </div>
      )}
    </div>
  );
}
