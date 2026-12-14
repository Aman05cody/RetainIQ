import type { Metadata } from "next";
import type { ReactNode } from "react";

import { ThemeProvider } from "@/components/layout/theme-provider";
import "./globals.css";

export const metadata: Metadata = {
  title: { default: "RetainIQ · Customer Intelligence, Reimagined", template: "%s · RetainIQ" },
  description: "Explainable churn intelligence, customer segmentation, and retention planning.",
  ...(process.env.SITE_ORIGIN ? { metadataBase: new URL(process.env.SITE_ORIGIN) } : {}),
};

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="en" suppressHydrationWarning>
      <body>
        <ThemeProvider>{children}</ThemeProvider>
      </body>
    </html>
  );
}
