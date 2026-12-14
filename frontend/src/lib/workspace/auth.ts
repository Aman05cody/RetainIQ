"use server";

import { cookies } from "next/headers";
import { redirect } from "next/navigation";
import { revalidatePath } from "next/cache";
import { platformClient } from "@/lib/api/platform";
import { orgCookie, tokenCookie, uuid } from "./scope";

const login = "/workspace-login";
const recovery = "retainiq_workspace_recovery";
const options = {
  secure: process.env.NODE_ENV === "production",
  httpOnly: true,
  sameSite: "lax" as const,
  path: "/",
};
const value = (form: FormData, input: string) => String(form.get(input) ?? "");

async function auth(path: string, data?: object, token?: string, emailRedirect?: string) {
  const provider = new URL(process.env.SUPABASE_URL ?? "");
  const key = process.env.SUPABASE_PUBLISHABLE_KEY;
  if (
    !key ||
    provider.protocol !== "https:" ||
    provider.username ||
    provider.password ||
    provider.pathname !== "/" ||
    provider.search ||
    provider.hash
  )
    throw new Error("Provider configuration");
  const url = new URL("/auth/v1/" + path, provider);
  if (emailRedirect) url.searchParams.set("redirect_to", emailRedirect);
  const result = await fetch(url, {
    method: path === "user" ? "PUT" : "POST",
    headers: {
      apikey: key,
      "Content-Type": "application/json",
      ...(token ? { Authorization: "Bearer " + token } : {}),
    },
    body: JSON.stringify(data ?? {}),
    redirect: "error",
    cache: "no-store",
    signal: AbortSignal.timeout(8000),
  });
  if (!result.ok) throw new Error("Account request failed");
  return result.status === 204 || path === "logout" ? null : result.json();
}

function callback(type: "email" | "recovery") {
  const origin = new URL(process.env.SITE_ORIGIN ?? "");
  const local = ["localhost", "127.0.0.1"].includes(origin.hostname);
  if (
    (!local && origin.protocol !== "https:") ||
    origin.username ||
    origin.password ||
    origin.pathname !== "/" ||
    origin.search ||
    origin.hash
  )
    throw new Error("Invalid site origin");
  return new URL(`${login}?mode=confirm&type=${type}`, origin).toString();
}

async function issueSession(payload: unknown, selected?: string, recoveryOnly = false) {
  const session = payload as { access_token?: unknown; expires_in?: unknown } | null;
  const token = session?.access_token;
  const expires = session?.expires_in;
  if (
    typeof token !== "string" ||
    !token ||
    token.length > 3800 ||
    typeof expires !== "number" ||
    !Number.isInteger(expires) ||
    expires < 1
  )
    throw new Error("Invalid session");
  const jar = await cookies();
  const api = platformClient({ accessToken: token });
  const memberships = await api.memberships!();
  if (recoveryOnly) {
    jar.delete(tokenCookie);
    jar.delete(orgCookie);
    jar.set(recovery, token, { ...options, maxAge: Math.min(expires, 600) });
    return login + "?mode=update-password";
  }
  const choice = selected
    ? memberships.find((item) => item.organization_id === selected)
    : memberships.length === 1
      ? memberships[0]
      : undefined;
  if (selected && !choice) throw new Error("Workspace unavailable");
  const cookie = { ...options, maxAge: Math.min(expires, 3600) };
  jar.delete(recovery);
  jar.set(tokenCookie, token, cookie);
  jar.delete(orgCookie);
  if (choice) jar.set(orgCookie, choice.organization_id, cookie);
  return choice ? "/workspace" : "/workspace-select";
}

