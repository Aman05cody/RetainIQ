import "server-only";

import type { Metadata } from "next";

export function siteAlternates(path: string): Metadata["alternates"] {
  const origin = process.env.SITE_ORIGIN;
  if (!origin) return undefined;
  return { canonical: new URL(path, origin).href };
}
