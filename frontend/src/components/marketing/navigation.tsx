"use client";

import { ArrowUpRight, Menu, X } from "lucide-react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useRef, useState } from "react";

const links = [
  ["Platform", "/platform"],
  ["Intelligence", "/intelligence"],
  ["Use Cases", "/use-cases"],
  ["Pricing", "/pricing"],
  ["Resources", "/resources"],
] as const;

export function Wordmark() {
  return (
    <Link className="brand-wordmark" href="/" aria-label="RetainIQ home">
      {/* The vector brand mark is a tiny immutable local asset. */}
      {/* eslint-disable-next-line @next/next/no-img-element */}
      <img alt="" width={34} height={34} src="/brand/symbol.svg" />{" "}
      <span>
        Retain<span>IQ</span>
      </span>
    </Link>
  );
}

export function Navigation() {
  const pathname = usePathname();
  const [openPath, setOpenPath] = useState<string | null>(null);
  const open = openPath === pathname;
  const [scrolled, setScrolled] = useState(false);
  const toggle = useRef<HTMLButtonElement>(null);
  const nav = useRef<HTMLElement>(null);

  useEffect(() => {
    const update = () => setScrolled(window.scrollY > 24);
    update();
    window.addEventListener("scroll", update, { passive: true });
    return () => window.removeEventListener("scroll", update);
  }, []);
  useEffect(() => {
    if (!open) return;
    const close = (event: KeyboardEvent) => {
      if (event.key === "Escape") {
        setOpenPath(null);
        toggle.current?.focus();
      }
    };
    const outside = (event: PointerEvent) => {
      if (event.target instanceof Node && !nav.current?.contains(event.target)) setOpenPath(null);
    };
    window.addEventListener("keydown", close);
    window.addEventListener("pointerdown", outside);
    return () => {
      window.removeEventListener("keydown", close);
      window.removeEventListener("pointerdown", outside);
    };
  }, [open]);
  return (
    <header className={scrolled ? "site-header is-scrolled" : "site-header"}>
      <nav ref={nav} aria-label="Primary" className="site-nav shell">
        <Wordmark />
        <div className="site-links">
          {links.map(([label, href]) => (
            <Link key={href} href={href} aria-current={pathname === href ? "page" : undefined}>
              {label}
            </Link>
          ))}
        </div>
        <div className="nav-actions">
          <Link className="sign-link" href="/sign-in">
            Sign in
          </Link>
          <Link className="site-button button-nav" href="/demo">
            Live demo <ArrowUpRight size={14} />
          </Link>
        </div>
        <button
          type="button"
          ref={toggle}
          className="menu-toggle"
          aria-label={open ? "Close navigation" : "Open navigation"}
          aria-expanded={open}
          aria-controls="mobile-nav"
          onClick={() => setOpenPath(open ? null : pathname)}
        >
          {open ? <X size={23} /> : <Menu size={23} />}
        </button>
        <div id="mobile-nav" className="menu-popover" hidden={!open}>
          {[...links, ["Sign in", "/sign-in"], ["Explore live demo", "/demo"]].map(
            ([label, href]) => (
              <Link
                key={href}
                href={href}
                aria-current={pathname === href ? "page" : undefined}
                onClick={() => setOpenPath(null)}
              >
                {label}
                <ArrowUpRight size={16} />
              </Link>
            ),
          )}
        </div>
      </nav>
    </header>
  );
}
