import "server-only";

import { providerSelection, type CopilotAnswer } from "./copilot-contract";

const interval = 60_000;
const requests = new Map<string, { count: number; resets: number }>();

export function allowCopilotRequest(actor: string, now = Date.now()): boolean {
  const local = requests.get(actor);
  if (local && local.resets > now) {
    if (local.count >= (actor === "demo" ? 24 : 8)) return false;
    local.count += 1;
    return true;
  }
  for (const [key, limit] of requests) {
    if (limit.resets <= now) requests.delete(key);
  }
  if (requests.size >= 1024) return false;
  requests.set(actor, { count: 1, resets: now + interval });
  return true;
}

export class ProviderError extends Error {
  readonly reason: "temporary" | "invalid" | "rejected";

  constructor(reason: ProviderError["reason"]) {
    super(reason);
    this.reason = reason;
  }
}

export async function prioritizeEvidence(
  answer: CopilotAnswer,
  configuration: { key: string; model: string },
  signal: AbortSignal,
  transport: typeof fetch = fetch,
): Promise<CopilotAnswer> {
  if (!answer.evidence.length) return answer;
  // Only product-defined section labels leave RetainIQ. The question, customer,
  // organization, dataset identifiers, and measured values remain in the app.
  const sections = answer.evidence.map((item) => item.label);
  const request: RequestInit = {
    method: "POST",
    cache: "no-store",
    redirect: "error",
    headers: { Authorization: `Bearer ${configuration.key}`, "Content-Type": "application/json" },
    body: JSON.stringify({
      model: configuration.model,
      max_completion_tokens: 160,
      temperature: 0,
      response_format: { type: "json_object" },
      messages: [
        {
          role: "system",
          content:
            'Order the most useful evidence sections for the topic. Return only a JSON object {"indices":[0]} containing distinct zero-based indices. Use at most four indices. Do not write an answer.',
        },
        { role: "user", content: JSON.stringify({ topic: answer.tool, sections }) },
      ],
    }),
  };
  for (let attempt = 0; attempt < 2; attempt++) {
    const deadline = AbortSignal.any([AbortSignal.timeout(6_000), signal]);
    let response: Response;
    try {
      response = await transport("https://api.groq.com/openai/v1/chat/completions", {
        ...request,
        signal: deadline,
      });
    } catch {
      if (signal.aborted || attempt > 0) throw new ProviderError("temporary");
      continue;
    }
    if (response.status === 429 || response.status >= 500) {
      await response.body?.cancel().catch(() => undefined);
      if (attempt === 0 && response.status !== 429) continue;
      throw new ProviderError("temporary");
    }
    if (!response.ok) {
      await response.body?.cancel().catch(() => undefined);
      throw new ProviderError("rejected");
    }
    let indices: number[] | undefined;
    try {
      const payload = await response.json();
      const content = payload?.choices?.[0]?.message?.content;
      if (typeof content === "string" && content.length <= 500) {
        indices = providerSelection(JSON.parse(content), sections.length);
      }
    } catch {
      throw new ProviderError(deadline.aborted ? "temporary" : "invalid");
    }
    if (!indices) throw new ProviderError("invalid");
    const order = [
      ...indices,
      ...sections.flatMap((_, index) => (indices.includes(index) ? [] : [index])),
    ];
    return { ...answer, evidence: order.map((index) => answer.evidence[index]) };
  }
  throw new ProviderError("temporary");
}
