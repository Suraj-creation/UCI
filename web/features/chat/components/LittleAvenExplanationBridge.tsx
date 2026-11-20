"use client";
import { useEffect, useLayoutEffect, useMemo } from "react";
import { useTranslation } from "react-i18next";
import { useExplanationCoordinator, useExplanationSnapshot } from "@/context/ExplanationContext";
import { useQuizFollowupController } from "@/context/QuizFollowupContext";
import { recoveryPrincipal } from "@/lib/recovery-principal";
import { activeWorkspaceId } from "@/lib/workspace-scope";
import { createLittleAvenExplanation } from "../controllers/LittleAvenExplanation";
import { ExplanationBridge } from "./ExplanationBridge";
import type { useQuietFoundation } from "@/hooks/useQuietFoundation";

export function LittleAvenExplanationBridge({ quiet }: { quiet: ReturnType<typeof useQuietFoundation> }) {
  const coordinator = useExplanationCoordinator(), snapshot = useExplanationSnapshot();
  const controller = useQuizFollowupController();
  const { t } = useTranslation();
  const { ports, registerAnswer, retireNarration, checkpointPorts, setQuestionRetirement, cancelPendingTarget, setVoicePorts } = quiet;
  const adapter = useMemo(() => createLittleAvenExplanation({ coordinator, controller, home: ports,
    registerAnswer, retireNarration, beforeTarget: cancelPendingTarget,
    currentScope: () => { const principal = recoveryPrincipal(); return principal ? { principal, workspaceId: activeWorkspaceId() } : null; },
  }), [coordinator, controller, ports, registerAnswer, retireNarration, cancelPendingTarget]);
  useLayoutEffect(() => { adapter.setTranslation(t); }, [adapter, t]);
  useEffect(() => {
    controller.setTutorExplanationObserver(adapter.observer);
    setQuestionRetirement(adapter.retireQuestions);
    setVoicePorts({ source: adapter.captureSource, retain: adapter.retainCaptured, recover: adapter.retainRecovered });
    const release = adapter.mount();
    return () => { controller.setTutorExplanationObserver(null); setQuestionRetirement(null); setVoicePorts(null); release(); };
  }, [adapter, controller, setQuestionRetirement, setVoicePorts]);
  const audioExperience = Boolean(snapshot.experience) && !snapshot.modeExited;
  useEffect(() => {
    controller.setInputRetentionHandler(audioExperience ? adapter.retain : null);
    return () => controller.setInputRetentionHandler(null);
  }, [adapter, audioExperience, controller]);
  return <ExplanationBridge ports={adapter.ports} checkpointPorts={checkpointPorts} />;
}
