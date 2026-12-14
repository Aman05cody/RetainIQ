import type { ReactNode } from "react";
import localFont from "next/font/local";
import Link from "next/link";

import { Navigation, Wordmark } from "@/components/marketing/navigation";
import "./site.css";

const manrope = localFont({
  src: "../../../node_modules/@fontsource-variable/manrope/files/manrope-latin-wght-normal.woff2",
  variable: "--site-body",
  weight: "200 800",
  display: "swap",
});
const spaceGrotesk = localFont({
  src: "../../../node_modules/@fontsource-variable/space-grotesk/files/space-grotesk-latin-wght-normal.woff2",
  variable: "--site-display",
  weight: "300 700",
  display: "swap",
});

export default function MarketingLayout({ children }: { children: ReactNode }) {
  return (
    <div className={`marketing ${manrope.variable} ${spaceGrotesk.variable}`}>
      <a href="#main-content" className="skip-navigation">
        Skip to content
      </a>
      <Navigation />
      <main id="main-content" tabIndex={-1}>
        {children}
      </main>
      <footer className="site-footer">
        <div className="shell footer-grid">
          <div>
            <Wordmark />
            <p>Customer Intelligence, Reimagined.</p>
          </div>
          <div>
            <strong>Product</strong>
            <Link href="/platform">Platform</Link>
            <Link href="/intelligence">Intelligence</Link>
            <Link href="/demo">Live demo</Link>
          </div>
          <div>
            <strong>Project</strong>
            <Link href="/resources">Methodology and data</Link>
            <Link href="/pricing">Planned editions</Link>
            <Link href="/sign-in">Sign in</Link>
          </div>
        </div>
        <div className="shell footer-bottom">
          © 2026 RetainIQ <span>Independent customer intelligence project</span>
        </div>
      </footer>
    </div>
  );
}
