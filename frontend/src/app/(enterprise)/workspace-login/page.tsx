import Link from "next/link";
import {
  requestAccountEmail,
  signIn,
  updateAccountPassword,
  verifyAccountEmail,
} from "@/lib/workspace/auth";
import "@/components/workspace/workspace.css";

export const metadata = {
  title: "Workspace sign in",
  robots: { index: false },
  referrer: "no-referrer" as const,
};

export default async function WorkspaceLogin({
  searchParams,
}: {
  searchParams: Promise<{
    access?: string;
    mode?: string;
    sent?: string;
    updated?: string;
    token_hash?: string;
    invite?: string;
    type?: string;
  }>;
}) {
  const { access, mode, sent, updated, token_hash, type, invite } = await searchParams;
  const configured = Boolean(process.env.SUPABASE_URL && process.env.SUPABASE_PUBLISHABLE_KEY);
  const requestEmail = mode === "register" || mode === "recover";
  const confirmation = mode === "confirm";
  const reset = mode === "update-password";
  const title =
    mode === "register"
      ? "Create your account"
      : mode === "recover"
        ? "Reset your password"
        : confirmation
          ? "Verify your email link"
          : reset
            ? "Choose your new password"
            : "Workspace sign in";
  return (
    <main className="enterprise login">
      <section className="work-panel">
        <Link href="/">RetainIQ</Link>
        <h1>{title}</h1>
        {access && (
          <p role="alert">
            The account request could not be verified. Try again or request a new link.
          </p>
        )}
        {sent && <p role="status">If the account is eligible, a link will arrive by email.</p>}
        {updated && <p role="status">Your password was updated. Sign in to continue.</p>}
        {!configured ? (
          <p>Private accounts require a configured Supabase project.</p>
        ) : requestEmail ? (
          process.env.SITE_ORIGIN ? (
            <form action={requestAccountEmail} className="work-form">
              <input type="hidden" name="kind" value={mode} />
              <label>
                Email
                <input type="email" name="email" autoComplete="email" maxLength={254} required />
              </label>
              {mode === "register" && (
                <label>
                  Password
                  <input
                    type="password"
                    name="password"
                    autoComplete="new-password"
                    minLength={12}
                    maxLength={1024}
                    required
                  />
                </label>
              )}
              <button className="work-button primary" type="submit">
                {mode === "register" ? "Send verification email" : "Send reset link"}
              </button>
            </form>
          ) : (
            <p>Email flows require the server’s site origin to be configured.</p>
          )
        ) : confirmation ? (
          token_hash &&
          /^[\w-]{16,256}$/.test(token_hash) &&
          (type === "email" || type === "recovery") ? (
            <form action={verifyAccountEmail} className="work-form">
              <input type="hidden" name="token_hash" value={token_hash} />
              <input type="hidden" name="type" value={type} />
              <button type="submit" className="work-button primary">
                Continue
              </button>
            </form>
          ) : (
            <p role="alert">Open the complete link from your email.</p>
          )
        ) : reset ? (
          <form className="work-form" action={updateAccountPassword}>
            <label>
              New password
              <input
                type="password"
                name="password"
                autoComplete="new-password"
                minLength={12}
                maxLength={1024}
                required
              />
            </label>
            <button className="work-button primary">Update password</button>
          </form>
        ) : (
          <form action={signIn} className="work-form">
            {invite && /^[A-Za-z0-9_-]{43}$/.test(invite) && (
              <input type="hidden" name="invite" value={invite} />
            )}
            <label>
              Email
              <input type="email" name="email" autoComplete="email" maxLength={254} required />
            </label>
            <label>
              Password
              <input type="password" name="password" autoComplete="current-password" required />
            </label>
            <button className="work-button primary w-full justify-center" type="submit">
              Sign in
            </button>
          </form>
        )}
        {(mode || configured) && (
          <nav
            aria-label="Account options"
            className="flex flex-wrap items-center justify-center gap-x-5 gap-y-1 text-sm"
          >
            {mode ? (
              <Link
                className="py-2 text-[var(--work-accent)] hover:underline"
                href="/workspace-login"
              >
                Back to sign in
              </Link>
            ) : (
              <>
                <Link
                  className="py-2 text-[var(--work-accent)] hover:underline"
                  href="/workspace-login?mode=register"
                >
                  Create account
                </Link>
                <Link
                  className="py-2 text-[var(--work-muted)] hover:underline"
                  href="/workspace-login?mode=recover"
                >
                  Forgot password?
                </Link>
              </>
            )}
          </nav>
        )}
        <nav
          aria-label="Public pages"
          className="flex flex-wrap items-center justify-between gap-x-4 gap-y-1 border-t border-[var(--work-border)] pt-2 text-sm"
        >
          <Link className="py-2 text-[var(--work-accent)] hover:underline" href="/dashboard">
            Explore benchmark dashboard
          </Link>
          <Link className="py-2 text-[var(--work-muted)] hover:underline" href="/">
            Back to homepage
          </Link>
        </nav>
      </section>
    </main>
  );
}
