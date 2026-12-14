import type { Metadata } from "next";
import { Callout, EditorialList, HowItWorks, PageIntro } from "@/components/marketing/editorial";
import { Reveals } from "@/components/marketing/reveals";
import { siteAlternates } from "@/lib/site-metadata";

export const metadata: Metadata = {
  alternates: siteAlternates("/platform"),
  title: "Platform",
  description:
    "Follow customer data from CSV validation through interpretable retention scenarios.",
};

export default function Platform() {
  return (
    <>
      <PageIntro
        category="THE PLATFORM"
        title="A clearer view of customer risk."
        intro="Connect customer attributes, benchmark model scores, segmentation, and financial exposure in one review workflow."
      />
      <HowItWorks />
      <section className="shell site-section editorial-section" data-story>
        <div data-reveal>
          <p className="eyebrow">
            <span className="eyebrow-mark" /> CAPABILITIES
          </p>
          <h2>
            From import
            <br />
            to review.
          </h2>
        </div>
        <EditorialList
          items={[
            [
              "CSV ingestion and validation",
              "Validate files against the published schema, track processing jobs, and review excluded rows through the backend.",
            ],
            [
              "Churn intelligence and SHAP",
              "Read calibrated propensity, the assigned risk category and feature contributions on the raw model scale.",
            ],
            [
              "Segments and customer mapping",
              "Compare fitted groups or inspect the public PCA preview. The full analytical 3D map is planned.",
            ],
            [
              "Customer 360 and revenue exposure",
              "Put a customer score alongside subscription attributes and listed charges. Revenue exposure uses the benchmark proxy.",
            ],
            [
              "Retention planning and exports",
              "Review bounded scenarios and generate tenant-scoped exports via the API. Power BI dashboard development is planned.",
            ],
            [
              "AI analytics copilot",
              "Planned. The current public demo covers model, segmentation, exposure, profile and scenario views.",
            ],
          ]}
        />
      </section>
      <Callout />
      <Reveals />
    </>
  );
}
