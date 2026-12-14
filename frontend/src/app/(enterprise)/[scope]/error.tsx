"use client";

import Link from "next/link";

export default function WorkspaceError({ reset }: { reset: () => void }) {
  return (
    <section className="work-panel work-error">
      <h1>Workspace data is unavailable</h1>
      <p>The service may be temporarily unavailable, or the workspace session may have expired.</p>
      <button className="work-button" onClick={reset}>
        Try again
      </button>{" "}
      <Link href="/workspace-login">Workspace sign in</Link>
    </section>
  );
}