export async function signIn(form: FormData) {
  const organization = value(form, "organization").trim();
  const invite = value(form, "invite");
  const email = value(form, "email").trim();
  const password = value(form, "password");
  let target: string;
  try {
    if (
      (organization && !uuid.test(organization)) ||
      !email ||
      email.length > 254 ||
      !password ||
      password.length > 1024
    )
      throw new Error("Invalid account input");
    target = await issueSession(
      await auth("token?grant_type=password", { email, password }),
      organization || undefined,
    );
  } catch {
    redirect(login + "?access=denied");
  }
  redirect(/^[A-Za-z0-9_-]{43}$/.test(invite) ? "/workspace-select?invite=" + invite : target);
}

export async function requestAccountEmail(form: FormData) {
  const action = value(form, "kind") === "register" ? "register" : "recover";
  const email = value(form, "email").trim();
  const password = value(form, "password");
  try {
    if (
      !email ||
      email.length > 254 ||
      (action === "register" && (password.length < 12 || password.length > 1024))
    )
      throw new Error("Invalid account input");
    await auth(
      action === "register" ? "signup" : "recover",
      {
        email,
        ...(action === "register" ? { password } : {}),
      },
      undefined,
      callback(action === "register" ? "email" : "recovery"),
    );
  } catch {
    // Keep registration and recovery responses independent of account existence.
  }
  redirect(`${login}?mode=${action}&sent=1`);
}

export async function verifyAccountEmail(form: FormData) {
  const token_hash = value(form, "token_hash");
  const type = value(form, "type");
  let target: string;
  try {
    if (!/^[\w-]{16,256}$/.test(token_hash) || !["email", "recovery"].includes(type))
      throw new Error("Invalid verification link");
    target = await issueSession(
      await auth("verify", { token_hash, type }),
      undefined,
      type === "recovery",
    );
  } catch {
    redirect(login + "?access=denied");
  }
  redirect(target);
}

export async function updateAccountPassword(form: FormData) {
  const jar = await cookies();
  const token = jar.get(recovery)?.value;
  const password = value(form, "password");
  if (!token) redirect(login + "?mode=recover&access=expired");
  try {
    if (password.length < 12 || password.length > 1024) throw new Error("Invalid password length");
    await auth("user", { password }, token);
  } catch {
    redirect(login + "?mode=update-password&access=denied");
  }
  await auth("logout", undefined, token).catch(() => undefined);
  jar.delete(recovery);
  redirect(login + "?updated=1");
}

export async function switchWorkspace(form: FormData) {
  const org = value(form, "organization").trim();
  const jar = await cookies();
  const token = jar.get(tokenCookie)?.value;
  if (!token) redirect(login);
  try {
    if (!uuid.test(org)) throw new Error("Invalid organization");
    await platformClient({ accessToken: token, organizationId: org }).membership!();
  } catch {
    redirect("/workspace-select?access=denied");
  }
  jar.set(orgCookie, org, { ...options, maxAge: 3600 });
  redirect("/workspace");
}

export async function createWorkspace(form: FormData) {
  const jar = await cookies();
  const token = jar.get(tokenCookie)?.value;
  if (!token) redirect(login);
  const name = value(form, "name").trim();
  let id: string;
  try {
    const result = await platformClient({ accessToken: token }).createWorkspace!(name);
    if (!uuid.test(result.organization_id)) throw new Error("Invalid organization");
    id = result.organization_id;
  } catch {
    redirect("/workspace-select?access=denied");
  }
  jar.set(orgCookie, id, { ...options, maxAge: 3600 });
  redirect("/workspace/datasets");
}

