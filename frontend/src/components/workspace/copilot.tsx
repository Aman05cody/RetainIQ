"use client";

import {
  ArrowDownUp,
  ArrowUpRight,
  Check,
  Copy,
  MessageSquare,
  Plus,
  Send,
  Square,
  Trash2,
} from "lucide-react";
import Link from "next/link";
import { useEffect, useRef, useState, type FormEvent } from "react";
import { prompts, type CopilotAnswer, type EvidenceRow } from "@/lib/workspace/copilot-contract";
import { Heading } from "./primitives";

type Turn = { id: string; question: string; answer?: CopilotAnswer; error?: string };
type Thread = { id: string; title: string; turns: Turn[] };
type PrivateHistory = { name: string; key: string };

const newThread = (id: string): Thread => ({ id, title: "New conversation", turns: [] });
const browserKey = "retainiq-copilot-demo-v1";
const limit = 10;
const historyLabels: Partial<Record<CopilotAnswer["tool"], string>> = {
  overview: "Business snapshot",
  segments: "Segment comparison",
  contracts: "Contract comparison",
  exposure: "Financial exposure",
  risk: "Risk distribution",
  model: "Model reliability",
  features: "Model features",
  scenario: "Retention scenario",
  limitations: "Dataset coverage",
};

function storageHistory(threads: Thread[], demo: boolean): Thread[] {
  return threads.slice(0, 5).flatMap((thread) => {
    const turns = thread.turns.slice(-4).flatMap((turn) => {
      const label =
        turn.answer &&
        (historyLabels[turn.answer.tool] ??
          (demo
            ? turn.answer.tool === "customer"
              ? "Customer profile"
              : "Customer review list"
            : undefined));
      return label ? [{ id: turn.id, question: label, answer: turn.answer }] : [];
    });
    return turns.length ? [{ id: thread.id, title: turns[0].question, turns }] : [];
  });
}

async function encryptionKey(history: PrivateHistory) {
  const bytes = Uint8Array.from(history.key.match(/.{2}/g) ?? [], (hex) =>
    Number.parseInt(hex, 16),
  );
  return crypto.subtle.importKey("raw", bytes, "AES-GCM", false, ["encrypt", "decrypt"]);
}

const encode = (bytes: Uint8Array) =>
  btoa(Array.from(bytes, (byte) => String.fromCharCode(byte)).join(""));
const decode = (base64: string) => Uint8Array.from(atob(base64), (byte) => byte.charCodeAt(0));
const number = new Intl.NumberFormat("en-US", { maximumFractionDigits: 3 });
const percent = new Intl.NumberFormat("en-US", { style: "percent", maximumFractionDigits: 1 });
const measure = (row: EvidenceRow) =>
  row.unit === "share"
    ? percent.format(row.value)
    : number.format(row.value) +
      (["source units", "log-odds"].includes(row.unit) ? ` ${row.unit}` : "");

function withinBase(href: string, base: string) {
  return href === base || (href.startsWith(base + "/") && !href.includes("\\"));
}

function Answer({ answer, base }: { answer: CopilotAnswer; base: string }) {
  const [copied, setCopied] = useState(false);
  async function copy() {
    const sections = answer.evidence.flatMap((item) => [
      item.label,
      ...item.rows.map((row) => `${row.label} — ${measure(row)}`),
    ]);
    try {
      await navigator.clipboard.writeText(
        [
          answer.summary,
          ...sections,
          answer.scope,
          answer.filters,
          `Dataset: ${answer.dataset ?? "Unavailable"}`,
          `Model: ${answer.model ?? "Unavailable"}`,
        ].join("\n"),
      );
      setCopied(true);
    } catch {
      setCopied(false);
    }
  }
  return (
    <div className="copilot-answer">
      <p>{answer.summary}</p>
      {answer.evidence.map((block) => {
        const max = Math.max(0, ...block.rows.map((row) => row.value));
        return (
          <section key={block.label} className="copilot-evidence">
            <h3>{block.label}</h3>
            <p>{block.definition}</p>
            <dl>
              {block.rows.map((row) => (
                <div key={row.label}>
                  <dt>
                    {row.href && withinBase(row.href, base) ? (
                      <Link href={row.href}>{row.label}</Link>
                    ) : (
                      row.label
                    )}
                  </dt>
                  <dd>{measure(row)}</dd>
                  {block.chart && max > 0 && row.value >= 0 && (
                    <dd aria-hidden="true" className="copilot-track">
                      <span
                        className="copilot-bar"
                        style={{ width: `${(row.value / max) * 100}%` }}
                      />
                    </dd>
                  )}
                </div>
              ))}
            </dl>
          </section>
        );
      })}
      <div className="copilot-provenance">
        <p>
          {answer.scope} · {answer.filters}
        </p>
        <p>
          Dataset {answer.dataset ?? "unavailable"} · Model {answer.model ?? "not applicable"}
        </p>
        {withinBase(answer.source, base) && (
          <Link href={answer.source}>
            {answer.sourceLabel} <ArrowUpRight size={13} />
          </Link>
        )}
      </div>
      <button type="button" className="work-button work-button-small" onClick={copy}>
        {copied ? <Check size={14} /> : <Copy size={14} />} {copied ? "Copied" : "Copy response"}
      </button>
    </div>
  );
}

