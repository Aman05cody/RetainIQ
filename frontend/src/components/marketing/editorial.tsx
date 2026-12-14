import Link from "next/link";
import { ArrowDownRight, ArrowUpRight } from "lucide-react";

const workflow = [
  [
    "Import & validate",
    "Bring a CSV into the workspace. Inspect the schema and rejected rows before scoring.",
  ],
  ["Score & segment", "Apply a versioned model, then compare customers across fitted groups."],
  [
    "Explain & prioritize",
    "Review the drivers behind risk and how exposure changes the order of follow-up.",
  ],
  [
    "Plan & evaluate",
    "Compare outreach assumptions. Track measured outcomes when dated feedback becomes available.",
  ],
];

export function HowItWorks() {
  return (
    <section className="workflow-section site-section" id="how-it-works" data-story>
      <div className="shell workflow-grid">
        <div data-reveal>
          <p className="eyebrow">
            <span className="eyebrow-mark" /> HOW IT WORKS
          </p>
          <h2>
            From raw data
            <br />
            to decisions.
          </h2>
          <p>Follow the signal from the first import to a scenario your team can review.</p>
          <Link href="/platform" className="text-link">
            Walk through the platform <ArrowDownRight size={17} />
          </Link>
        </div>
        <ol className="workflow-steps">
          {workflow.map(([title, description], index) => (
            <li key={title} data-reveal>
              <span>0{index + 1}</span>
              <div>
                <h3>{title}</h3>
                <p>{description}</p>
              </div>
            </li>
          ))}
        </ol>
      </div>
    </section>
  );
}

export function Callout() {
  return (
    <section className="shell site-section final-callout">
      <div>
        <p className="eyebrow">
          <span className="eyebrow-mark" /> EXPLORE RETAINIQ
        </p>
        <h2>Follow a real signal.</h2>
        <p>Explore the public benchmark, from the first prediction to a retention scenario.</p>
      </div>
      <Link href="/demo" className="site-button button-primary">
        Explore live demo <ArrowUpRight size={17} />
      </Link>
    </section>
  );
}

export function PageIntro({
  category,
  title,
  intro,
}: {
  category: string;
  title: string;
  intro: string;
}) {
  return (
    <header className="shell page-intro">
      <p className="eyebrow">
        <span className="eyebrow-mark" /> {category}
      </p>
      <h1>{title}</h1>
      <p>{intro}</p>
    </header>
  );
}

export function EditorialList({ items }: { items: readonly (readonly [string, string])[] }) {
  return (
    <dl className="editorial-list">
      {items.map(([term, details]) => (
        <div key={term}>
          <dt>{term}</dt>
          <dd>{details}</dd>
        </div>
      ))}
    </dl>
  );
}
