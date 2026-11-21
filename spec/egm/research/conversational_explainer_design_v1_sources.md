# Conversational Explainer v1: source and preservation ledger

Date: 2026-10-31 (Asia/Calcutta). Phase: implementation design only.

## Verified baseline

- Branch: `explainer`.
- HEAD: `bcb8d7236da64d21aa65c1e60f6b303a1ec68913`.
- Current concept and owner amendments are the inputs, not the earlier unamended brainstorm.
- Git status was captured before writing the implementation design. The five tracked modifications below were already present; this phase must not reset or extend them outside its new documentation package.
- This ledger records file versions, not a claim that every file was read in full. Actual full and targeted reads are recorded in each focused review.

```text
 M spec/backend/api-sessions.md
 M spec/backend/services/session-turns.md
 M spec/egm/concepts_brief.md
 M spec/web/components-chat-home.md
 M spec/web/tests.md
?? azure-openai-setup.json
?? spec/egm/concepts_brief_slice2.md
?? spec/egm/goldfish_raw/explainer-egm-codebase-details.md
?? spec/egm/goldfish_raw/explainer-egm-comprehension.md
?? spec/egm/goldfish_raw/explainer-egm-design.md
?? spec/egm/goldfish_raw/explainer-egm-implementation-readiness.md
?? spec/egm/goldfish_raw/explainer-egm-structural.md
?? spec/egm/goldfish_raw/explainer-egm-zoom-out.md
?? spec/egm/goldfish_raw/explainer_brainstorm_synthesis.md
?? spec/egm/research/conversational_explainer_design_v1_review_request.md
?? spec/egm/research/conversational_explainer_owner_amendments.md
?? spec/egm/research/conversational_explainer_review_request.md
?? spec/egm/research/conversational_explainer_working_notes.md
?? the-inevitable-vision-capabilities/
```

## Input precedence and protocol

The [implementation-design mission](<C:/Users/Govin/.codex/attachments/82d9031c-77ca-4f92-a8d8-a486ac0097a8/Pasted text.txt>) authorizes the complete versioned design package and focused independent reviews; it expressly excludes application implementation in this phase. It specifies a separate artifact, so the historical `spec/egm/design_draft.md` is preserved.

The accepted [concept brief](../concepts_brief.md) and [owner amendments](conversational_explainer_owner_amendments.md) control product behavior. The [working notes](conversational_explainer_working_notes.md) and [original synthesis](../goldfish_raw/explainer_brainstorm_synthesis.md) provide historical context, not fresh source or runtime verification. In particular, the owner's automatic panel-close return/recap rule supersedes the historical paused-return recommendation.

The installed [draft skill](C:/Users/Govin/.claude/plugins/cache/egm/egm/0.1.0/skills/egm-draft/SKILL.md), [execution instructions](C:/Users/Govin/.claude/plugins/cache/egm/egm/0.1.0/resources/execution_instructions.md), [integration guide](C:/Users/Govin/.claude/plugins/cache/egm/egm/0.1.0/docs/codex.md) and [template](C:/Users/Govin/.claude/plugins/cache/egm/egm/0.1.0/skills/egm-draft/references/design_doc.md) were read. This is a proposed engineering design for owner review, not an approved design or a claim to have run the full `egm-review` macro.

The [focused dispatch](conversational_explainer_design_v1_review_request.md) defines three independent source advisories and a fourth fresh readiness check. Reviewers receive absolute source/persona/standard paths with `fork_turns: "none"`; no parent transcript or cross-review findings are supplied. Actual final returns and read receipts must be preserved before review completion is claimed.

## Root source snapshots

SHA-256 hashes below were captured against the working files after branch/HEAD verification. Sources are read without importing the application or opening runtime settings, secrets, stored sessions or user data.

