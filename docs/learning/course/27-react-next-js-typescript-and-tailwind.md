# Lecture 27 · React Next.js TypeScript and Tailwind

## Prerequisites

Know HTML elements, JavaScript functions, arrays, and promises. Review the authenticated API journey in Lecture 26.

## Learning objectives

- Explain the server/client component boundary and the App Router.
- Read a typed route dispatcher and design a consistent Tailwind-based UI.

## Concepts and terminology

React renders interfaces from components. A prop is an input the parent supplies. State changes over time, such as the active tab. Next App Router maps folders and files to route segments. This catch-all takes scope plus zero or more parts, so the same workspace shell can serve the overview and customer detail.

TypeScript makes invalid shapes visible to the compiler, but network and URL values require runtime checks. Server Components may await data without sending privileged credentials to browser JavaScript. Client components add events, state and canvas. Passing a narrowly typed, serializable result limits the client interface.

Tailwind composes design tokens and utility classes. RetainIQ also uses authored marketing and workspace CSS for the identity and responsive layouts. The reusable button is a shadcn-style primitive; use the same focus, spacing and contrast behavior throughout.

## Formula or engineering rule

Runtime path: parse URL → authenticate and select scope → fetch authorized data → serialize presentation props → render. A promise carrying typed parameters still represents an untrusted request.

## Worked example

For a private customer URL with two path parts, the dispatcher takes customers as the page and the second part as the candidate UUID. Adding a third part triggers the path guard. A bare workspace URL has zero parts and selects Overview.

## Read the RetainIQ implementation

Open [frontend/src/app/(enterprise)/[scope]/[[...parts]]/page.tsx](../../../frontend/src/app/%28enterprise%29/%5Bscope%5D/%5B%5B...parts%5D%5D/page.tsx#L20), lines 20–37. This excerpt is from the repository and may rely on surrounding definitions. Read the linked implementation before copying it.

```tsx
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
```

1. The first seven lines document which parameters the server waits for.
2. Promise.all resolves URL values concurrently; destructuring defaults the optional path to an empty array.
3. The guard rejects unsupported nested paths before loading context.
4. workspace resolves the permission scope and readFilters converts search parameters to a bounded API request.
5. The switch chooses page/server components; interactive descendants supply client behavior where necessary.

The companion guide explains the adjacent workflow and its assumptions. [docs/learning/PHASE_08_ENTERPRISE_APPLICATION.md](../../../docs/learning/PHASE_08_ENTERPRISE_APPLICATION.md)

## Workflow

```mermaid
flowchart LR
    N0["URL segments"] --> N1
    N1["Server dispatcher"] --> N2
    N2["Workspace scope"] --> N3
    N3["Page props"] --> N4
    N4["Browser interactions"]
```

## Common mistakes

- Marking a whole page as client merely to implement a menu.
- Assuming a type annotation sanitizes an external string.

## Debugging

Compare the browser URL to typed params and query. Verify whether a failed request was the workspace resolution or a page-level fetch using the API request ID. Inspect server and browser logs separately.

## Practice

Sketch the types, validation and rendering branch for a customer link. Predict the behavior of /demo/customers/short and /demo/customers/id/extra.

### Solution and how to verify it

The first fails the demo reference format; the second fails the catch-all length guard. Both return the route's not-found response. Use actual references displayed in the public directory when navigating.

## Interview questions

**Why use a server component for initial workspace selection?**

It can resolve authorization and fetch scoped data before the response reaches the browser.

**What does TypeScript fail to guarantee for JSON?**

Runtime data can violate the type unless parsed and validated at the trust boundary.

## Quick revision

Use file routing for URLs, runtime checks for input, components for presentation, and client modules for browser-only interactions.
