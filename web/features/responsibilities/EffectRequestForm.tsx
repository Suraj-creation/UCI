'use client'
import { useRef, useState } from 'react'
import { useTranslation } from 'react-i18next'
import { Button, Dialog, Field, InlineAlert } from '@/shared/ui'
import { calendarContent, parseCalendar } from './studyCalendar'
import { pairedNotes, pairedNotesTarget, parsePairedCopy } from './pairedNotes'
import { PairedCopyFacts } from './PairedCopyFacts'
import {
  commandCut,
  permissionDeadlines,
  type EffectDetail,
  type EffectsView,
  type Draft,
} from './effectsModel'
import { isDraftRefusal, type EffectsController } from './useEffects'
import type { Qualified } from './useAvailability'
import { newId } from './pending'
const P = 'responsibilitiesEffects.'
const inputClass =
  'w-full min-w-0 rounded-lg border border-input bg-background px-3 py-2 text-sm text-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring'
const destinationKey = ({ operation, target, audience }: EffectsView['catalogue'][number]) =>
  JSON.stringify([operation, target, audience])
export function EffectRequestForm({
  gate,
  view,
  controller,
  revision,
  now,
  onClose,
}: {
  gate: Qualified
  view: EffectsView
  controller: EffectsController
  revision: EffectDetail | null
  now: number
  onClose: () => void
}) {
  const { t, i18n } = useTranslation()
  const initial = revision?.action?.payload
  const [base] = useState(view.parent)
  const [selectedDestination, setSelectedDestination] = useState(() =>
    revision ? destinationKey(revision.permission) : view.catalogue[0] ? destinationKey(view.catalogue[0]) : ''
  )
  const destination = useRef<HTMLSelectElement>(null)
  const subjectField = useRef<HTMLTextAreaElement>(null)
  const [name, setName] = useState(revision?.permission.name ?? '')
  const [subject, setSubject] = useState(
    initial?.operation === 'message.send' ? initial.subject : ''
  )
  const [content, setContent] = useState(
    initial?.operation === 'message.send' ? initial.body : (initial?.content ?? '')
  )
  const [version, setVersion] = useState(
    initial?.operation === 'document.update' ? String(initial.expected_version) : '1'
  )
  const previousSession = initial?.operation === 'document.update' ? parseCalendar(initial.content) : null
  const [sessionTitle, setSessionTitle] = useState(previousSession?.title ?? '')
  const [sessionStart, setSessionStart] = useState(previousSession?.start_utc.slice(0, 16) ?? '')
  const [sessionEnd, setSessionEnd] = useState(previousSession?.end_utc.slice(0, 16) ?? '')
  const [accepted, setAccepted] = useState(false)
  const [identityFailed, setIdentityFailed] = useState(false)
  const target = view.catalogue.find(item => destinationKey(item) === selectedDestination)
  const isCalendar = !!target && target.target === view.calendar_target
  const calendar = calendarContent(sessionTitle, sessionStart, sessionEnd)
  const isPaired = target?.target === pairedNotesTarget
  const [pairingBusy, setPairingBusy] = useState(false)
  const [pairingNotice, setPairingNotice] = useState<'staged' | 'revoked' | 'unavailable' | null>(null)
  const [copy, setCopy] = useState(initial?.provider === 'paired-notes-v1' ? initial.content : '')
  async function updatePairing(action: 'proposal' | 'revoke') {
    setPairingBusy(true)
    setPairingNotice(null)
    try {
      setCopy(await pairedNotes(gate.owner, view.responsibility_id, action))
      setPairingNotice(action === 'revoke' ? 'revoked' : 'staged')
    } catch {
      setCopy('')
      setPairingNotice('unavailable')
    } finally {
      setPairingBusy(false)
    }
  }
  const [deadlines] = useState(() =>
    permissionDeadlines(gate.availability.evaluation_expires_at!)
  )
  const validText = (v: string, min: number, max: number) =>
    v.isWellFormed() && [...v].length >= min && [...v].length <= max
  const stale =
    base.record_version !== view.parent.record_version ||
    base.scope_version !== view.parent.scope_version ||
    base.control_version !== view.parent.control_version
  const valid =
    !!target &&
    (!isCalendar || calendar !== null) &&
    (!isPaired || !!parsePairedCopy(copy)) &&
    accepted &&
    validText(name, 1, 160) &&
    validText(subject, 0, 16384) &&
    validText(content, 0, 16384) &&
    (target.operation !== 'document.update' ||
      (/^[1-9][0-9]*$/.test(version) && Number.isSafeInteger(Number(version))))
  const disabled =
    pairingBusy ||
    !controller.writable ||
    !view.provider_available ||
    view.provider_quarantined ||
    stale ||
    !deadlines ||
    now >= Date.parse(deadlines.forward_expires_at) ||
    !valid
  async function save() {
    if (disabled || !target) return
    const expires = deadlines
    if (!expires || Date.now() >= Date.parse(expires.forward_expires_at)) return
    const draft: Draft =
      target.operation === 'message.send'
        ? {
            operation: 'message.send',
            target: target.target,
            audience: target.audience!,
            subject,
            body: content,
          }
        : {
            operation: 'document.update',
            target: target.target,
            expected_version: isCalendar || isPaired ? 1 : Number(version),
            content: isCalendar ? calendar! : isPaired ? copy : content,
          }
    const common = {
      ...commandCut(base),
      permission_name: name,
      accept_preparation: true as const,
      ...expires,
      draft,
    }
    let requestId: string | null = null
    if (!revision) {
      try {
        requestId = newId()
      } catch {
        setIdentityFailed(true)
        return
      }
    }
    const applied = await controller.submit(
      revision
        ? {
            operation: 'revise_intent',
            intent_id: revision.intent.intent_id,
            expected_generation: revision.intent.generation,
            ...common,
          }
        : {
            operation: 'request_intent',
            request_id: requestId!,
            ...common,
          }
    )
    if (applied) onClose()
  }
  return (
    <Dialog
      open
      size="lg"
      title={t(P + (revision ? 'reviseTitle' : 'requestTitle'))}
      description={t(P + 'preparationNote')}
      onClose={onClose}
      closeLabel={t(P + 'close')}
      busy={controller.busy}
      closeOnBackdrop={false}
      footer={
        <>
          <Button variant="secondary" disabled={controller.busy} onClick={onClose}>
            {t(P + 'close')}
          </Button>
          <Button
            type="submit"
            form="effect-request"
            disabled={disabled}
            loading={controller.busy}
          >
            {t(P + 'prepareAction')}
          </Button>
        </>
      }
    >
      <form
        id="effect-request"
        className="min-w-0 space-y-4"
        onSubmit={event => {
          event.preventDefault()
          void save()
        }}
      >
        <InlineAlert>{t(P + 'testOnly')}</InlineAlert>
        <p className="break-words text-xs text-muted-foreground">
          {t(P + 'context', {
            account: gate.availability.principal_id,
            workspace: gate.owner.workspace,
            parent: view.responsibility_id,
          })}
        </p>
        <p className="text-xs text-muted-foreground">
          {t(P + 'versions', {
            record: base.record_version,
            scope: base.scope_version,
            control: base.control_version,
          })}
        </p>
        {identityFailed && <InlineAlert tone="warning">{t(P + 'identityFailed')}</InlineAlert>}
        {stale && <InlineAlert tone="warning">{t(P + 'staleReview')}</InlineAlert>}
        {controller.notice === 'targetRefused' && (
          <InlineAlert tone="warning">
            <p>{t(P + 'targetRefused')}</p>
            {view.catalogue.length > 0 && (
              <Button
                variant="secondary"
                className="mt-2 h-auto min-h-11 max-w-full whitespace-normal"
                onClick={() => destination.current?.focus()}
              >
                {t(P + 'viewAllowedDestinations')}
              </Button>
            )}
          </InlineAlert>
        )}
        {(controller.notice === 'outboundContentRefused' || controller.notice === 'outboundAttachmentUnsupported' ||
          controller.notice === 'noticeRequiresOriginal') && (
          <InlineAlert tone="warning">
            <p>{t(P + controller.notice)}</p>
            <Button
              variant="secondary"
              className="mt-2 h-auto min-h-11 max-w-full whitespace-normal"
              onClick={() => subjectField.current?.focus()}
            >
              {t(P + 'editMessageText')}
            </Button>
          </InlineAlert>
        )}
        <Field label={t(P + 'permissionName')} hint={t(P + 'permissionNote')}>
          <input
            className={inputClass}
            value={name}
            onChange={e => setName(e.target.value)}
            required
          />
        </Field>
        <Field label={t(P + 'testTarget')}>
          <select
            ref={destination}
            className={inputClass}
            value={target ? selectedDestination : ''}
            disabled={controller.busy || pairingBusy}
            onChange={e => {
              controller.clearDraftRefusal()
              setSelectedDestination(e.target.value)
            }}
          >
            {!target && <option value="" disabled>{t(P + 'selectDestination')}</option>}
            {view.catalogue.map(item => (
              <option value={destinationKey(item)} key={destinationKey(item)}>
                {item.target === pairedNotesTarget ? t("Copy study notes on a paired device") :
                  item.target === view.calendar_target ? t("Create a study session") : t(
                  P +
                    (item.operation === 'message.send'
                      ? 'messageOperation'
                      : 'documentOperation')
                )}{' '}
                · {item.target}
                {item.audience && view.catalogue.some(other =>
                  other.operation === item.operation && other.target === item.target && other.audience !== item.audience
                ) && ' · ' + item.audience}
              </option>
            ))}
          </select>
        </Field>
        {isPaired ? (
          <section className="space-y-3">
            <p className="text-sm">{t('The paired helper can read the study notes in its granted test directory and prepare a copy for review.')}</p>
            <div className="flex flex-wrap gap-2">
              <Button type="button" variant="secondary" disabled={pairingBusy || controller.busy || !controller.writable || stale || pairingNotice === 'revoked'}
                onClick={() => void updatePairing('proposal')}>{t('Stage this file copy')}</Button>
              <Button type="button" variant="secondary" disabled={pairingBusy || controller.busy || !controller.writable || stale || pairingNotice === 'revoked'}
                onClick={() => void updatePairing('revoke')}>{t('Revoke directory grant')}</Button>
            </div>
            {copy && <PairedCopyFacts content={copy} />}
            {pairingNotice === 'revoked' && <InlineAlert>{t('Directory grant revoked.')}</InlineAlert>}
            {pairingNotice === 'unavailable' && <InlineAlert tone="warning">{t('The paired device could not confirm this request. Check the helper and directory grant.')}</InlineAlert>}
          </section>
        ) : isCalendar ? <>
          <Field label={t('Study session title')}><input className={inputClass} maxLength={160} value={sessionTitle} onChange={e => setSessionTitle(e.target.value)} required /></Field>
          <Field label={t('Start time (UTC)')}><input className={inputClass} type="datetime-local" value={sessionStart} onChange={e => setSessionStart(e.target.value)} required /></Field>
          <Field label={t('End time (UTC)')}><input className={inputClass} type="datetime-local" value={sessionEnd} onChange={e => setSessionEnd(e.target.value)} required /></Field>
        </> : target?.operation === 'message.send' ? (
          <>
            <p className="break-words text-sm">
              {t(P + 'audience')}: {target.audience}
            </p>
            <Field label={t(P + 'subject')}>
              <textarea
                ref={subjectField}
                rows={2}
                className={inputClass}
                value={subject}
                onChange={e => setSubject(e.target.value)}
              />
            </Field>
          </>
        ) : (
          <Field label={t(P + 'expectedVersion')} hint={t(P + 'versionNote')}>
            <input
              className={inputClass}
              type="text"
              inputMode="numeric"
              value={version}
              onChange={e => setVersion(e.target.value)}
              required
            />
          </Field>
        )}
        {!isCalendar && !isPaired && <Field
          label={t(P + (target?.operation === 'message.send' ? 'body' : 'replacementContent'))}
          hint={t(P + 'contentNote')}
        >
          <textarea
            rows={7}
            className={inputClass}
            value={content}
            onChange={e => setContent(e.target.value)}
          />
        </Field>}
        <p className="text-xs text-muted-foreground">
          {t(P + 'permissionDeadline', {
            time: deadlines
              ? new Date(deadlines.forward_expires_at).toLocaleString(i18n.language)
              : t(P + 'expired'),
          })}
        </p>
        <label className="flex min-h-11 items-start gap-3 text-sm">
          <input
            type="checkbox"
            checked={accepted}
            onChange={e => setAccepted(e.target.checked)}
            className="mt-1 h-4 w-4 shrink-0"
          />
          <span>{t(P + 'acceptPreparation')}</span>
        </label>
        {controller.notice && !isDraftRefusal(controller.notice) && (
          <InlineAlert tone="warning">{t(P + controller.notice)}</InlineAlert>
        )}
      </form>
    </Dialog>
  )
}