| File | SHA-256 |
| --- | --- |
| [AGENTS.md](C:/Users/Govin/Desktop/deeptutor/DeepTutor/AGENTS.md) | `2CD5631618FE8CFBCBE4B0016931C70BCC266DB3E272BDD9C495D87BE8D5E53F` |
| [AGENT.md](C:/Users/Govin/Desktop/deeptutor/DeepTutor/AGENT.md) | `B918D60592E6A93037E2E385154091ACF2A6E06B3C7313ECD4B7A122F10D3BD7` |
| [CODEX.md](C:/Users/Govin/Desktop/deeptutor/DeepTutor/CODEX.md) | `7BC5185F2B48C13CD829968B4661C7FDA1523B645097C8D89DE8E07EBA861A11` |
| [spec/README.md](C:/Users/Govin/Desktop/deeptutor/DeepTutor/spec/README.md) | `9DC235D5CE3681D7DEBF529D0F5C81FE247EE715C2190519E27B5073272BD153` |
| [spec/egm/concepts_brief.md](C:/Users/Govin/Desktop/deeptutor/DeepTutor/spec/egm/concepts_brief.md) | `2E3313F38F6FFFCE56AA505105697C4D3460A487DDF6652A50FC5963E69F5765` |
| [spec/egm/research/conversational_explainer_working_notes.md](C:/Users/Govin/Desktop/deeptutor/DeepTutor/spec/egm/research/conversational_explainer_working_notes.md) | `8AA1488ABF590627460E1D9955B496CED7251D7D7C7DA04D77A0930E62906614` |
| [spec/egm/research/conversational_explainer_owner_amendments.md](C:/Users/Govin/Desktop/deeptutor/DeepTutor/spec/egm/research/conversational_explainer_owner_amendments.md) | `631AD71F432E590B4F024B68082A607ABA8B42367FF5597F751F79981367AE4B` |
| [spec/egm/goldfish_raw/explainer_brainstorm_synthesis.md](C:/Users/Govin/Desktop/deeptutor/DeepTutor/spec/egm/goldfish_raw/explainer_brainstorm_synthesis.md) | `B8718589C83909DF3928766BDF82A9D0B04A799842127E76534E6E3FE4D6C93B` |
| [spec/egm/concepts_brief_slice2.md](C:/Users/Govin/Desktop/deeptutor/DeepTutor/spec/egm/concepts_brief_slice2.md) | `0E462EC00C1A5F5F87D79BDA0C3424E51FDC018A4ADF523495E2129903A5622A` |
| [spec/egm/design_draft.md](C:/Users/Govin/Desktop/deeptutor/DeepTutor/spec/egm/design_draft.md) | `8691314A34392591BD11A9A26C23647B11A554111F30882206E041DBE69ADCC0` |
| [deeptutor/core/turn_request.py](C:/Users/Govin/Desktop/deeptutor/DeepTutor/deeptutor/core/turn_request.py) | `040A1550422AD7319A79F9B80A2074E3D7253EB23EAAEFF09BC2AB66C46FFB47` |
| [deeptutor/app/contracts.py](C:/Users/Govin/Desktop/deeptutor/DeepTutor/deeptutor/app/contracts.py) | `C2A587660CB6AF090AA389F220A9CE6B3F4F779D5BFE946193DD92A459510347` |
| [deeptutor/app/service.py](C:/Users/Govin/Desktop/deeptutor/DeepTutor/deeptutor/app/service.py) | `1BBA3AD58E625056CE06BB562A0B86FEEEECDA0036FF406B324C25F25443F9D6` |
| [deeptutor/api/contracts/turn_protocol.py](C:/Users/Govin/Desktop/deeptutor/DeepTutor/deeptutor/api/contracts/turn_protocol.py) | `0F14A61859D6700FF798ECC29738BCCC169D662115EDBC1C8DC02FE63269344F` |
| [deeptutor/api/routers/unified_ws.py](C:/Users/Govin/Desktop/deeptutor/DeepTutor/deeptutor/api/routers/unified_ws.py) | `A6B7942358AEBBF1B7314EDB596C6FAB9160545A1A701D9CCB50556FCD3CE557` |
| [deeptutor/api/routers/sessions.py](C:/Users/Govin/Desktop/deeptutor/DeepTutor/deeptutor/api/routers/sessions.py) | `9829F9502CD57BE7ADDA12D640A289EF0F18FDD2D08F721771606E157B77BDAB` |
| [deeptutor/api/routers/voice.py](C:/Users/Govin/Desktop/deeptutor/DeepTutor/deeptutor/api/routers/voice.py) | `2F2AFAFEEA6B2F3C6915258086CC842B943FEDCA4C8A8916A81FCA7C17228AFF` |
| [deeptutor/services/session/protocol.py](C:/Users/Govin/Desktop/deeptutor/DeepTutor/deeptutor/services/session/protocol.py) | `F025823B951B3FF26B9B083ACBBB71DBA05737E199104E43CA35D003E9606044` |
| [deeptutor/services/session/explorations.py](C:/Users/Govin/Desktop/deeptutor/DeepTutor/deeptutor/services/session/explorations.py) | `96C965EF64B741A87300FE7EC84B6514763DB8E5D12CE337E85F61B816132049` |
| [deeptutor/services/session/turns/request_preparer.py](C:/Users/Govin/Desktop/deeptutor/DeepTutor/deeptutor/services/session/turns/request_preparer.py) | `07EEB8C2EE7A4414EC6167B1BB393268B83D4136D9923575FAD334D7D4207DCC` |
| [deeptutor/services/session/turns/lifecycle.py](C:/Users/Govin/Desktop/deeptutor/DeepTutor/deeptutor/services/session/turns/lifecycle.py) | `9073002E4234AE6CF765CC25E58194648A57231B63495BE2C3EFCA65BD76D7C8` |
| [deeptutor/services/session/turns/executor.py](C:/Users/Govin/Desktop/deeptutor/DeepTutor/deeptutor/services/session/turns/executor.py) | `6DCFA496ABD1A9A49C62DE8853FD1F5FAC08FA689CA7D68475B68C8D02C85F5F` |
| [deeptutor/services/config/runtime_settings.py](C:/Users/Govin/Desktop/deeptutor/DeepTutor/deeptutor/services/config/runtime_settings.py) | `2A4C3A260AEA91CD4C13F0D4A1E2373B61EC3809C2F0A81609DF820B8252BDC4` |
| [deeptutor/services/voice/__init__.py](C:/Users/Govin/Desktop/deeptutor/DeepTutor/deeptutor/services/voice/__init__.py) | `520B6B7C17447109D4648D76F989A9F077E67774730C6B8979C44945F5B7181E` |
| [deeptutor/services/voice/base.py](C:/Users/Govin/Desktop/deeptutor/DeepTutor/deeptutor/services/voice/base.py) | `D665D944DADA49BB34A558BE335859E4194B9474F200D971C0106116EA1171CB` |
| [deeptutor/services/voice/config.py](C:/Users/Govin/Desktop/deeptutor/DeepTutor/deeptutor/services/voice/config.py) | `E3759AC97BE15FFC21DF428488EC51E10AEA11A6AC7DB78284C883E7EBB6A1BE` |
| [deeptutor/capabilities/lesson/loop.py](C:/Users/Govin/Desktop/deeptutor/DeepTutor/deeptutor/capabilities/lesson/loop.py) | `F662AFDE3330AEDFA7220574EB50E1FF28F35BC5B7773CB6DD69EF9235B34069` |
| [deeptutor/capabilities/lesson/units.py](C:/Users/Govin/Desktop/deeptutor/DeepTutor/deeptutor/capabilities/lesson/units.py) | `949E81BAE047ED5068CD848B60A976CF99BFE40A63715A0BF5FEB88B4BA14E46` |
| [web/features/chat/ChatStateAdapter.tsx](C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/features/chat/ChatStateAdapter.tsx) | `EF9734BB799A2F9AE33B68C574C381FB305D7A1ACDF795B30EA941876971D4AD` |
| [web/features/chat/components/ChatWorkspace.tsx](C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/features/chat/components/ChatWorkspace.tsx) | `352BEF38706B3251F18DA05E34E05D6CDCBB7DC0642A1A2E41123E8CB48F897F` |
| [web/features/chat/messages/ChatMessageList.tsx](C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/features/chat/messages/ChatMessageList.tsx) | `41BE2870158CE1E4824EBE3BFE2A0FDED0B6DA56DEEBE529D917BED493E1E147` |
| [web/features/chat/transport/UnifiedTurnClient.ts](C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/features/chat/transport/UnifiedTurnClient.ts) | `5C5E1D346592A1888C3704F507E91AFDB87FA816E254D28FD9DF604DC03AD5ED` |
| [web/features/chat/transport/TurnRuntimeClient.ts](C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/features/chat/transport/TurnRuntimeClient.ts) | `A6617C729C250339B999E2C5CC3FFD51F184A8EA91E910158F6D3FA7A9BEA8F9` |
| [web/features/chat/model/protocol.ts](C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/features/chat/model/protocol.ts) | `A6E9394E11441EA059027038DD1E9975112B8117DBA0AB77AD93667790974818` |
| [web/context/QuizFollowupContext.tsx](C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/context/QuizFollowupContext.tsx) | `F845D9C997F25ACA6F565E3F7FE8326E0EFE13DC35F7A5645261CE26A87DCA62` |
| [web/components/quiz/FollowupChatComposer.tsx](C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/components/quiz/FollowupChatComposer.tsx) | `A24B44C2C7583C95B7647161A71C3113AB88C4CA7F7FDFB7AC79925BFF453B06` |
| [web/components/quiz/QuizFollowupTabBody.tsx](C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/components/quiz/QuizFollowupTabBody.tsx) | `18EDE3047E03F10ACC16FFAC33151084168CB1B787ACB1C378F68EA27615A7D1` |
| [web/components/chat/home/SessionViewerPanel.tsx](C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/components/chat/home/SessionViewerPanel.tsx) | `8FCF45AEB14D68E9FF6433F4319A1829E2604C2D681299CC786BEDB1102E049D` |
| [web/components/chat/home/SelectionLearningLayer.tsx](C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/components/chat/home/SelectionLearningLayer.tsx) | `9F4FE3DA3AF186E52E8C6A9815BA50D5B99688996F5AB5D93A2584F15E0C4C16` |
| [web/components/chat/home/SelectionAnswerWindow.tsx](C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/components/chat/home/SelectionAnswerWindow.tsx) | `C12F22A60EDED0629805BF71B1E9899DE935C5500E67073C19164A3D80BE1578` |
| [web/components/chat/home/ChatComposer.tsx](C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/components/chat/home/ChatComposer.tsx) | `5B536CBC46B596DB89781084FA2212DF90CCB2FD9D972685398F88E2C0B1CB41` |
| [web/hooks/useVoiceAutoplay.ts](C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/hooks/useVoiceAutoplay.ts) | `BD8D0765D93B4D61C47F1E5A890E2C196664EAC6BF66C80B7089079735CC0F82` |
| [web/hooks/useVoiceRecorder.ts](C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/hooks/useVoiceRecorder.ts) | `B2942BE8B28EE729D1459221519B0BB278AFAFD3709584FBC9E3E1440C535B6B` |
| [web/lib/selection-tutor.ts](C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/lib/selection-tutor.ts) | `5FFEE163EBC3F19735AD9076771879DF40C7C6F066B312B230DC74FE71D257DB` |
| [web/lib/lesson-units.ts](C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/lib/lesson-units.ts) | `1E0372591DBEB1E021E71078A139952B5845412C7463006577411FFD3F7FB610` |
| [web/lib/session-api.ts](C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/lib/session-api.ts) | `8FECF90B762CB1A4F7EAF3F9D059FE67FC0C0E667A67A178BBD7D7EFAEFE5074` |
| [web/.dependency-cruiser.cjs](C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/.dependency-cruiser.cjs) | `3BC083563735804DFB1D879996BE2FC2D4836240465A8A8E77E004753D6E18D3` |
| [web/package.json](C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/package.json) | `186FEBBDEE54A14E310B924F7A94BD589B8EB8B0499037311668D6B467F7232E` |
| [web/scripts/generate-contracts.mjs](C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/scripts/generate-contracts.mjs) | `32E8D6E831508729FB938C7C2C84A67A00BBD7BB2D3FA1BE883B77426057C0EE` |
| [web/scripts/e2e-fixture-stack.mjs](C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/scripts/e2e-fixture-stack.mjs) | `9A954921CD3EA0FA0E51A585AA6BF822CD7665CCDA847129AE4134483669669C` |
| [web/tests/chat-read-aloud-playback.spec.tsx](C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/tests/chat-read-aloud-playback.spec.tsx) | `0A36C0C5410FDDAA3587540C196D906E56B73550CA8DFD06D7917E2B5C692FC3` |
| [web/tests/e2e/lesson-journeys.audit.ts](C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/tests/e2e/lesson-journeys.audit.ts) | `AA5B206D6FC77BF18469C80D8914D90838A0D53E90989E9799B2F5917961E8E7` |
| [web/tests/e2e/turn-lifecycle.audit.ts](C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/tests/e2e/turn-lifecycle.audit.ts) | `A4472F15620CD2523CBD434A457C8CA9371F3BC80B507B4C061B587F3EDF9D7E` |
| [web/tests/selection-learning-layer.spec.tsx](C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/tests/selection-learning-layer.spec.tsx) | `3205503669054B88F5AB114E57BE0065ED20943AE8798C737A1D1F7BB8E88179` |
| [web/tests/lesson-units.test.ts](C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/tests/lesson-units.test.ts) | `E199090F6328187FEBAC7E7BEF6F6CFEE632FA08350A27A0179F4E98F758B93E` |
| [tests/api/test_voice_routes.py](C:/Users/Govin/Desktop/deeptutor/DeepTutor/tests/api/test_voice_routes.py) | `7B00FFFD37CB94FF6919B266B0580573D70C83067C6233951B40A4B3CD45AE2F` |
| [tests/services/test_voice.py](C:/Users/Govin/Desktop/deeptutor/DeepTutor/tests/services/test_voice.py) | `5D379EBAD994BC1EC91F1831D550E2DA21D72C7519AE2EF3EE7DDDB2D03BD973` |
| [tests/app/test_turn_application_service.py](C:/Users/Govin/Desktop/deeptutor/DeepTutor/tests/app/test_turn_application_service.py) | `DE99877B5C05C3B0C241E61A56E13A9880E0576973F5AF3557EB6C271A7FEBFC` |
| [.importlinter](C:/Users/Govin/Desktop/deeptutor/DeepTutor/.importlinter) | `EB29853544259B0F460ECA1E343EECB9B20474ED0F20170F9A20FE8B418A885D` |

