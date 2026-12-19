import { notFound } from "next/navigation";
import { workspace, uuid } from "@/lib/workspace/scope";
import { first, readFilters, type Query } from "@/lib/workspace/filters";
import { Copilot } from "@/components/workspace/copilot";
import { customerRef } from "@/lib/workspace/copilot-contract";
import { Overview } from "@/components/workspace/overview";
import { CustomerDetail, Customers } from "@/components/workspace/customers";
import {
  Datasets,
  Models,
  Predictions,
  Reports,
  Revenue,
  Segments,
  Settings,
} from "@/components/workspace/pages";

import { IntelligenceMap, Retention, Simulator } from "@/components/workspace/intelligence";

export default async function WorkspacePage({
  params,
  searchParams,
}: {
  params: Promise<{ scope: string; parts?: string[] }>;
  searchParams: Promise<Query>;
}) {
  const [{ scope, parts = [] }, query] = await Promise.all([params, searchParams]);
  const [page, id] = parts;
  if (parts.length > 2 || (id && page !== "customers")) notFound();
  const context = await workspace(scope);
  const filters = readFilters(query);
  switch (page) {
    case undefined:
      return <Overview context={context} filters={filters} />;
    case "customers":
      return id ? (
        (context.demo ? /^[a-f0-9]{24}$/.test(id) : uuid.test(id)) ? (
          <CustomerDetail context={context} id={id} explain={first(query, "explain") === "true"} />
        ) : (
          notFound()
        )
      ) : (
        <Customers context={context} filters={filters} />
      );
    case "predictions":
      return (
        <Predictions context={context} references={first(query, "references")?.slice(0, 1500)} />
      );
    case "segments":
      return <Segments context={context} filters={filters} />;
    case "revenue":
      return <Revenue context={context} filters={filters} />;
    case "map":
      return <IntelligenceMap context={context} filters={filters} />;
    case "retention":
      return <Retention context={context} filters={filters} />;
    case "simulator": {
      const ref = first(query, "customer");
      const id = ref && (context.demo ? /^[a-f0-9]{24}$/.test(ref) : uuid.test(ref)) ? ref : "";
      return <Simulator context={context} id={id} />;
    }
    case "copilot": {
      const segment = first(query, "segment");
      return (
        <Copilot
          key={context.actor}
          base={context.base}
          demo={context.demo}
          history={context.history}
          actor={context.actor}
          available={context.demo || Boolean(process.env.GROQ_API_KEY?.trim())}
          customer={customerRef(first(query, "customer"), context.demo)}
          segment={segment && /^S\d{2}$/i.test(segment) ? segment.toUpperCase() : undefined}
        />
      );
    }
    case "models":
      return <Models context={context} />;
    case "datasets": {
      const value = first(query, "quality");
      return <Datasets context={context} quality={value && uuid.test(value) ? value : undefined} />;
    }
    case "reports":
      return <Reports context={context} kind={first(query, "kind")} />;
    case "settings":
      return (
        <Settings context={context} access={first(query, "access")} job={first(query, "job")} />
      );
    default:
      notFound();
  }
}
