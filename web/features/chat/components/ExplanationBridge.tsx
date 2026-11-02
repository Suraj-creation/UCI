"use client";

import { useEffect } from "react";
import { ExplanationFailure } from "@/lib/explanation-errors";
import { useExplanationCoordinator } from "@/context/ExplanationContext";
import {
  isCurrentExplanationJob,
  isCurrentExplanationOwner,
  type ExplanationCompletion,
  type ExplanationWork,
} from "@/features/chat/model/explanation";
import { buildExplanationCheckpoint, explanationCheckpointOwner } from "@/features/chat/model/explanation-checkpoint";
import {
  createExplanationCheckpointWriter,
  type ExplanationCheckpointPorts,
} from "@/features/chat/transport/ExplanationCheckpointClient";

export interface ExplanationPorts {
  /** Fresh, uncached policy before each provider/media boundary. False revokes ownership. */
  authorize?(signal: AbortSignal): Promise<boolean>;
  execute(work: ExplanationWork, context: {
    signal: AbortSignal;
    emit(completion: ExplanationCompletion): void;
  }): void | Promise<void>;
  stopPlayback?(): void;
  pausePlayback?(): void;
}

/** Injected work stays inert until an explicit experience passes the default-off policy. */
export function ExplanationBridge({ ports, checkpointPorts }: {
  ports?: ExplanationPorts;
  checkpointPorts?: ExplanationCheckpointPorts;
}) {
  const coordinator = useExplanationCoordinator();
  useEffect(() => {
    if (!checkpointPorts) return;
    const writer = createExplanationCheckpointWriter({ coordinator, ...checkpointPorts });
    // Mount/replacement/restore are not user actions and must not rewrite saved state.
    const fingerprint = () => {
      const snapshot = coordinator.getSnapshot();
      return JSON.stringify([explanationCheckpointOwner(snapshot), buildExplanationCheckpoint(snapshot)]);
    };
    let previous = fingerprint();
    let restorationSequence = coordinator.getSnapshot().restorationSequence;
    const unsubscribe = coordinator.subscribe(() => {
      const snapshot = coordinator.getSnapshot();
      const next = fingerprint();
      if (snapshot.restorationSequence !== restorationSequence) {
        restorationSequence = snapshot.restorationSequence;
        previous = next;
        return;
      }
      if (next === previous) return;
      previous = next;
      void writer.save();
    });
    return () => { unsubscribe(); writer.dispose(); };
  }, [coordinator, checkpointPorts]);
  useEffect(() => {
    if (!ports) return;
    let active = true;
    let ownsPlayback = false;
    const pending = new Map<string, AbortController>();
    const abort = () => {
      // Abort listeners can synchronously dispatch and register newer jobs.
      const controllers = [...pending.values()];
      pending.clear();
      for (const controller of controllers) controller.abort();
    };
    const unsubscribe = coordinator.subscribeEffects(effects => {
      for (const effect of effects) {
        if (!active) return;
        // Reentrant dispatch (even from a synchronous port) can replace this batch.
        if (!("token" in effect)) {
          if (!isCurrentExplanationOwner(coordinator.getSnapshot(), effect.owner)) continue;
          try {
            if (effect.type === "ABORT_PENDING") abort();
            else if (effect.type === "STOP_PLAYBACK") { ownsPlayback = false; ports.stopPlayback?.(); }
            else ports.pausePlayback?.();
          } catch {
            if (isCurrentExplanationOwner(coordinator.getSnapshot(), effect.owner)) {
              abort();
              coordinator.dispatch({ type: "CONTROL_FAILED", owner: effect.owner });
            }
            return;
          }
          continue;
        }
        if (!isCurrentExplanationJob(coordinator.getSnapshot(), effect.token)) continue;
        const controller = new AbortController();
        pending.set(effect.token.jobId, controller);
        if (effect.type === "PLAY") ownsPlayback = true;
        const emit = (completion: ExplanationCompletion) => {
          if (!active || controller.signal.aborted || !isCurrentExplanationJob(coordinator.getSnapshot(), effect.token)) return;
          if (effect.type === "PLAY" && (completion.type === "PLAYBACK_ENDED" || completion.type === "PLAYBACK_FAILED")) ownsPlayback = false;
          coordinator.dispatch({ ...completion, token: effect.token });
        };
        try {
          const execute = () => {
            if (!active || controller.signal.aborted || !isCurrentExplanationJob(coordinator.getSnapshot(), effect.token)) return;
            return ports.execute(effect, { signal: controller.signal, emit });
          };
          const requiresPolicy = effect.type === "REQUEST_NARRATION" || effect.type === "SYNTHESIZE" || effect.type === "PLAY";
          const result = requiresPolicy && ports.authorize
            ? ports.authorize(controller.signal).then(allowed => {
                if (allowed) return execute();
                if (active && !controller.signal.aborted && isCurrentExplanationJob(coordinator.getSnapshot(), effect.token)) {
                  coordinator.dispatch({ type: "POLICY_CHANGED", enabled: false });
                }
              }) : execute();
          // Keep the callback fenced even for ports that return before streaming finishes.
          void Promise.resolve(result).catch(error => {
            emit({ type: "WORK_FAILED", code: error instanceof ExplanationFailure ? error.code : "port_failed" });
          });
        } catch (error) {
          emit({ type: "WORK_FAILED", code: error instanceof ExplanationFailure ? error.code : "port_failed" });
        }
      }
    });
    return () => {
      active = false;
      unsubscribe();
      const current = coordinator.getSnapshot().current;
      if (current && pending.has(current.jobId)) coordinator.dispatch({ type: "WORK_CANCELLED", token: current });
      abort();
      if (ownsPlayback) {
        ownsPlayback = false;
        try { ports.stopPlayback?.(); }
        catch {
          // Owned work is already cancelled. An old cleanup error has no
          // authority over an intent created reentrantly during disposal.
        }
      }
    };
  }, [coordinator, ports]);
  return null;
}
