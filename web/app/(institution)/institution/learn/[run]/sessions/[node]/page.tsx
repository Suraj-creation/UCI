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
import { Button, Card, LoadingState, Notice } from "../../../../_ui";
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
  const { run, node } = useParams<{ run: string; node: string }>();
  const { me } = useInstitution();
  if (!me) return <LoadingState />;
  return <CohortTutorSession key={`${me.person.id}:${run}:${node}`} run={run} node={node} />;
}

function CohortTutorSession({ run, node }: { run: string; node: string }) {
  const { t } = useTranslation();
  const { me, can } = useInstitution();
  const [contextId, setContextId] = useState("");
  const [session, setSession] = useState<RunNode | null>(null);
  const [materials, setMaterials] = useState<Material[]>([]);
  const [history, setHistory] = useState<ConversationSummary[]>([]);
  const [sessionId, setSessionId] = useState<string | undefined>();
  const [messages, setMessages] = useState<ConversationMessage[]>([]);
  const [draft, setDraft] = useState("");
  const [busy, setBusy] = useState(false);
  const [opening, setOpening] = useState(false);
  const [sharing, setSharing] = useState(false);
  const [error, setError] = useState("");
  const [submissions, setSubmissions] = useState<SubmissionRow[]>([]);
  const [work, setWork] = useState<Record<string, string>>({});
  const abort = useRef<AbortController | null>(null);
  const generation = useRef(0);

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
    const current = generation.current;
    let live = true;
    const valid = () => live && generation.current === current;
    cohortContext(me.person.id, entry.membership_id, run).then((id) => { if (valid()) setContextId(id); }, (err) => { if (valid()) setError(refusal(err)); });
    institutionApi.runNodes(run).then((nodes) => { if (valid()) setSession(nodes.find((n) => n.key === node) ?? null); }, () => undefined);
    institutionApi.materials(run, node).then((rows) => { if (valid()) setMaterials(rows); }, (err) => { if (valid()) setError(refusal(err)); });
    institutionApi.mySubmissions(run).then((rows) => { if (valid()) setSubmissions(rows.filter((r) => r.node_key === node)); }, () => undefined);
    return () => { live = false; };
  }, [me, entry, run, node, refusal]);

  useEffect(() => {
    if (!contextId) return;
    const current = generation.current;
    let live = true;
    institutionApi.conversations(contextId).then((rows) => { if (live && generation.current === current) setHistory(rows); }, () => { if (live && generation.current === current) setHistory([]); });
    return () => { live = false; };
  }, [contextId]);

  useEffect(() => () => { generation.current++; abort.current?.abort(); }, []);

  const openConversation = async (id: string) => {
    if (busy || opening || sharing || !contextId) return;
    const current = generation.current;
    setOpening(true); setError("");
    try {
      const found = await institutionApi.conversation(contextId, id);
      if (generation.current !== current) return;
      setSessionId(id); setMessages(found.messages);
    } catch (err) { if (generation.current === current) setError(refusal(err)); }
    finally { if (generation.current === current) setOpening(false); }
  };

  const send = async () => {
    const content = draft.trim();
    if (!content || !contextId || busy || opening || sharing) return;
    const current = generation.current;
    setBusy(true);
    setError("");
    setDraft("");
    const userMessage: ConversationMessage = { id: -Date.now(), role: "user", content, created_at: Date.now() };
    const reply: ConversationMessage = { id: -Date.now() - 1, role: "assistant", content: "", created_at: Date.now() };
    setMessages((prev) => [...prev, userMessage, reply]);
    const controller = new AbortController();
    abort.current = controller;
    try {
      for await (const item of tutorTurn(contextId, { content, session_id: sessionId, node_key: node }, controller.signal)) {
        if (generation.current !== current) return;
        if (item.event === "session") setSessionId(item.data.session_id);
        if (item.event === "delta") {
          reply.content += item.data.text;
          setMessages((prev) => prev.map((message) => message.id === reply.id ? { ...reply } : message));
        }
        if (item.event === "error") setError(REFUSALS[item.data.code] ? t(REFUSALS[item.data.code]) : item.data.message);
      }
      if (generation.current === current) institutionApi.conversations(contextId).then((rows) => { if (generation.current === current) setHistory(rows); }, () => undefined);
    } catch (err) {
      if (generation.current !== current) return;
      setMessages((prev) => prev.filter((message) => message.id !== userMessage.id && message.id !== reply.id));
      setDraft((value) => value || content); // kept in memory only, never in browser storage (F6)
      setError(refusal(err));
    } finally {
      if (generation.current === current) setBusy(false);
      if (abort.current === controller) abort.current = null;
    }
  };

  const share = async () => {
    if (!sessionId || busy || opening || sharing) return;
    const current = generation.current;
    setSharing(true);
    try {
      await institutionApi.share(contextId, sessionId);
      if (generation.current !== current) return;
      setError("");
      window.alert(t("Your instructors can now see this conversation up to this point."));
    } catch (err) {
      if (generation.current === current) setError(refusal(err));
    } finally { if (generation.current === current) setSharing(false); }
  };

  const submitWork = async (slotKey: string) => {
    const text = (work[slotKey] ?? "").trim();
    if (!text) return;
    const current = generation.current;
    try {
      const body = /^https:\/\/\S+$/.test(text) ? { link: text } : { text };
      await institutionApi.submit(contextId, run, node, slotKey, body);
      if (generation.current !== current) return;
      setWork((prev) => ({ ...prev, [slotKey]: "" }));
      institutionApi.mySubmissions(run).then((rows) => { if (generation.current === current) setSubmissions(rows.filter((r) => r.node_key === node)); }, () => undefined);
    } catch (err) {
      if (generation.current === current) setError(refusal(err));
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
            <Button onClick={send} disabled={busy || opening || sharing || !contextId || !draft.trim()}>{busy ? t("Thinking…") : t("Send")}</Button>
            {sessionId && <Button tone="secondary" onClick={share} disabled={busy || opening || sharing} loading={sharing}>{t("Share with my instructors")}</Button>}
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
              <li key={h.id}><button type="button" className="text-left underline disabled:cursor-not-allowed disabled:opacity-50" disabled={busy || opening || sharing} onClick={() => void openConversation(h.id)}>{h.title}</button></li>
            ))}
          </ul>
        </Card>
      </aside>
    </div>
  );
}