export function Copilot({
  base,
  demo,
  history,
  actor,
  available,
  customer,
  segment,
}: {
  base: string;
  demo: boolean;
  history: PrivateHistory | null;
  actor: string;
  available: boolean;
  customer?: string;
  segment?: string;
}) {
  const [threads, setThreads] = useState<Thread[]>([newThread("new")]);
  const [active, setActive] = useState("new");
  const [question, setQuestion] = useState("");
  const [busy, setBusy] = useState("");
  const [restored, setRestored] = useState(false);
  const controller = useRef<AbortController | null>(null);
  const input = useRef<HTMLInputElement>(null);
  const current = threads.find((thread) => thread.id === active) ?? threads[0];
  const suggestions = [
    ...(customer ? ["Why does this customer have this predicted propensity?"] : []),
    ...(segment ? [`What is the observed churn proportion for segment ${segment}?`] : []),
    ...prompts,
  ];

  const storageName = demo ? browserKey : `retainiq-copilot-private-v1-${actor}`;
  const persistHistory = demo || Boolean(history);

  useEffect(() => {
    let current = true;
    async function restore() {
      try {
        if (!persistHistory) {
          window.sessionStorage.removeItem(storageName);
          return;
        }
        let raw = window.sessionStorage.getItem(storageName);
        if (raw && history) {
          const [iv, ciphertext] = raw.split(".");
          const key = await encryptionKey(history);
          const buffer = await crypto.subtle.decrypt(
            { name: "AES-GCM", iv: decode(iv) },
            key,
            decode(ciphertext),
          );
          raw = new TextDecoder().decode(buffer);
        }
        const saved = JSON.parse(raw ?? "null");
        if (
          current &&
          Array.isArray(saved) &&
          saved.length &&
          saved.length <= limit &&
          saved.every(
            (entry) =>
              typeof entry.id === "string" &&
              typeof entry.title === "string" &&
              Array.isArray(entry.turns),
          )
        ) {
          setThreads(saved);
          setActive(saved[0].id);
        }
      } catch {
        // History can be unavailable independently of the current conversation.
      } finally {
        if (current) setRestored(true);
      }
    }
    void restore();
    return () => {
      current = false;
    };
  }, [history, persistHistory, storageName]);

  useEffect(() => {
    if (!restored || !persistHistory) return;
    let current = true;
    async function persist() {
      try {
        const saved = storageHistory(threads, demo);
        if (!saved.length) {
          window.sessionStorage.removeItem(storageName);
          return;
        }
        let raw = JSON.stringify(saved);
        if (history) {
          const iv = crypto.getRandomValues(new Uint8Array(12));
          const key = await encryptionKey(history);
          const ciphertext = await crypto.subtle.encrypt(
            { name: "AES-GCM", iv },
            key,
            new TextEncoder().encode(raw),
          );
          raw = encode(iv) + "." + encode(new Uint8Array(ciphertext));
        }
        if (current) window.sessionStorage.setItem(storageName, raw);
      } catch {
        // The conversation still works with storage disabled.
      }
    }
    void persist();
    return () => {
      current = false;
    };
  }, [demo, history, persistHistory, restored, storageName, threads]);

  useEffect(() => () => controller.current?.abort(), []);

  function addThread() {
    const entry = newThread(crypto.randomUUID());
    setThreads((all) => [entry, ...all].slice(0, limit));
    setActive(entry.id);
    setQuestion("");
    input.current?.focus();
  }

  function dropThread() {
    const remaining = threads.filter((thread) => thread.id !== current.id);
    if (!remaining.length) remaining.push(newThread("new"));
    setThreads(remaining);
    setActive(remaining[0].id);
    setQuestion("");
  }

  async function ask(text: string, replacement?: string) {
    const value = text.trim();
    if (!value || value.length > 600 || busy || !available) return;
    const id = replacement ?? crypto.randomUUID();
    const thread = current.id;
    const abort = new AbortController();
    controller.current = abort;
    setBusy(id);
    setQuestion("");
    function update(turn: Turn, replace = true) {
      setThreads((all) =>
        all.map((entry) =>
          entry.id === thread
            ? {
                ...entry,
                title: entry.turns.length ? entry.title : value.slice(0, 72),
                turns: (replace
                  ? entry.turns.map((existing) => (existing.id === id ? turn : existing))
                  : [...entry.turns, turn]
                ).slice(-8),
              }
            : entry,
        ),
      );
    }
    update({ id, question: value }, Boolean(replacement));
    try {
      const response = await fetch("/api/workspace-copilot" + base, {
        method: "POST",
        signal: abort.signal,
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ question: value, customer, segment }),
      });
      if (response.redirected) {
        update({ id, question: value, error: "Sign in again to use Copilot in this workspace." });
        return;
      }
      const content = await response.json();
      if (!response.ok) {
        update({
          id,
          question: value,
          error: content.error ?? "Copilot could not complete this request.",
        });
        return;
      }
      update({ id, question: value, answer: content });
    } catch {
      update({
        id,
        question: value,
        error: abort.signal.aborted ? "Stopped." : "Connection interrupted. Try again.",
      });
    } finally {
      if (controller.current === abort) controller.current = null;
      setBusy("");
    }
  }

  function submit(event: FormEvent) {
    event.preventDefault();
    void ask(question);
  }

  return (
    <>
      <Heading
        label="AI Analytics Copilot"
        description="Ask a question and trace the answer back to your workspace data."
      />
      <div className="copilot-layout">
        <aside className="copilot-sidebar" aria-label="Copilot navigation">
          <div className="copilot-history">
            <button
              type="button"
              className="work-button copilot-new"
              onClick={addThread}
              disabled={!!busy}
            >
              <Plus size={16} /> New conversation
            </button>
            <h2>Recent conversations</h2>
            {threads.map((thread) => (
              <button
                type="button"
                key={thread.id}
                onClick={() => {
                  setActive(thread.id);
                  setQuestion("");
                }}
                aria-current={thread.id === current.id ? "true" : undefined}
                disabled={!!busy}
              >
                <MessageSquare size={14} /> <span>{thread.title}</span>
              </button>
            ))}
            <button
              type="button"
              className="copilot-delete"
              onClick={dropThread}
              disabled={!!busy || !current.turns.length}
            >
              <Trash2 size={14} /> Delete conversation
            </button>
          </div>
          <div className="copilot-suggestions">
            <h2>Suggested questions</h2>
            <div>
              {suggestions.map((text) => (
                <button
                  key={text}
                  type="button"
                  disabled={!!busy}
                  onClick={() => {
                    if (available) void ask(text);
                    else {
                      setQuestion(text);
                      input.current?.focus();
                    }
                  }}
                >
                  {text}
                  <ArrowUpRight size={15} />
                </button>
              ))}
            </div>
          </div>
        </aside>
        <section className="copilot-main" aria-label="Analytics conversation">
          <div className="copilot-top">
            <div>
              <h2>{current.title}</h2>
              <p>
                {demo ? "IBM Telco benchmark" : "Current organization"} · evidence linked to
                RetainIQ
              </p>
            </div>
            <span className="copilot-mark" aria-hidden="true">
              <ArrowDownUp size={20} />
            </span>
          </div>
          {!available && (
            <p className="copilot-notice" role="status">
              Live Copilot is unavailable until Groq credentials are configured on the server.
            </p>
          )}
          {!!current.turns.length && (
            <ol className="copilot-turns" aria-label="Conversation messages">
              {current.turns.map((turn) => (
                <li key={turn.id}>
                  <p className="copilot-question">{turn.question}</p>
                  {turn.answer && <Answer answer={turn.answer} base={base} />}
                  {turn.error && (
                    <div className="copilot-failure">
                      <p role="status">{turn.error}</p>
                      <button
                        type="button"
                        className="work-button"
                        onClick={() => void ask(turn.question, turn.id)}
                        disabled={!!busy || !available}
                      >
                        Retry
                      </button>
                    </div>
                  )}
                  {busy === turn.id && <p role="status">Retrieving authorized evidence…</p>}
                </li>
              ))}
            </ol>
          )}
          <form className="copilot-input" onSubmit={submit}>
            <label htmlFor="copilot-question">Ask an analytics question</label>
            <div>
              <input
                id="copilot-question"
                ref={input}
                value={question}
                onChange={(e) => setQuestion(e.target.value)}
                placeholder="Ask about customers, churn, or retention…"
                maxLength={600}
                disabled={!!busy}
              />
              {busy ? (
                <button
                  type="button"
                  className="work-button"
                  onClick={() => controller.current?.abort()}
                >
                  <Square size={15} /> Stop
                </button>
              ) : (
                <button
                  type="submit"
                  className="work-button primary"
                  disabled={!available || !question.trim()}
                >
                  <Send size={15} /> Ask
                </button>
              )}
            </div>
          </form>
        </section>
      </div>
    </>
  );
}
