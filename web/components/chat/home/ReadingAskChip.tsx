"use client";

import { useEffect, useRef } from "react";

import { QuotedPassage } from "@/components/reading/QuotedPassage";
import { setReadingAsk, type ReadingAsk } from "@/lib/reading-turn-state";

/**
 * "Ask about this" in chat: the passage asked about in the document panel,
 * shown in the chat composer above the text until the next chat turn takes
 * it. Shown whenever a passage is waiting, so a minimised panel can never send
 * one silently. Lazy: the chat loads it only once a passage is asked about.
 */
export default function ReadingAskChip({ ask }: { ask: ReadingAsk }) {
  const ref = useRef<HTMLDivElement>(null);
  // Each Ask focuses this composer's text box, caret at the end, and leaves
  // what the user had typed: the passage travels as the turn's selection,
  // never as text in the box. A new Ask is a new object, so it refocuses.
  useEffect(() => {
    const input = ref.current?.parentElement?.querySelector("textarea");
    if (!input) return;
    input.focus();
    input.setSelectionRange(input.value.length, input.value.length);
  }, [ask]);
  return (
    <div ref={ref} data-reading-ask-chip="" data-page={ask.page}>
      <QuotedPassage
        quote={ask.fields.reading_viewport.selection}
        page={ask.page}
        onRemove={() => setReadingAsk(null)}
      />
    </div>
  );
}
