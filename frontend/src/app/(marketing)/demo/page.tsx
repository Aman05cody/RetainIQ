import type { Metadata } from "next";
import Link from "next/link";

import { PageIntro } from "@/components/marketing/editorial";
import { Showcase } from "@/components/marketing/showcase";
import { siteAlternates } from "@/lib/site-metadata";

export const metadata: Metadata = {
  alternates: siteAlternates("/demo"),
  title: "Live demo",
  description:
    "Explore real inference, customer profiles, and retention planning on the public IBM Telco benchmark.",
};

export default function Demo() {
  return (
    <>
      <PageIntro
        category="LIVE DEMO"
        title="Explore the intelligence."
        intro="Use the isolated IBM Telco benchmark to score an illustrative customer, compare segments, or test a retention scenario."
      />
      <section className="shell demo-section" aria-label="Public benchmark workspace">
        <Link href="/dashboard" className="site-button button-primary">
          Open benchmark dashboard
        </Link>
        <Showcase />
        <p className="model-note">
          The demo reads public benchmark records. Retention scenarios use explicit assumptions.{" "}
          <Link href="/resources">Read the methodology.</Link>
        </p>
      </section>
    </>
  );
}
