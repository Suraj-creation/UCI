"use client";

import { useCallback, useEffect, useRef, useState } from "react";

import { apiFetch, apiUrl } from "@/lib/api";
import { stripAudioMimeParameters } from "@/lib/voice-mime";

export type RecorderState = "idle" | "recording" | "transcribing";

/**
 * Microphone capture → backend transcription. Records via MediaRecorder, posts
 * the clip to ``/api/voice/stt`` (which uses the admin-configured STT
 * provider), and hands the transcript back through ``onTranscript``.
 */
export function useVoiceRecorder(onTranscript: (text: string) => void, options: { enabled?: boolean } = {}) {
  const [state, setState] = useState<RecorderState>("idle");
  const [error, setError] = useState<string | null>(null);
  const recorderRef = useRef<MediaRecorder | null>(null);
  const chunksRef = useRef<Blob[]>([]);
  const streamRef = useRef<MediaStream | null>(null);
  const onTranscriptRef = useRef(onTranscript);
  const enabledRef = useRef(options.enabled !== false);
  enabledRef.current = options.enabled !== false;
  const permissionGeneration = useRef(0);
  const busyRef = useRef(false);
  const transcriptionRef = useRef<AbortController | null>(null);
  const invalidatePermission = useCallback(() => { permissionGeneration.current++; }, []);
  onTranscriptRef.current = onTranscript;

  const releaseStream = useCallback(() => {
    streamRef.current?.getTracks().forEach((track) => track.stop());
    streamRef.current = null;
  }, []);

  // Cancellation discards the clip; Stop still submits ordinary dictation.
  // Detach before stop(), which may synchronously deliver final media events.
  const cancelCapture = useCallback(() => {
    invalidatePermission();
    busyRef.current = false;
    transcriptionRef.current?.abort();
    transcriptionRef.current = null;
    const recorder = recorderRef.current;
    recorderRef.current = null;
    if (recorder) {
      recorder.ondataavailable = null;
      recorder.onstop = null;
      recorder.onerror = null;
      try { if (recorder.state !== "inactive") recorder.stop(); }
      catch { /* A failed device still needs its stream released. */ }
    }
    chunksRef.current = [];
    releaseStream();
  }, [invalidatePermission, releaseStream]);

  const cancel = useCallback(() => {
    cancelCapture();
    setState("idle");
    setError(null);
  }, [cancelCapture]);

  const start = useCallback(async () => {
    if (busyRef.current || !enabledRef.current) return;
    busyRef.current = true;
    const generation = ++permissionGeneration.current;
    const current = () => enabledRef.current && permissionGeneration.current === generation;
    setError(null);
    if (
      typeof navigator === "undefined" ||
      !navigator.mediaDevices?.getUserMedia ||
      typeof MediaRecorder === "undefined"
    ) {
      busyRef.current = false;
      setError("Recording is not supported in this browser.");
      return;
    }
    let stream: MediaStream;
    try {
      stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    } catch {
      if (current()) {
        busyRef.current = false;
        setError("Microphone permission denied.");
      }
      return;
    }
    if (!current()) {
      stream.getTracks().forEach(track => track.stop());
      return;
    }
    streamRef.current = stream;
    try {
      const recorder = new MediaRecorder(stream);
      recorderRef.current = recorder;
      chunksRef.current = [];
      recorder.ondataavailable = (event) => {
        if (current() && event.data && event.data.size > 0) chunksRef.current.push(event.data);
      };
      recorder.onstop = async () => {
        if (!current()) return;
        const mimeType = stripAudioMimeParameters(recorder.mimeType);
        releaseStream();
        const blob = new Blob(chunksRef.current, { type: mimeType });
        chunksRef.current = [];
        if (!blob.size) {
          busyRef.current = false;
          setState("idle");
          return;
        }
        setState("transcribing");
        const abort = new AbortController();
        transcriptionRef.current = abort;
        try {
          const ext = mimeType.includes("ogg")
            ? "ogg"
            : mimeType.includes("mp4")
              ? "mp4"
              : "webm";
          const form = new FormData();
          form.append("file", blob, `recording.${ext}`);
          const resp = await apiFetch(apiUrl("/api/voice/stt"), {
            method: "POST",
            body: form,
            signal: abort.signal,
          });
          if (!current()) return;
          if (!resp.ok) {
            const detail = (await resp.json().catch(() => null)) as {
              detail?: string;
            } | null;
            throw new Error(
              detail?.detail || `Transcription failed (HTTP ${resp.status}).`,
            );
          }
          const data = (await resp.json()) as { text?: string };
          const text = (data.text || "").trim();
          if (text && current()) onTranscriptRef.current(text);
        } catch (err) {
          if (current()) setError(err instanceof Error ? err.message : "Transcription failed.");
        } finally {
          if (current()) {
            busyRef.current = false;
            transcriptionRef.current = null;
            setState("idle");
          }
        }
      };
      recorder.onerror = () => {
        if (!current()) return;
        cancelCapture();
        setState("idle");
        setError("Recording failed.");
      };
      recorder.start();
      setState("recording");
    } catch {
      if (!current()) return;
      cancelCapture();
      setState("idle");
      setError("Recording failed.");
    }
  }, [releaseStream, cancelCapture]);

  const stop = useCallback(() => {
    const recorder = recorderRef.current;
    if (recorder && recorder.state !== "inactive") {
      recorder.stop(); // fires onstop → transcribe
    }
  }, []);

  const toggle = useCallback(() => {
    if (state === "recording") stop();
    else if (state === "idle") void start();
  }, [start, state, stop]);

  useEffect(() => {
    if (options.enabled !== false) return;
    cancel();
  }, [options.enabled, cancel]);

  // Disposal also aborts STT; a discarded recording must never become input.
  useEffect(() => () => cancelCapture(), [cancelCapture]);

  return { state, error, toggle, start, stop, cancel };
}
