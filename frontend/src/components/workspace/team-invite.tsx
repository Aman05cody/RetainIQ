"use client";

import { useActionState, useState } from "react";
import { inviteWorkspaceMember } from "@/lib/workspace/auth";

export function TeamInvite({ isOwner }: { isOwner: boolean }) {
  const [result, submit, pending] = useActionState(inviteWorkspaceMember, {});
  const [copied, setCopied] = useState("");
  return (
    <form action={submit} className="work-form">
      <label>
        Invite email
        <input name="email" type="email" required maxLength={254} />
      </label>
      <label>
        Invite role
        <select name="role" defaultValue="viewer">
          <option value="viewer">Viewer</option>
          <option value="analyst">Analyst</option>
          {isOwner && <option value="admin">Administrator</option>}
        </select>
      </label>
      <button className="work-button" disabled={pending}>
        Create invitation
      </button>
      {result.error && <p role="alert">{result.error}</p>}
      {result.path && (
        <>
          <p>Share this single-use link with the specified recipient. It expires in 48 hours.</p>
          <button
            className="work-button"
            type="button"
            onClick={async () => {
              try {
                await navigator.clipboard.writeText(
                  new URL(result.path!, window.location.origin).href,
                );
                setCopied(result.path!);
              } catch {
                setCopied("");
              }
            }}
          >
            {copied === result.path ? "Copied" : "Copy invitation link"}
          </button>
          <input aria-label="Invitation path" value={result.path} readOnly />
        </>
      )}
    </form>
  );
}
