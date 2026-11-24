"use client";

import dynamic from "next/dynamic";
import { useLayoutEffect, type ComponentProps } from "react";
import SessionLoadingView from "@/components/chat/home/SessionLoadingView";
import type { ChatMessageList } from "./ChatMessageList";

type TranscriptProps = ComponentProps<typeof ChatMessageList> & {
  onReady: (ready: boolean) => void;
};

/** Start the renderer download alongside the session read or first send. */
export function preloadChatMessageList() {
  void import("./ChatMessageList").catch(() => undefined);
}

export const LazyChatMessageList = dynamic<TranscriptProps>(
  () => import("./ChatMessageList").then(({ ChatMessageList }) => {
    return function LoadedChatMessageList({ onReady, ...props }: TranscriptProps) {
      // Turn navigation needs the rendered anchors, which arrive at commit.
      useLayoutEffect(() => {
        onReady(true);
        return () => onReady(false);
      }, [onReady]);
      return <ChatMessageList {...props} />;
    };
  }),
  { ssr: false, loading: () => <SessionLoadingView /> },
);
