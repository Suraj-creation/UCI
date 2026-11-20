"use client";

import { createContext, useContext, useSyncExternalStore, type ReactNode } from "react";
import type { ExplanationCoordinator } from "@/features/chat/model/explanation";

const ExplanationContext = createContext<ExplanationCoordinator | null>(null);

export function ExplanationProvider({ coordinator, children }: {
  coordinator: ExplanationCoordinator;
  children: ReactNode;
}) {
  return <ExplanationContext.Provider value={coordinator}>{children}</ExplanationContext.Provider>;
}

export function useExplanationCoordinator() {
  const coordinator = useContext(ExplanationContext);
  if (!coordinator) throw new Error("ExplanationProvider is required");
  return coordinator;
}

export function useOptionalExplanationCoordinator() {
  return useContext(ExplanationContext);
}

export function useExplanationSnapshot() {
  const coordinator = useExplanationCoordinator();
  return useSyncExternalStore(coordinator.subscribe, coordinator.getSnapshot, coordinator.getSnapshot);
}
