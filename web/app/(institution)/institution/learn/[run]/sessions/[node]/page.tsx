"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useCallback, useEffect, useRef, useState } from "react";
import { useTranslation } from "react-i18next";

import {
  type ConversationMessage,
  type ConversationSummary,
  InstitutionApiError,
  type Material,
  type RunNode,
  type SubmissionRow,
  institutionApi,
  tutorTurn,
} from "@/lib/institution-api";
import { cohortContext, forgetContext } from "@/lib/institution-context";
import { Button, Card, Notice } from "../../../../_ui";
import { Transcript, errorText, useInstitution } from "../../../../_shell";

/** Messages for the refusal codes of the cohort tutor (F12). Keys are i18n keys. */
const REFUSALS: Record<string, string> = {
  "institution.turns_disabled": "The tutor is not available yet here.",
  "quota.exceeded": "You've reached the tutor limit for now. Try again later.",
  "quota.unconfigured": "The tutor is not configured yet. Your institution has been told.",
  "llm.route_unapproved": "The tutor is not configured yet. Your institution has been told.",
  "store.unavailable": "AVEN is temporarily unavailable. Try again in a few minutes.",
  "content.unreleased": "This session is not open yet.",
  "submissions.disabled": "Your institution has not enabled submissions.",
};

/**
 * The cohort tutor (F6): the only institutional chat surface. Text only; no
 * attachments, notebooks, pickers or browser-stored drafts. History and turns go
 * to `/api/inst` only, in this cohort's context.
 */