## Evidence categories and limits

- **Verified source fact:** declaration or control flow inspected at a cited location.
- **Static inference:** a consequence of inspected control flow; not an observed runtime failure.
- **Inspected test:** a test or fixture exists and asserts a behavior; it has not passed in this phase merely because it was read.
- **Proposed contract:** a change specified by this design, not current functionality.
- **Spike required:** an unresolved property that needs a bounded future experiment.

Some exploratory guessed paths were absent, including `deeptutor/api/routers/runtime.py`, `deeptutor/api/routers/turns.py`, `web/context/ChatStateAdapter.tsx` and `web/features/chat/transport/CommandOutbox.ts`. Conclusions must cite actual files instead: the real state adapter is `web/features/chat/ChatStateAdapter.tsx`, and cancellation/admission declarations were read in the actual application service and WebSocket adapter. Truncated multi-file output was treated as partial evidence, not a completed full-file read.

The sandbox process launcher failed before command execution with `CreateProcessSecurityEnvironment` / `0x80070020`. Narrow read-only commands were run through the host's escalation review. This is a tooling limitation, not evidence that source reads or tests passed. Documentation writes remain inside the authorized workspace.

No application imports, builds, application tests, provider calls, microphone capture or audible playback experiments are authorized or reported for this design phase. Final documentation validation and preservation results will be recorded in the design and focused review synthesis.

