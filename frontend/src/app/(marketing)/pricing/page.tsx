import type { Metadata } from "next";
import Link from "next/link";
import { ArrowUpRight } from "lucide-react";

import { PageIntro } from "@/components/marketing/editorial";
import { siteAlternates } from "@/lib/site-metadata";

export const metadata: Metadata = {
  alternates: siteAlternates("/pricing"),
  title: "Pricing",
  description:
    "Compare the public Explorer demo and the planned Professional and Business editions.",
};

const plans = [
  {
    name: "Explorer",
    status: "Available demo",
    details: "Explore a real public benchmark.",
    features: [
      "Calibrated churn propensity",
      "SHAP and PCA previews",
      "Retention scenario sandbox",
    ],
  },
  {
    name: "Professional",
    status: "Planned edition",
    details: "For a team reviewing one customer portfolio.",
    features: ["Private workspace experience", "Customer review workflow", "Repeatable reporting"],
  },
  {
    name: "Business",
    status: "Planned edition",
    details: "For organizations coordinating analytical work.",
    features: ["Team permissions", "Broader reporting workflows", "Monitoring foundations"],
  },
];

export default function Pricing() {
  return (
    <>
      <PageIntro
        category="PRICING"
        title="Start by exploring."
        intro="Explorer gives you access to the public benchmark. Professional and Business are illustrative editions. Commercial terms are pending."
      />
      <section aria-label="Edition comparison" className="shell pricing-grid">
        {plans.map(({ name, status, details, features }, i) => (
          <article key={name} className={i === 0 ? "plan-card plan-current" : "plan-card"}>
            <span className="eyebrow">{status}</span>
            <h2>{name}</h2>
            <p>{details}</p>
            <ul>
              {features.map((feature) => (
                <li key={feature}>{feature}</li>
              ))}
            </ul>
            {i === 0 && (
              <Link className="site-button button-primary" href="/demo">
                Explore live demo <ArrowUpRight size={16} />
              </Link>
            )}
          </article>
        ))}
      </section>
    </>
  );
}