export default function CohortTutorPage() {
  const { t } = useTranslation();
  const { run, node } = useParams<{ run: string; node: string }>();
  const { me, can } = useInstitution();
  const [contextId, setContextId] = useState("");
  const [session, setSession] = useState<RunNode | null>(null);
  const [materials, setMaterials] = useState<Material[]>([]);
  const [history, setHistory] = useState<ConversationSummary[]>([]);
  const [sessionId, setSessionId] = useState<string | undefined>();
  const [messages, setMessages] = useState<ConversationMessage[]>([]);
  const [draft, setDraft] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [submissions, setSubmissions] = useState<SubmissionRow[]>([]);
  const [work, setWork] = useState<Record<string, string>>({});
  const abort = useRef<AbortController | null>(null);

  const entry = me?.contexts.find((c) => c.zone === "institutional" && c.run_key === run);
  const refusal = useCallback((err: unknown) => {
    if (err instanceof InstitutionApiError) {
      if (err.code === "context.invalid" && me) {
        forgetContext(me.person.id, run);
        return t("You no longer have access to this cohort.");
      }
      return REFUSALS[err.code] ? t(REFUSALS[err.code]) : err.message;
    }
    return errorText(t, err);
  }, [me, run, t]);

  useEffect(() => {
    if (!me || !entry || entry.zone !== "institutional") return;
    cohortContext(me.person.id, entry.membership_id, run).then(setContextId, (err) => setError(refusal(err)));
    institutionApi.runNodes(run).then((nodes) => setSession(nodes.find((n) => n.key === node) ?? null), () => undefined);
    institutionApi.materials(run, node).then(setMaterials, (err) => setError(refusal(err)));
    institutionApi.mySubmissions(run).then((rows) => setSubmissions(rows.filter((r) => r.node_key === node)), () => undefined);
  }, [me, entry, run, node, refusal]);

  useEffect(() => {
    if (!contextId) return;
    institutionApi.conversations(contextId).then(setHistory, () => setHistory([]));
  }, [contextId]);

  useEffect(() => () => abort.current?.abort(), []);

  const openConversation = async (id: string) => {
    const found = await institutionApi.conversation(contextId, id);
    setSessionId(id);
    setMessages(found.messages);
  };

  const send = async () => {
    const content = draft.trim();
    if (!content || !contextId || busy) return;
    setBusy(true);
    setError("");
    setDraft("");
    const userMessage: ConversationMessage = { id: -Date.now(), role: "user", content, created_at: Date.now() };
    const reply: ConversationMessage = { id: -Date.now() - 1, role: "assistant", content: "", created_at: Date.now() };
    setMessages((prev) => [...prev, userMessage, reply]);
    abort.current = new AbortController();
    try {
      for await (const item of tutorTurn(contextId, { content, session_id: sessionId, node_key: node }, abort.current.signal)) {
        if (item.event === "session") setSessionId(item.data.session_id);
        if (item.event === "delta") {
          reply.content += item.data.text;
          setMessages((prev) => [...prev.slice(0, -1), { ...reply }]);
        }
        if (item.event === "error") setError(REFUSALS[item.data.code] ? t(REFUSALS[item.data.code]) : item.data.message);
      }
      institutionApi.conversations(contextId).then(setHistory, () => undefined);
    } catch (err) {
      setMessages((prev) => prev.slice(0, -2));
      setDraft(content); // kept in memory only, never in browser storage (F6)
      setError(refusal(err));
    } finally {
      setBusy(false);
    }
  };

  const share = async () => {
    if (!sessionId) return;
    try {
      await institutionApi.share(contextId, sessionId);
      setError("");
      window.alert(t("Your instructors can now see this conversation up to this point."));
    } catch (err) {
      setError(refusal(err));
    }
  };

  const submitWork = async (slotKey: string) => {
    const text = (work[slotKey] ?? "").trim();
    if (!text) return;
    try {
      const body = /^https:\/\/\S+$/.test(text) ? { link: text } : { text };
      await institutionApi.submit(contextId, run, node, slotKey, body);
      setWork((prev) => ({ ...prev, [slotKey]: "" }));
      institutionApi.mySubmissions(run).then((rows) => setSubmissions(rows.filter((r) => r.node_key === node)), () => undefined);
    } catch (err) {
      setError(refusal(err));
    }
  };

  if (!entry) {
    return <Card title={t("Cohort tutor")}><p className="text-sm">{t("This cohort is not available to you.")}</p></Card>;
  }
  const workSlots = (session?.slots ?? []).filter((s) => s.slot_kind === "lab" || s.slot_kind === "case");
  return (
    <div className="grid gap-6 md:grid-cols-[1fr_18rem]">
      <div className="space-y-4">
        <Card title={session?.title ?? t("Cohort tutor")}>
          <p className="mb-3 rounded-md bg-[var(--muted)] px-3 py-2 text-xs">
            {entry.zone === "institutional" ? entry.org_display_name : ""} · {t("Tutor conversations here are private to you unless you share them.")}{" "}
            <Link className="underline" href="/institution/privacy">{t("What your institution can see")}</Link>
          </p>
          <Transcript messages={messages} />
          <Notice kind="error">{error}</Notice>
          <label className="mt-4 block text-sm">
            <span className="sr-only">{t("Message")}</span>
            <textarea
              className="h-24 w-full rounded-md border border-[var(--border)] bg-[var(--background)] p-2"
              value={draft}
              maxLength={8000}
              onChange={(e) => setDraft(e.target.value)}
              placeholder={t("Ask the tutor about this session")}
            />
          </label>
          <div className="mt-2 flex gap-3">
            <Button onClick={send} disabled={busy || !contextId || !draft.trim()}>{busy ? t("Thinking…") : t("Send")}</Button>
            {sessionId && <Button tone="secondary" onClick={share}>{t("Share with my instructors")}</Button>}
          </div>
        </Card>
        {workSlots.length > 0 && can("evidence.submit.self") && (
          <Card title={t("Submit work for feedback")}>
            {workSlots.map((slot) => (
              <div key={slot.key} className="mb-4">
                <p className="mb-1 text-sm font-medium">{t(slot.slot_kind)}</p>
                <textarea
                  aria-label={t("Your work, or an https link to it")}
                  className="h-20 w-full rounded-md border border-[var(--border)] bg-[var(--background)] p-2 text-sm"
                  value={work[slot.key] ?? ""}
                  onChange={(e) => setWork((prev) => ({ ...prev, [slot.key]: e.target.value }))}
                />
                <Button tone="secondary" onClick={() => submitWork(slot.key)}>{t("Submit for feedback")}</Button>
                <ul className="mt-2 space-y-1 text-sm">
                  {submissions.filter((s) => s.slot_key === slot.key).map((s) => (
                    <li key={s.submission_id}>
                      {s.status === "evaluated" ? (
                        <><strong>{t("AI feedback — advisory")}:</strong> <span className="whitespace-pre-wrap">{s.feedback}</span></>
                      ) : t("Feedback pending")}
                    </li>
                  ))}
                </ul>
              </div>
            ))}
          </Card>
        )}
      </div>
      <aside className="space-y-4">
        <Card title={t("Session material")}>
          {materials.length === 0 ? <p className="text-sm">{t("No material is attached to this session.")}</p> : (
            <ul className="space-y-1 text-sm">
              {materials.map((m) => (
                <li key={m.key}>
                  {m.external_link ? <a className="underline" href={m.external_link} rel="noopener noreferrer" target="_blank">{m.title}</a>
                    : m.download ? <a className="underline" href={m.download}>{m.title}</a> : m.title}
                </li>
              ))}
            </ul>
          )}
        </Card>
        <Card title={t("Earlier conversations")}>
          <ul className="space-y-1 text-sm">
            {history.map((h) => (
              <li key={h.id}><button type="button" className="text-left underline" onClick={() => void openConversation(h.id)}>{h.title}</button></li>
            ))}
          </ul>
        </Card>
      </aside>
    </div>
  );
}
