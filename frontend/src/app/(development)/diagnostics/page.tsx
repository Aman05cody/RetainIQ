export const metadata = { title: "Diagnostics", robots: { index: false, follow: false } };

import { Terminal } from "lucide-react";
import { Suspense } from "react";

import { HealthLoading, HealthPanel } from "@/components/diagnostics/health-panel";
import { RefreshButton } from "@/components/diagnostics/refresh-button";
import { ThemeToggle } from "@/components/layout/theme-toggle";

export const dynamic = "force-dynamic";

export default function DevelopmentPage() {
  return (
    <div className="mx-auto max-w-5xl px-5 sm:px-10">
      <header className="flex min-h-20 items-center justify-between border-b border-border">
        <span className="flex items-center gap-3 text-lg font-semibold tracking-tight">
          <span
            className="grid size-8 place-items-center rounded border border-border text-success"
            aria-hidden="true"
          >
            <Terminal className="size-4" />
          </span>
          RetainIQ
        </span>
        <ThemeToggle />
      </header>

      <main className="mx-auto max-w-2xl py-14 sm:py-24">
        <h1 className="text-3xl font-semibold tracking-tight sm:text-5xl">Development status</h1>
        <p className="mt-4 text-base text-muted-foreground">
          Verify the connection between Next.js and FastAPI.
        </p>

        <section
          aria-labelledby="health-heading"
          className="mt-9 overflow-hidden rounded-lg border border-border bg-card shadow-panel"
        >
          <div className="flex flex-wrap items-center justify-between gap-4 border-b border-border p-5 sm:p-7">
            <div>
              <h2 id="health-heading" className="font-semibold">
                API health
              </h2>
              <p className="mt-1 font-mono text-xs text-muted-foreground">GET /api/v1/health</p>
            </div>
            <RefreshButton />
          </div>
          <Suspense fallback={<HealthLoading />}>
            <HealthPanel />
          </Suspense>
        </section>
      </main>
    </div>
  );
}