export async function updateWorkspaceSettings(form: FormData) {
  const jar = await cookies();
  const token = jar.get(tokenCookie)?.value;
  const org = jar.get(orgCookie)?.value;
  if (!token || !org || !uuid.test(org)) redirect(login);
  const api = platformClient({ accessToken: token, organizationId: org });
  try {
    const name = value(form, "name").trim();
    const type = value(form, "operation");
    if (type === "profile") await api.updateProfile!(name);
    else if (type === "privacy") await api.updatePrivacy!(value(form, "history") === "on");
    else if (type === "rename") await api.renameWorkspace!(org, name);
    else if (type === "dataset") {
      const chosen = value(form, "import");
      if (chosen && !uuid.test(chosen)) throw new Error("Invalid dataset");
      await api.saveDatasetPreference!(org, chosen || null);
    } else if (type === "retention") {
      const read = (key: string) => {
        const input = value(form, key).trim();
        if (!input || !Number.isFinite(Number(input))) throw new Error("Invalid retention setting");
        return Number(input);
      };
      await api.saveRetentionDefaults!(org, {
        budget: read("budget"),
        capacity: read("capacity"),
        cost: read("cost"),
        effect: read("effect"),
        months: read("months"),
        min_risk: read("min_risk"),
      });
    } else if (type === "member") {
      const user = value(form, "user");
      const role = value(form, "role");
      const state = value(form, "active");
      if (
        !uuid.test(user) ||
        !["admin", "analyst", "viewer"].includes(role) ||
        !["yes", "no"].includes(state) ||
        (state === "no" && value(form, "confirmed") !== "on")
      )
        throw new Error("Invalid member update");
      await api.updateMember!(org, user, role, state === "yes");
    } else throw new Error("Unsupported setting");
  } catch {
    redirect("/workspace/settings?access=denied");
  }
  revalidatePath("/workspace/settings");
  redirect("/workspace/settings?access=saved");
}

export async function signOut() {
  const jar = await cookies();
  const token = jar.get(tokenCookie)?.value;
  jar.delete(tokenCookie);
  jar.delete(orgCookie);
  jar.delete(recovery);
  if (token) await auth("logout", undefined, token).catch(() => undefined);
  redirect(login);
}

export async function inviteWorkspaceMember(
  _previous: { path?: string; expires?: string; error?: string },
  form: FormData,
): Promise<{ path?: string; expires?: string; error?: string }> {
  const jar = await cookies();
  const token = jar.get(tokenCookie)?.value;
  const org = jar.get(orgCookie)?.value;
  if (!token || !org || !uuid.test(org)) return { error: "Sign in to the workspace again." };
  const email = value(form, "email").trim();
  const role = value(form, "role");
  try {
    const invite = await platformClient({ accessToken: token }).inviteMember!(org, email, role);
    return {
      path: "/workspace-select?invite=" + encodeURIComponent(invite.token),
      expires: invite.expires_at,
    };
  } catch {
    return { error: "The invitation could not be created for this role." };
  }
}

export async function acceptWorkspaceInvitation(form: FormData) {
  const jar = await cookies();
  const token = jar.get(tokenCookie)?.value;
  const invite = value(form, "invite");
  if (!token || !/^[A-Za-z0-9_-]{43}$/.test(invite)) redirect("/workspace-select?access=denied");
  let org: string;
  try {
    const answer = await platformClient({ accessToken: token }).acceptInvitation!(invite);
    org = answer.organization_id;
    if (!uuid.test(org)) throw new Error("Invalid workspace");
  } catch {
    redirect("/workspace-select?access=denied");
  }
  jar.set(orgCookie, org, { ...options, maxAge: 3600 });
  redirect("/workspace");
}

export async function openTestBilling(form: FormData) {
  const jar = await cookies();
  const token = jar.get(tokenCookie)?.value;
  const org = jar.get(orgCookie)?.value;
  if (!token || !org || !uuid.test(org)) redirect(login);
  let destination: URL;
  try {
    const page = value(form, "page");
    if (page !== "checkout" && page !== "portal") throw new Error("Invalid billing action");
    const result = await platformClient({ accessToken: token, organizationId: org })
      .openTestBilling!(page);
    destination = new URL(result.url);
    if (
      destination.protocol !== "https:" ||
      destination.host !== (page === "checkout" ? "checkout.stripe.com" : "billing.stripe.com")
    )
      throw new Error("Invalid test billing destination");
  } catch {
    redirect("/workspace/settings?access=billing");
  }
  redirect(destination.toString());
}
