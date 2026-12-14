# Lecture 31 · Groq and grounded analytics Copilot

## Prerequisites

Review authorization in Lecture 26 and the dashboard metric layer in Lecture 28.

## Learning objectives

- Trace the bounded evidence contract and distinguish it from open-ended tool calling.
- Explain what the optional LLM receives and how it degrades.

## Concepts and terminology

An LLM predicts tokens. Structured output can be parsed like an API response but is still untrusted. RetainIQ identifies supported topics locally, fetches existing authorized analytics and constructs the answer from measured evidence. The optional Groq call may reorder a small list of known evidence labels. Neither arbitrary SQL nor arbitrary remote tool execution is part of this workflow.

Filtering identity and workspaces happens before the analytics call. The provider receives a topic and section labels, with no question text, tenant/customer references or metric values. The provider output is checked for length, unique bounded integer indices and supported structure. Provider failure leaves local evidence usable.

A general tool-calling agent executes separately authorized methods after receiving tool proposals. The Copilot implements a smaller contract because the analytical actions are known in advance.

## Formula or engineering rule

For N available sections an acceptable selection uses distinct integer indices i with 0 ≤ i < N and at most four selections. Returned labels and values always originate from local evidence.

## Worked example

For three sections, an accepted provider response ordering indices [2,0] yields the order 2,0,1. A response [3] violates the range and the local evidence order is used. In local testing, provider transport was mocked.

## Read the RetainIQ implementation

Open [frontend/src/lib/workspace/copilot-provider.ts](../../../frontend/src/lib/workspace/copilot-provider.ts#L41), lines 41–59. This excerpt is from the repository and may rely on surrounding definitions. Read the linked implementation before copying it.

```typescript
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
```

1. Map to labels before constructing the provider payload.
2. Mark the request no-store and disallow redirects.
3. The API key is inserted by server code in the Authorization header.
4. The completion uses JSON mode and a short token budget.
5. The system prompt asks for indices only, and user-shaped provider input consists of the supported topic and known labels.

The companion guide explains the adjacent workflow and its assumptions. [docs/learning/PHASE_08_ENTERPRISE_APPLICATION.md](../../../docs/learning/PHASE_08_ENTERPRISE_APPLICATION.md)

## Workflow

```mermaid
flowchart LR
    N0["Question"] --> N1
    N1["Supported local topic"] --> N2
    N2["Authorized analytics"] --> N3
    N3["Optional provider ordering"] --> N4
    N4["Validated local evidence"]
```

## Common mistakes

- Calling provider text a verified business result.
- Sending customer records or arbitrary SQL into the model prompt.

## Debugging

Compare the local evidence panel with provider status. Use the mocked contract tests before live checks. A missing server variable or a rejected provider answer must still produce the local response when evidence is available.

## Practice

For five labels, classify [1,1], [1,4] and [2.2]. Explain why a tenant isolation test still belongs in Copilot verification.

### Solution and how to verify it

Only [1,4] meets uniqueness, bounds and integer requirements. The critical risk is that analytics could already be fetched from the wrong tenant before optional ordering.

## Interview questions

**How do you prevent an LLM from writing SQL here?**

Available actions are local and product-defined. The remote output contract includes a list of positions only.

**What does a successful mocked test prove?**

The code handles a simulated provider response. Live credentials, routing and provider behavior require a separate check.

## Quick revision

Local metrics remain the evidence, the provider orders presentation, and the restricted contract is enforced in code.
