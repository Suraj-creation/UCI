# Floating coworker delivery choice — 2026-11-12

The owner answered the scoped hosting question during the resumed implementation session.

Question:

> For the floating voice/text coworker, which first delivery do you want? Both reuse existing chat/STT/TTS, require explicit microphone/send actions, and preserve AVEN's authority gates. DeepTutor currently hosts its single chat runtime only in workspace pages.

Selected answer:

> Global launcher + workspace panel (Recommended): present throughout the app; utility/settings pages hand off to the existing conversation runtime.

This selects the first delivery boundary: one visible launcher in supported authenticated app shells, a conversation panel using the existing workspace chat runtime, and an explicit utility/settings handoff. It rules out adding a second chat-runtime provider or silently lifting the runtime across every layout in this first delivery.

Existing native identity, content-workspace and learning-policy checks remain authoritative. Microphone capture, message submission and speech playback require the stated explicit user actions. This choice does not authorize a new voice provider, always-listening/wake-word behavior, outbound calls/messages, background responsibility execution, production activation or any unqualified AVEN authority. Canonical responsibilities remain separate tracking records under their approved owner and protocol.

The next concrete work is a file-complete implementation plan with host/bridge ownership, voice cancellation/late-result behavior, current-session scope, tests and documentation. This receipt records the hosting choice; it does not claim that plan or its implementation is already complete. The existing Slice 1 acceptance and review work continues independently.
