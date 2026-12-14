"use server";

import { randomUUID } from "node:crypto";
import { revalidatePath } from "next/cache";
import { PlatformApiError } from "@/lib/api/platform";
import type { components } from "@/types/platform.generated";
import { workspace } from "./scope";

type Schema = components["schemas"];
export type Result = {
  error?: string;
  success?: string;
  prediction?: Schema["Prediction"];
  batch?: Schema["Predictions"];
  job?: Schema["Job"];
  quality?: Record<string, unknown>;
  simulation?: Schema["WhatIfResult"];
  scenario?: Schema["SnapshotAnalytics"];
  sensitivity?: { effect: number; selected: unknown; net: unknown }[];
};

const customerRef = /^(?:[0-9a-f]{24}|[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12})$/i;
const text = (form: FormData, key: string) => String(form.get(key) ?? "").trim();

function features(form: FormData): Schema["Features"] {
  return {
    tenure_months: Number(text(form, "tenure_months")),
    monthly_charges: Number(text(form, "monthly_charges")),
    contract: text(form, "contract"),
    internet_service: text(form, "internet_service"),
  };
}

function identifier(form: FormData) {
  const id = text(form, "customer");
  if (!customerRef.test(id)) throw new Error("Enter a valid customer reference.");
  return id;
}

export async function submitWorkspace(
  scope: string,
  operation: string,
  _previous: Result,
  form: FormData,
): Promise<Result> {
  const { api, canWrite, canArchive, base, demo } = await workspace(scope);
  try {
    const explain = form.get("explain") === "on";
    if (operation === "predict")
      return { prediction: await api.predict({ features: features(form), explain }) };
    if (operation === "batch") {
      const refs = text(form, "references")
        .split(/[\s,]+/)
        .filter(Boolean);
      const csv = form.get("batch_csv");
      if (csv instanceof File && csv.size) {
        if (csv.size > 4096) return { error: "Choose a customer-reference CSV up to 4 KB." };
        const [header, ...lines] = (await csv.text()).trim().split(/\r?\n/);
        if (header !== "customer_ref") return { error: "Use a single column named customer_ref." };
        refs.push(...lines.map((line) => line.trim()).filter(Boolean));
      }
      if (
        !refs.length ||
        refs.length > (demo ? 8 : 32) ||
        refs.some((ref) => !customerRef.test(ref))
      )
        return { error: `Enter 1 to ${demo ? 8 : 32} valid customer references.` };
      const persist = !demo && canWrite && form.get("persist") === "on";
      const output = await api.predictBatch(
        { customer_refs: [...new Set(refs)], explain, persist },
        persist ? randomUUID() : undefined,
      );
      return "items" in output ? { batch: output } : { job: output };
    }
    if (operation === "simulate") {
      const changes: Schema["Features"] = {};
      const contract = text(form, "next_contract");
      const charge = text(form, "next_charge");
      const support = text(form, "next_support");
      if (contract) changes.contract = contract;
      if (charge) changes.monthly_charges = Number(charge);
      if (support) changes.tech_support = support;
      if (!Object.keys(changes).length)
        return { error: "Provide at least one hypothetical change." };
      const ref = text(form, "customer");
      return {
        simulation: await api.simulate({
          ...(ref ? { customer_ref: identifier(form) } : { features: features(form) }),
          changes,
          explain,
        }),
      };
    }
    if (operation === "optimize") {
      const number = (key: string) => Number(text(form, key));
      const effectiveness = number("effect") / 100;
      const options: Partial<Schema["Budget"]> = {
        budget: number("budget"),
        capacity: number("capacity"),
        cost: number("cost"),
        effectiveness,
        months: number("months"),
        min_propensity: number("min_risk") / 100,
        retained_proxy_only: form.get("retained") === "on",
        filters: {
          limit: 25,
          offset: 0,
          sort: "id",
          desc: false,
          segment_id: text(form, "segment") || undefined,
          contract: text(form, "contract") || undefined,
        },
      };
      const scenario = await api.optimizeRetention(options);
      const sensitivity = [];
      if (form.get("sensitivity") === "on") {
        for (const effect of [
          ...new Set([
            Math.max(0, effectiveness - 0.05),
            effectiveness,
            Math.min(1, effectiveness + 0.05),
          ]),
        ]) {
          const alternative =
            effect === effectiveness
              ? scenario
              : await api.optimizeRetention({ ...options, effectiveness: effect });
          sensitivity.push({
            effect,
            selected: alternative.metrics.selected,
            net: alternative.metrics.net_benefit,
          });
        }
      }
      return { scenario, sensitivity };
    }
    if (!canWrite) return { error: "This operation requires a workspace role with write access." };
    switch (operation) {
      case "create": {
        const item = await api.createCustomer!({
          source_key: text(form, "source_key"),
          features: features(form),
        });
        revalidatePath(base + "/customers");
        return { success: `Created customer ${item.customer_ref}.` };
      }
      case "edit": {
        const id = identifier(form);
        await api.editCustomer!(id, features(form));
        revalidatePath(base + "/customers");
        return { success: "Customer updated." };
      }
      case "archive": {
        if (!canArchive || text(form, "confirm") !== "ARCHIVE")
          return { error: "Confirm the archive with an authorized role." };
        await api.archiveCustomer!(identifier(form));
        revalidatePath(base + "/customers");
        return { success: "Customer archived. Return to Customers to update your view." };
      }
      case "score": {
        const result = await api.scoreCustomer!(identifier(form), explain, randomUUID());
        revalidatePath(base + "/customers");
        return { prediction: result };
      }
      case "validate":
      case "import": {
        const file = form.get("csv");
        if (!(file instanceof File) || !file.size || file.size > 1_900_000)
          return { error: "Choose a CSV file up to 1.9 MB." };
        const csv = await file.text();
        if (operation === "validate") return { quality: await api.validateDataset!(csv) };
        if (form.get("confirmed") !== "on")
          return { error: "Confirm the import to queue the job." };
        return { job: await api.importDataset!(csv, randomUUID()) };
      }
      case "report": {
        const kind = text(form, "kind");
        const format = text(form, "format");
        if (
          (kind !== "customers" &&
            kind !== "predictions" &&
            kind !== "analytics" &&
            kind !== "churn" &&
            kind !== "segments" &&
            kind !== "exposure" &&
            kind !== "retention" &&
            kind !== "model") ||
          (format !== "csv" && format !== "json" && format !== "pdf")
        )
          return { error: "Choose an available report type and format." };
        const id = text(form, "customer_filter");
        return {
          job: await api.generateReport!(
            {
              kind,
              format,
              ...(id && customerRef.test(id)
                ? { filters: { search: id, limit: 25, offset: 0, sort: "id", desc: false } }
                : {}),
            },
            randomUUID(),
          ),
        };
      }
      default:
        return { error: "This workspace operation is unavailable." };
    }
  } catch (error) {
    return {
      error:
        error instanceof PlatformApiError
          ? error.message
          : error instanceof Error && error.message === "Enter a valid customer reference."
            ? error.message
            : "The operation could not be completed. Try again.",
    };
  }
}
