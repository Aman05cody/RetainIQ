import type { Metadata } from "next";
import Link from "next/link";

import { EditorialList, PageIntro } from "@/components/marketing/editorial";
import { siteAlternates } from "@/lib/site-metadata";

export const metadata: Metadata = {
  alternates: siteAlternates("/resources"),
  title: "Resources",
  description:
    "Read about the public benchmark, frozen model evaluation, explanations, and responsible interpretation.",
};

export default function Resources() {
  return (
    <>
      <PageIntro
        category="RESOURCES"
        title="Methodology and data."
        intro="See what powers the public preview, how its outputs were produced, and where its limitations matter."
      />
      <section className="shell site-section editorial-section">
        <div>
          <h2>Technical notes</h2>
          <Link className="text-link" href="/api/public/model">
            Read the current model metadata (JSON)
          </Link>
          <Link
            className="text-link"
            href="https://community.ibm.com/accelerators/catalog/content/Telco-customer-churn"
          >
            IBM Telco benchmark
          </Link>
        </div>
        <EditorialList
          items={[
            [
              "Dataset and evaluation",
              "The IBM Telco public cross section is validated before analysis. The frozen pipeline separates fitting, probability calibration, threshold selection and held-out evaluation.",
            ],
            [
              "Model explanations",
              "Signed SHAP contributions add to the raw model output around a baseline. Calibrated probabilities are shown separately.",
            ],
            [
              "Financial and planning scope",
              "The exposure proxy weights listed charges by model propensity. Currency and forward churn horizon are unknown. Scenario effects are user assumptions.",
            ],
            [
              "Workspace isolation",
              "Private API calls require signed user tokens and organization membership. The public demo uses a separate read-only benchmark viewer.",
            ],
          ]}
        />
      </section>
    </>
  );
}
