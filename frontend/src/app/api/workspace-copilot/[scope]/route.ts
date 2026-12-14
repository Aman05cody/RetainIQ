import { NextRequest } from "next/server";
import { PlatformApiError } from "@/lib/api/platform";
import { intentFor } from "@/lib/workspace/copilot-contract";
import { readEvidence } from "@/lib/workspace/copilot-evidence";
import {
  allowCopilotRequest,
  prioritizeEvidence,
  ProviderError,
} from "@/lib/workspace/copilot-provider";
import { workspace } from "@/lib/workspace/scope";

function failure(message: string, status: number) {
  return Response.json(
    { error: message },
    {
      status,
      headers: { "Cache-Control": "no-store", ...(status === 429 && { "Retry-After": "60" }) },
    },
  );
}

async function boundedJson(request: NextRequest): Promise<unknown> {
  if (!request.body) return;
  const reader = request.body.getReader();
  const decoder = new TextDecoder("utf-8", { fatal: true });
  let input = "";
  let size = 0;
  try {
    while (true) {
      const next = await reader.read();
      if (next.done) break;
      size += next.value.byteLength;
      if (size > 4096) return;
      input += decoder.decode(next.value, { stream: true });
    }
    return JSON.parse(input + decoder.decode());
  } catch {
    return;
  } finally {
    await reader.cancel().catch(() => undefined);
  }
}

export async function POST(
  request: NextRequest,
  { params }: { params: Promise<{ scope: string }> },
) {
  const { scope } = await params;
  if (scope !== "dashboard" && scope !== "workspace") return failure("Workspace unavailable.", 404);
  const origin = request.headers.get("origin");
  const site = request.headers.get("sec-fetch-site");
  const host = request.headers.get("host");
  const permittedOrigins = [
    request.nextUrl.origin,
    ...(host ? [`https://${host}`, `http://${host}`] : []),
    process.env.SITE_ORIGIN?.replace(/\/$/, ""),
  ];
  if (!origin || !permittedOrigins.includes(origin) || (site && site !== "same-origin")) {
    return failure("Submit questions from the RetainIQ workspace.", 403);
  }
  if (request.headers.get("content-type")?.split(";")[0] !== "application/json") {
    return failure("Send a JSON question.", 415);
  }
  const body = await boundedJson(request);
  if (
    !body ||
    typeof body !== "object" ||
    Object.keys(body).some((key) => !["question", "customer", "segment"].includes(key)) ||
    !("question" in body) ||
    typeof body.question !== "string" ||
    !body.question.trim() ||
    body.question.length > 600 ||
    ("customer" in body && (typeof body.customer !== "string" || body.customer.length > 36)) ||
    ("segment" in body && (typeof body.segment !== "string" || !/^S\d{2}$/i.test(body.segment)))
  ) {
    return failure("Enter a question of 1 to 600 characters.", 400);
  }
  // This resolves current membership before considering a question or making a provider call.
  const context = await workspace(scope);
  const intent = intentFor(body.question, context.demo, {
    customer: "customer" in body ? (body.customer as string) : undefined,
    segment: "segment" in body ? (body.segment as string) : undefined,
  });
  if (!intent) {
    return failure(
      "This question cannot be determined with the available analytics tools. Try a suggested question or include a valid customer reference or scenario inputs.",
      422,
    );
  }
  const key = process.env.GROQ_API_KEY?.trim();
  if (!key)
    return failure("Live Copilot is unavailable because the server has no Groq credentials.", 503);
  if (!allowCopilotRequest(context.actor))
    return failure("Copilot rate limit reached. Try again in a minute.", 429);
  try {
    const answer = await readEvidence(context, intent);
    return Response.json(
      await prioritizeEvidence(
        answer,
        {
          key,
          model: process.env.GROQ_MODEL?.trim() || "llama-3.3-70b-versatile",
        },
        request.signal,
      ),
      { headers: { "Cache-Control": "no-store" } },
    );
  } catch (error) {
    if (error instanceof PlatformApiError && error.status === 404) {
      return failure("Evidence is unavailable in this workspace for the requested record.", 404);
    }
    if (error instanceof ProviderError) {
      return failure(
        error.reason === "invalid"
          ? "The provider returned an invalid evidence selection. Please retry."
          : "The analytics provider could not complete this request. Please retry.",
        502,
      );
    }
    return failure("The authorized analytics source is temporarily unavailable.", 503);
  }
}
