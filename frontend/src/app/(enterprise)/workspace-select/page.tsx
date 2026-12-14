import { cookies } from "next/headers";
import { redirect } from "next/navigation";
import { platformClient, PlatformApiError } from "@/lib/api/platform";
import { tokenCookie } from "@/lib/workspace/scope";
import {
  acceptWorkspaceInvitation,
  createWorkspace,
  signOut,
  switchWorkspace,
} from "@/lib/workspace/auth";
import "@/components/workspace/workspace.css";

export const metadata = { title: "Choose a workspace", robots: { index: false } };

export default async function WorkspaceSelect({
  searchParams,
}: {
  searchParams: Promise<{ access?: string; invite?: string }>;
}) {
  const token = (await cookies()).get(tokenCookie)?.value;
  const { access, invite: supplied } = await searchParams;
  const invite = supplied && /^[A-Za-z0-9_-]{43}$/.test(supplied) ? supplied : undefined;
  if (!token) redirect(invite ? "/workspace-login?invite=" + invite : "/workspace-login");
  let memberships;
  try {
    memberships = await platformClient({ accessToken: token }).memberships!();
  } catch (error) {
    if (error instanceof PlatformApiError && error.status === 401)
      redirect("/workspace-login?access=expired");
    throw error;
  }
  return (
    <main className="enterprise login">
      <section className="work-panel">
        <h1>Choose a workspace</h1>
        {invite && (
          <form className="work-form" action={acceptWorkspaceInvitation}>
            <input type="hidden" name="invite" value={invite} />
            <p>Join using the verified email address that received this invitation.</p>
            <button className="work-button primary">Accept invitation</button>
          </form>
        )}
        {access && <p role="alert">The workspace could not be opened or created.</p>}
        {memberships.length > 0 && (
          <form className="work-form" action={switchWorkspace}>
            <label>
              Organization
              <select name="organization" required>
                {memberships.map(({ organization_id, name, role }) => (
                  <option key={organization_id} value={organization_id}>
                    {name} · {role}
                  </option>
                ))}
              </select>
            </label>
            <button className="work-button primary">Open workspace</button>
          </form>
        )}
        <form className="work-form" action={createWorkspace}>
          <label>
            New workspace name
            <input name="name" minLength={2} maxLength={100} required />
          </label>
          <button className="work-button">Create workspace</button>
        </form>
        <form action={signOut}>
          <button className="work-button">Sign out</button>
        </form>
      </section>
    </main>
  );
}