## Additional cited dependencies and workflow revisions

These snapshots cover additional source locations discovered during focused
inspection, the exact mission attachment and the installed workflow/personas.
They are version evidence, not a claim that every dependency received a full-file
audit. Native reviewer read receipts retain that distinction.

| File | SHA-256 |
| --- | --- |
| [deeptutor/services/session/sqlite_store.py](<C:/Users/Govin/Desktop/deeptutor/DeepTutor/deeptutor/services/session/sqlite_store.py>) | `06A3AD8EE427E83AA6FA025827B2ACBCDB57CB62FA4CBE2E5F96CB953226EE41` |
| [deeptutor/services/session/_turn_runtime_shared.py](<C:/Users/Govin/Desktop/deeptutor/DeepTutor/deeptutor/services/session/_turn_runtime_shared.py>) | `6EB6CED39D09327B5C7CFB337F7E0535FD9C40296234977B6F0AC6F4984158A8` |
| [deeptutor/services/llm/factory.py](<C:/Users/Govin/Desktop/deeptutor/DeepTutor/deeptutor/services/llm/factory.py>) | `DEE92BC40F741C566D9BBBD665BBF5172A08793CF231074D7784ED1457647050` |
| [deeptutor/runtime/orchestrator.py](<C:/Users/Govin/Desktop/deeptutor/DeepTutor/deeptutor/runtime/orchestrator.py>) | `B1BB879C54BAE066A9DA2FD44B40119C7C528D2AB215F74DB187298CE7362239` |
| [deeptutor/capabilities/audio_overview/pipeline.py](<C:/Users/Govin/Desktop/deeptutor/DeepTutor/deeptutor/capabilities/audio_overview/pipeline.py>) | `956EBDEFAE60F9EBCE358E0592CB40B2686AD131C5753BDAD46C96AC162E3B35` |
| [web/lib/failed-submissions.ts](<C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/lib/failed-submissions.ts>) | `BF1CFF9E901E90BFCFF1D2322070BADE0FBAD3EE5A4FB2B2D87BE1CED06BA8E6` |
| [web/components/chat/home/StandaloneComposer.tsx](<C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/components/chat/home/StandaloneComposer.tsx>) | `A1A69F67A43AA847A6621274164E1116DFE5B64677DBADC673237654F9829781` |
| [web/components/chat/home/LessonUnits.tsx](<C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/components/chat/home/LessonUnits.tsx>) | `3BA6139E6970D5A50C6ACDA47F08FDB007CD05040E79B0C20F6A31804BEB7332` |
| [web/components/chat/home/LazySessionViewerPanel.tsx](<C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/components/chat/home/LazySessionViewerPanel.tsx>) | `A85F8942B7EB1EE0C20F3A7C0B223DA3B7C7154AFE3C16F6E68850A703679B09` |
| [web/playwright.config.ts](<C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/playwright.config.ts>) | `7AF14F1FE4CCF23F2B3F4368807072A63300001E9AF348420A41EF940E83F187` |
| [tests/app/test_lost_ack_resend_reuses_session.py](<C:/Users/Govin/Desktop/deeptutor/DeepTutor/tests/app/test_lost_ack_resend_reuses_session.py>) | `84E9A16F0C21F5EFE739ECDABA19F5D82551688D57F89C17BB3533D94E7E3E7D` |
| [tests/services/session/test_turn_admission_lease.py](<C:/Users/Govin/Desktop/deeptutor/DeepTutor/tests/services/session/test_turn_admission_lease.py>) | `2B9F109203FFC24503F850F15E7581724302689ED5B673E5E79758B51ED692B9` |
| [deeptutor/testing/turn_fixture.py](<C:/Users/Govin/Desktop/deeptutor/DeepTutor/deeptutor/testing/turn_fixture.py>) | `BDD545D9F51024A4DFECB77287C75557C53BE03ADFB3A9CD4839B1964EF264B8` |
| [scripts/export_frontend_contracts.py](<C:/Users/Govin/Desktop/deeptutor/DeepTutor/scripts/export_frontend_contracts.py>) | `94CA05A7311815262EA2146615FC34963063FC9782548EF95DB67D54C3E9661A` |
| [C:/Users/Govin/.codex/attachments/82d9031c-77ca-4f92-a8d8-a486ac0097a8/Pasted text.txt](<C:/Users/Govin/.codex/attachments/82d9031c-77ca-4f92-a8d8-a486ac0097a8/Pasted text.txt>) | `F0A766FA379E06582B2EE8C2F0C46A9119B11E5601B85397EBDB491C6F8A0F8A` |
| [C:/Users/Govin/.claude/plugins/cache/egm/egm/0.1.0/skills/egm-draft/SKILL.md](<C:/Users/Govin/.claude/plugins/cache/egm/egm/0.1.0/skills/egm-draft/SKILL.md>) | `1718EAB3546B0888EF58DCCA20C0143CD431A6645DA8C6F633840D617B0FB621` |
| [C:/Users/Govin/.claude/plugins/cache/egm/egm/0.1.0/resources/execution_instructions.md](<C:/Users/Govin/.claude/plugins/cache/egm/egm/0.1.0/resources/execution_instructions.md>) | `791DF19860B2633389C642E94C06BD747512F96EE0CC5BE2809106A562848163` |
| [C:/Users/Govin/.claude/plugins/cache/egm/egm/0.1.0/docs/codex.md](<C:/Users/Govin/.claude/plugins/cache/egm/egm/0.1.0/docs/codex.md>) | `90EE73C60BB581B467B05BCC54568F05C08DEC43CE3A99353532AABC3157321E` |
| [C:/Users/Govin/.claude/plugins/cache/egm/egm/0.1.0/agents/design_critic.md](<C:/Users/Govin/.claude/plugins/cache/egm/egm/0.1.0/agents/design_critic.md>) | `FA91D7EF07F2657F810C556F823DD4AB299CD0C211433933056EDA5CA981A716` |
| [C:/Users/Govin/.claude/plugins/cache/egm/egm/0.1.0/agents/codebase_details.md](<C:/Users/Govin/.claude/plugins/cache/egm/egm/0.1.0/agents/codebase_details.md>) | `A19676ACC9BF53D155B7B0A9C63D6B63C39BD43393BCB503D2F3A5FE62C6CD42` |
| [C:/Users/Govin/.claude/plugins/cache/egm/egm/0.1.0/agents/implementation_readiness.md](<C:/Users/Govin/.claude/plugins/cache/egm/egm/0.1.0/agents/implementation_readiness.md>) | `5E9DA8C6F7D22C6F0835393475F81ABA670D37C5468E109122E01207F09EF5E0` |
| [C:/Users/Govin/.claude/plugins/cache/egm/egm/0.1.0/resources/document_standards/feature-spec-standard.md](<C:/Users/Govin/.claude/plugins/cache/egm/egm/0.1.0/resources/document_standards/feature-spec-standard.md>) | `FBC700C811E936C736798C15EAFBEBD65A54F72B23684AF435A7961378EFA349` |
| [C:/Users/Govin/.claude/plugins/cache/egm/egm/0.1.0/resources/document_standards/implementation-readiness-standard.md](<C:/Users/Govin/.claude/plugins/cache/egm/egm/0.1.0/resources/document_standards/implementation-readiness-standard.md>) | `DB81BC74D6102A2DF683DBB946821FF32CDD6D578966CAAE9CAE82EA501054FB` |

