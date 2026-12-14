import type { Metadata } from "next";
import Link from "next/link";

import { EditorialList, PageIntro } from "@/components/marketing/editorial";
import { Showcase } from "@/components/marketing/showcase";
import { siteAlternates } from "@/lib/site-metadata";

export const metadata: Metadata = {
  alternates: siteAlternates("/intelligence"),
  title: "Intelligence",
  description:
    "Inspect benchmark churn propensity, SHAP explanations, fitted customer segments and exposure.",
};

const sections = [
  {
    id: "prediction",
    title: "Prediction is only the beginning.",
    text: "The frozen model gives a calibrated propensity for the benchmark label. The raw model score can be decomposed into a baseline and signed SHAP contributions.",
    view: "explain",
  },
  {
    id: "segments",
    title: "See the groups in the data.",
    text: "The projection shows the first two fitted principal components. Overlapping groups keep their original coordinates.",
    view: "segments",
  },
  {
    id: "exposure",
    title: "Put risk in financial context.",
    text: "Compare propensity-weighted exposure across segments, using listed charges in source units.",
    view: "exposure",
  },
] as const;

export default function Intelligence() {
  return (
    <>
      <PageIntro
        category="INTELLIGENCE"
        title="Understand what the data is telling you."
        intro="Inspect a real public benchmark and see how scoring, explanations, and segmentation answer different questions."
      />
      <div className="shell intelligence-pages">
        {sections.map(({ id, title, text, view }) => (
          <section id={id} className="intelligence-chapter" key={id}>
            <div className="section-header">
              <h2>{title}</h2>
              <p>{text}</p>
            </div>
            <Showcase initial={view} />
          </section>
        ))}
        <EditorialList
          items={[
            [
              "Model scope",
              "The current score is cross-sectional benchmark propensity. It has no validated future time horizon.",
            ],
            [
              "Interpretation",
              "A model attribution describes an association. A what-if score difference describes sensitivity.",
            ],
          ]}
        />
        <Link href="/demo" className="text-link">
          Open the full public preview
        </Link>
      </div>
    </>
  );
}
