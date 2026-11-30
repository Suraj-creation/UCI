import { asDate } from './model'

export function formatMinute(minute: number) {
  const hours = Math.floor(minute / 60)
  const rest = minute % 60
  return String(hours).padStart(2, '0') + ':' + String(rest).padStart(2, '0')
}

export function formatDay(language: string, value: number | null | undefined) {
  const date = asDate(value)
  return date ? date.toLocaleDateString(language, { weekday: 'short', day: 'numeric', month: 'short' }) : ''
}

export function formatMoment(language: string, value: number | null | undefined) {
  const date = asDate(value)
  return date ? date.toLocaleString(language, { weekday: 'short', day: 'numeric', month: 'short', hour: 'numeric', minute: '2-digit' }) : ''
}

export function formatTime(language: string, value: number | null | undefined) {
  const date = asDate(value)
  return date ? date.toLocaleTimeString(language, { hour: 'numeric', minute: '2-digit' }) : ''
}

/** A near due date reads "in 10 minutes"; a later one reads as a day ("Fri 28 Nov"). */
export function formatDue(language: string, value: number | null | undefined, now = Date.now()) {
  const date = asDate(value)
  if (!date) return ''
  const seconds = (date.getTime() - now) / 1000
  if (seconds <= 0) return formatMoment(language, value)
  if (seconds < 86_400) {
    const relative = new Intl.RelativeTimeFormat(language, { numeric: 'auto' })
    return seconds < 3_600 ? relative.format(Math.max(1, Math.round(seconds / 60)), 'minute')
      : relative.format(Math.round(seconds / 3_600), 'hour')
  }
  return formatDay(language, value)
}

export function deviceTimeZone() {
  try {
    return Intl.DateTimeFormat().resolvedOptions().timeZone || 'UTC'
  } catch {
    return 'UTC'
  }
}
