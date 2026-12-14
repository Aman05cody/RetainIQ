import type { Metadata } from "next";
import Link from "next/link";
import {
  ArrowDown,
  ArrowRight,
  ArrowUpRight,
  ScanLine,
  Workflow,
  ChartNoAxesCombined,
} from "lucide-react";

import { HeroArt } from "@/components/marketing/hero-art";
import { Reveals } from "@/components/marketing/reveals";
import { Showcase } from "@/components/marketing/showcase";
import { Callout, HowItWorks } from "@/components/marketing/editorial";
import { siteAlternates } from "@/lib/site-metadata";

export const metadata: Metadata = {
  alternates: siteAlternates("/"),
  title: { absolute: "RetainIQ · Customer Intelligence, Reimagined" },
  description:
    "Explore explainable churn intelligence, customer segments, and retention planning with RetainIQ.",
};

export default function Home() {
  return (
    <>
      <section className="hero" aria-labelledby="hero-heading">
        <div className="shell hero-grid">
          <HeroArt />
          <div className="hero-copy">
            <p className="eyebrow">
              <span className="eyebrow-mark" /> CUSTOMER INTELLIGENCE, REIMAGINED
            </p>
            <h1 id="hero-heading">
              See the signals.
              <br />
              <span>
                Retain what
                <br /> matters.
              </span>
            </h1>
            <p className="hero-description">
              Turn complex customer data into explainable churn intelligence, meaningful segments,
              and clearer retention decisions.
            </p>
            <div className="hero-actions">
              <Link href="/demo" className="site-button button-primary">
                Explore live demo <ArrowUpRight size={17} />
              </Link>
              <Link href="#platform" className="site-button button-outlined">
                Discover the platform <ArrowDown size={15} />
              </Link>
            </div>
          </div>
          <div className="hero-caption">
            <span /> THE INTELLIGENCE CONTINUUM <i /> PROCEDURAL VISUALIZATION
          </div>
        </div>
      </section>

      <div className="signal-strip">
        <div className="shell signal-grid">
          <Link href="/intelligence#prediction">
            <ScanLine />
            <span>
              Explainable predictions<small>See the drivers behind each score</small>
            </span>
            <ArrowUpRight />
          </Link>
          <Link href="/intelligence#segments">
            <Workflow />
            <span>
              Customer segmentation<small>Explore patterns across the portfolio</small>
            </span>
            <ArrowUpRight />
          </Link>
          <Link href="/intelligence#exposure">
            <ChartNoAxesCombined />
            <span>
              Revenue exposure<small>Put customer risk in financial context</small>
            </span>
            <ArrowUpRight />
          </Link>
        </div>
      </div>

      <section id="platform" className="shell site-section" data-story>
        <div className="section-header">
          <div data-reveal>
            <p className="eyebrow">
              <span className="eyebrow-mark" /> THE PLATFORM
            </p>
            <h2>Clarity you can act on.</h2>
          </div>
          <p data-reveal>
            Go from a portfolio signal to the customer, the model drivers and the next question
            worth asking.
          </p>
        </div>
        <Showcase />
      </section>

      <HowItWorks />
      <section className="site-section trust-section" data-story>
        <div className="shell section-header">
          <div data-reveal>
            <p className="eyebrow">
              <span className="eyebrow-mark" /> TECHNICAL TRANSPARENCY
            </p>
            <h2>Inspect the evidence.</h2>
          </div>
          <div data-reveal>
            <p>
              Explore the public benchmark, its calibrated model, and the assumptions behind the
              analysis.
            </p>
            <Link href="/resources" className="text-link">
              Read the methodology <ArrowRight size={16} />
            </Link>
          </div>
        </div>
      </section>
      <Callout />
      <Reveals />
    </>
  );
}
