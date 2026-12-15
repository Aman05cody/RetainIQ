"use client";

import {
  Activity,
  ArrowUpRight,
  Bell,
  ChartNoAxesCombined,
  ChevronsUpDown,
  CircleHelp,
  Boxes,
  FlaskConical,
  Target,
  Database,
  FileBarChart,
  Gauge,
  House,
  Layers3,
  LogOut,
  Menu,
  MessageSquare,
  PanelLeftClose,
  Search,
  Settings,
  Users,
  X,
} from "lucide-react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useRef, useState, type ReactNode } from "react";
import { signOut } from "@/lib/workspace/auth";

const groups = [
  [
    "MONITOR",
    [
      ["", "Overview", Gauge],
      ["customers", "Customers", Users],
      ["predictions", "Predictions", Activity],
    ],
  ],
  [
    "ANALYZE",
    [
      ["map", "Intelligence Map", Boxes],
      ["simulator", "What-If Simulator", FlaskConical],
      ["retention", "Retention Studio", Target],
      ["segments", "Customer Segments", Layers3],
      ["revenue", "Revenue Intelligence", ChartNoAxesCombined],
      ["models", "Model Intelligence", CircleHelp],
      ["copilot", "AI Analytics Copilot", MessageSquare],
    ],
  ],
  [
    "MANAGE",
    [
      ["datasets", "Datasets", Database],
      ["reports", "Reports", FileBarChart],
      ["settings", "Settings", Settings],
    ],
  ],
] as const;

export function Shell({
  base,
  name,
  person,
  role,
  demo,
  children,
}: {
  base: string;
  name: string;
  person: string;
  role: string;
  demo: boolean;
  children: ReactNode;
}) {
  const pathname = usePathname();
  const [collapsed, setCollapsed] = useState(false);
  const [mobile, setMobile] = useState<string | null>(null);
  const [light, setLight] = useState(false);
  const dialog = useRef<HTMLDialogElement>(null);
  const current =
    groups
      .flatMap(([, items]) => [...items])
      .find(([href]) => href && pathname.startsWith(`${base}/${href}`))?.[1] ?? "Overview";
  const open = mobile === pathname;
  useEffect(() => {
    const key = (event: KeyboardEvent) => {
      if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === "k") {
        event.preventDefault();
        dialog.current?.showModal();
      }
      if (event.key === "Escape") setMobile(null);
    };
    window.addEventListener("keydown", key);
    return () => window.removeEventListener("keydown", key);
  }, []);
  return (
    <div
      className={`enterprise ${light ? "work-light" : ""} ${collapsed ? "collapsed" : ""} ${open ? "mobile-open" : ""}`}
    >
      <a className="work-skip" href="#workspace-main">
        Skip to content
      </a>
      <aside className="work-sidebar">
        <Link href="/" className="work-brand" aria-label="RetainIQ home" title="RetainIQ home">
          <span>
            <Activity size={21} />
          </span>
          <strong>
            Retain<span>IQ</span>
          </strong>
        </Link>
        <Link href={`${base}/settings`} className="workspace-select">
          <span className="workspace-icon">{name[0]}</span>
          <span>
            <strong>{name}</strong>
            <small>{demo ? "Demo workspace" : "Organization workspace"}</small>
          </span>
          <ChevronsUpDown size={15} />
        </Link>
        <nav aria-label="Workspace sections">
          {groups.map(([section, items]) => (
            <div className="work-nav-group" key={section}>
              <small>{section}</small>
              {items.map(([path, label, Icon]) => {
                const href = path ? `${base}/${path}` : base;
                const active = path
                  ? pathname === href || pathname.startsWith(href + "/")
                  : pathname === base;
                return (
                  <Link
                    key={label}
                    aria-label={label}
                    href={href}
                    aria-current={active ? "page" : undefined}
                    title={label}
                    onClick={() => setMobile(null)}
                  >
                    <Icon size={17} />
                    <span>{label}</span>
                  </Link>
                );
              })}
            </div>
          ))}
        </nav>
        <div className="side-end">
          <Link href="/">
            <ArrowUpRight size={16} /> <span>Public website</span>
          </Link>
          <div className="work-person">
            <span>{person[0]}</span>
            <div>
              <strong>{person}</strong>
              <small>{role}</small>
            </div>
          </div>
        </div>
      </aside>
      {open && (
        <button
          className="work-screen"
          aria-label="Close navigation"
          onClick={() => setMobile(null)}
        />
      )}
      <div className="work-main-area">
        <header className="work-topbar">
          <button
            className="work-icon desktop-toggle"
            aria-label={collapsed ? "Expand sidebar" : "Collapse sidebar"}
            onClick={() => setCollapsed(!collapsed)}
          >
            <PanelLeftClose size={18} />
          </button>
          <button
            className="work-icon mobile-toggle"
            aria-label={open ? "Close navigation" : "Open navigation"}
            aria-expanded={open}
            onClick={() => setMobile(open ? null : pathname)}
          >
            <Menu size={19} />
          </button>
          <div className="work-crumb">
            <Link href={base}>Workspace</Link>
            <span>/</span>
            <strong>{current}</strong>
          </div>
          <Link
            href="/"
            className="work-icon"
            aria-label="Back to homepage"
            title="Back to homepage"
          >
            <House size={17} aria-hidden="true" />
          </Link>
          <button className="work-search" onClick={() => dialog.current?.showModal()}>
            <Search size={16} />
            <span>Search workspace</span>
            <kbd>Ctrl K</kbd>
          </button>
          <Link
            className="work-icon"
            href={`${base}/settings#activity`}
            aria-label="System activity"
          >
            <Bell size={17} />
          </Link>
          {demo && <span className="work-badge">Demo mode</span>}
          <details className="work-profile">
            <summary aria-label="Account menu">{person[0]}</summary>
            <div>
              <strong>{person}</strong>
              <small>{role}</small>
              <button onClick={() => setLight(!light)}>
                {light ? "Use dark theme" : "Use light theme"}
              </button>
              {demo ? (
                <Link href="/workspace-login">Private workspace</Link>
              ) : (
                <form action={signOut}>
                  <button>
                    <LogOut size={14} /> Sign out
                  </button>
                </form>
              )}
            </div>
          </details>
        </header>
        <main id="workspace-main" className="work-content">
          {children}
        </main>
      </div>
      <dialog className="work-dialog" ref={dialog} aria-label="Workspace search">
        <div>
          <h2>Search workspace</h2>
          <button
            className="work-icon"
            aria-label="Close search"
            onClick={() => dialog.current?.close()}
          >
            <X size={18} />
          </button>
        </div>
        <form action={`${base}/customers`} onSubmit={() => dialog.current?.close()}>
          <label>
            Find a customer
            <input name="search" autoFocus maxLength={64} placeholder="Customer reference" />
          </label>
          <button className="work-button primary">Search</button>
        </form>
        <nav aria-label="Quick navigation">
          {groups.flatMap(([, items]) =>
            items.map(([path, label]) => (
              <Link
                key={label}
                href={path ? `${base}/${path}` : base}
                onClick={() => dialog.current?.close()}
              >
                {label}
              </Link>
            )),
          )}
        </nav>
      </dialog>
    </div>
  );
}