The final readiness reviewer inspected the implementation design at SHA-256
`AE69B359E71BCC4BFC6A96CBFF0E67666EBAE6989571E96C9081CC2B96F0081E`. Subsequent root revisions resolving
its findings are identified separately; they are not represented as another
independent review.

## Final readiness dependencies

These additional snapshots identify recovery/math/cache evidence from the final
review and the existing multi-worker test integration path added to the inventory.

| File | SHA-256 |
| --- | --- |
| [deeptutor/runtime/coordination/recovery.py](C:/Users/Govin/Desktop/deeptutor/DeepTutor/deeptutor/runtime/coordination/recovery.py) | `221D0E5B067341C9AC50D2927164A774A17AA8A6E7C85D1B85B2A52C299F532D` |
| [deeptutor/services/voice/speech_text.py](C:/Users/Govin/Desktop/deeptutor/DeepTutor/deeptutor/services/voice/speech_text.py) | `A678D27077E4C9732254A1AF03D5A6D7690616577E64DE6F707AABEB9EC520CC` |
| [web/lib/client-cache.ts](C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/lib/client-cache.ts) | `53A44ED21094C905CA0B8FD81FE7AF0E650071570F0BF160E521FCE957D383E1` |
| [tests/app/test_multiworker_turn_application.py](C:/Users/Govin/Desktop/deeptutor/DeepTutor/tests/app/test_multiworker_turn_application.py) | `C6FE123F9EB76862ED8D3BC8849A531E8F15B427B1070790FFFECB16EC6A31FD` |
