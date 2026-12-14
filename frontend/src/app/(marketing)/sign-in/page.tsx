import type { Metadata } from "next";
import Link from "next/link";
import { ArrowUpRight } from "lucide-react";

import { PageIntro } from "@/components/marketing/editorial";

export const metadata: Metadata = {
  title: "Sign in",
  description: "RetainIQ workspace sign-in availability and public demo access.",
  robots: { index: false, follow: true },
};
export default function SignIn() {
  return (
    <>
      <PageIntro
        category="WORKSPACE ACCESS"
        title="Sign-in availability"
        intro="Access a private organization workspace with your configured account. The public benchmark is available without a workspace account."
      />
      <div className="shell compact-section">
        <Link href="/workspace-login" className="site-button button-outlined">
          Workspace sign in
        </Link>
        <Link href="/demo" className="site-button button-primary">
          Explore live demo <ArrowUpRight size={17} />
        </Link>
      </div>
    </>
  );
}
