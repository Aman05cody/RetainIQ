import "server-only";

import { createHash } from "node:crypto";
import { cookies } from "next/headers";
import { notFound, redirect } from "next/navigation";
import { cache } from "react";

import { platformClient, PlatformApiError } from "@/lib/api/platform";

export const tokenCookie = "retainiq_workspace_token";
export const orgCookie = "retainiq_workspace_org";
export const uuid = /^[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}$/i;

export const workspace = cache(async (scope: string) => {
  if (scope === "dashboard") {
    return {
      api: platformClient({ demo: true }),
      demo: true,
      organizationId: null,
      canWrite: false,
      canArchive: false,
      name: "IBM Telco Benchmark",
      role: "Viewer",
      person: "Demo visitor",
      base: "/dashboard",
      actor: "demo",
      history: null,
      allowHistory: true,
    };
  }
  if (scope !== "workspace") notFound();
  const jar = await cookies();
  const accessToken = jar.get(tokenCookie)?.value;
  const organizationId = jar.get(orgCookie)?.value;
  if (!accessToken) redirect("/workspace-login");
  if (!organizationId || !uuid.test(organizationId)) redirect("/workspace-select");
  const api = platformClient({ accessToken, organizationId });
  let member;
  try {
    member = await api.membership!();
  } catch (error) {
    if (error instanceof PlatformApiError && [400, 401, 403, 404].includes(error.status ?? 0))
      redirect("/workspace-login?access=denied");
    throw error;
  }
  const actor = createHash("sha256").update(organizationId).update(accessToken).digest("hex");
  const historyKey = createHash("sha256")
    .update("retainiq-copilot-tab-history:v1:")
    .update(organizationId)
    .update(accessToken)
    .digest("hex");
  return {
    api,
    organizationId,
    demo: false,
    canWrite: ["owner", "admin", "analyst"].includes(member.role),
    canArchive: ["owner", "admin"].includes(member.role),
    name: member.name,
    role: member.role,
    person: member.display_name ?? "Workspace member",
    base: "/workspace",
    actor,
    history: member.allow_copilot_history ? { name: actor, key: historyKey } : null,
    allowHistory: member.allow_copilot_history,
  };
});

export type Workspace = Awaited<ReturnType<typeof workspace>>;
