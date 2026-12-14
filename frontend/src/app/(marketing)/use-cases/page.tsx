import type { Metadata } from "next";

import { Callout, EditorialList, PageIntro } from "@/components/marketing/editorial";
import { siteAlternates } from "@/lib/site-metadata";

export const metadata: Metadata = {
  alternates: siteAlternates("/use-cases"),
  title: "Use cases",
  description:
    "Explore intended subscription, SaaS, telecom, customer success, retention and BI workflows.",
};

export default function UseCases() {
  return (
    <>
      <PageIntro
        category="USE CASES"
        title="Different teams. A shared customer picture."
        intro="These workflows describe intended applications. The public example uses the IBM Telco benchmark."
      />
      <section className="shell site-section editorial-section">
        <h2>
          Start with
          <br />a decision.
        </h2>
        <EditorialList
          items={[
            [
              "Subscription businesses",
              "Review contract and service patterns and decide which cohorts deserve a closer look.",
            ],
            [
              "SaaS companies",
              "Explore how account attributes could support a review queue when validated against suitable dated outcomes.",
            ],
            [
              "Telecommunications",
              "Compare contract and service groupings in the public telecom benchmark.",
            ],
            [
              "Customer success teams",
              "Review a customer’s profile and the model drivers before planning follow-up.",
            ],
            [
              "Retention analysts",
              "Test budget, capacity, and treatment assumptions in a bounded planning scenario.",
            ],
            [
              "Business intelligence teams",
              "Compare scoped analytical tables and reconcile aggregates before sharing a report.",
            ],
          ]}
        />
      </section>
      <Callout />
    </>
  );
}
