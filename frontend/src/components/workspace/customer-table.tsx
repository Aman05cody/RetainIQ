"use client";

import { useState } from "react";
import Link from "next/link";
import { ArrowUpRight } from "lucide-react";
import type { components } from "@/types/platform.generated";
import { label, numeric, pct, Risk, Table } from "./primitives";

type Customer = components["schemas"]["Customer"];

export function CustomerTable({
  items,
  base,
  demo,
}: {
  items: Customer[];
  base: string;
  demo: boolean;
}) {
  const fields = [
    "Risk",
    "Propensity",
    "Segment",
    "Contract",
    "Monthly charge",
    "Value tier",
  ] as const;
  const [hidden, setHidden] = useState<string[]>([]);
  const [selected, setSelected] = useState<string[]>([]);
  const url = `${base}/predictions?references=${encodeURIComponent(selected.join(","))}`;
  return (
    <>
      <div className="table-controls">
        <details>
          <summary className="work-button">Columns</summary>
          <div>
            {fields.map((name) => (
              <label key={name} className="work-checkbox">
                <input
                  type="checkbox"
                  checked={!hidden.includes(name)}
                  onChange={() =>
                    setHidden(
                      hidden.includes(name)
                        ? hidden.filter((item) => item !== name)
                        : [...hidden, name],
                    )
                  }
                />{" "}
                {name}
              </label>
            ))}
          </div>
        </details>
        {selected.length > 0 && (
          <Link href={url} className="work-button">
            Score {selected.length} selected
          </Link>
        )}
      </div>
      <Table
        headers={["Select", "Customer", ...fields.filter((field) => !hidden.includes(field))]}
        rows={items.map((item) => {
          const id = item.customer_ref;
          const active = selected.includes(id);
          const cells = [
            <Risk key="risk" value={item.risk_category} />,
            pct(item.propensity),
            label(item.segment_id),
            label(item.features.contract),
            numeric(item.features.monthly_charges),
            label(item.value_tier),
          ];
          return [
            <input
              key="select"
              type="checkbox"
              aria-label={`Select customer ${id}`}
              checked={active}
              disabled={!active && selected.length >= (demo ? 8 : 32)}
              onChange={() =>
                setSelected(active ? selected.filter((value) => value !== id) : [...selected, id])
              }
            />,
            <Link
              key="ref"
              className="customer-link"
              href={`${base}/customers/${encodeURIComponent(id)}`}
              title={id}
            >
              {id.slice(0, 12)} <ArrowUpRight size={13} />
            </Link>,
            ...cells.filter((_, index) => !hidden.includes(fields[index])),
          ];
        })}
      />
    </>
  );
}
