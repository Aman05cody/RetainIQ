import type { ReactNode } from "react";
import { workspace } from "@/lib/workspace/scope";
import { Shell } from "@/components/workspace/shell";
import "@/components/workspace/workspace.css";

export const metadata = {
  title: { default: "Workspace · RetainIQ", template: "%s · RetainIQ" },
  robots: { index: false, follow: false },
};

export default async function WorkspaceLayout({
  children,
  params,
}: {
  children: ReactNode;
  params: Promise<{ scope: string }>;
}) {
  const { scope } = await params;
  const current = await workspace(scope);
  return (
    <Shell
      base={current.base}
      role={current.role}
      name={current.name}
      demo={current.demo}
      person={current.person}
    >
      {children}
    </Shell>
  );
}
