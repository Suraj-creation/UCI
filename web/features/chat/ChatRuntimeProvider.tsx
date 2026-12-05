"use client";

import { createContext, useContext, type ReactNode } from "react";
import { usePathname } from "next/navigation";

import { ChatStateAdapterProvider } from "./ChatStateAdapter";

const ChatRuntimeContext = createContext(false);

export function ChatRuntimeProvider({ children }: { children: ReactNode }) {
  const parent = useContext(ChatRuntimeContext);
  const pathname = usePathname();
  if (parent && process.env.NODE_ENV !== "production") {
    throw new Error(
      "ChatRuntimeProvider cannot be nested; scope one runtime per route subtree",
    );
  }

  return (
    <ChatRuntimeContext.Provider value>
      <ChatStateAdapterProvider readerRoute={pathname}>{children}</ChatStateAdapterProvider>
    </ChatRuntimeContext.Provider>
  );
}
