# AVEN local delivery for S3.1–S6.3

The December 1 work uses disposable identities, sources, providers, and
directories. The owner selected synthetic G4 policy and kept distinct-worker
and isolated-desktop qualification pending. Enabled paths use explicitly
configured evaluation profiles.

S3.1 shipped in `7f354c34881d6abcb5b25522c8c327559b6b1797`. The
integrated product changes are in
`444d3195cf662a1b7a4d1b563518d653237f415b`. The worksheet control and
fixture follow-up is `79d52339694823a40e210642a6ea2cb665b852cd`.
The independent controller heartbeat and authorization redaction are in
`859a8f359d1019def5bf6a16cfbcca61f174463a`.

## What a person can try

| Slice | Product route and operation | Scope of the local implementation |
| --- | --- | --- |
| S3.1 | In **Settings → Guardian**, select the demo learner and propose one private Practice check. In the learner's **Settings → Learner profile**, accept, check, reopen, pause, or stop. The guardian can shorten or revoke the permission. | The guardian sees permission and check time. The item remains private to the learner. Current native login, exact guardian relationship, synthetic consent, and learner choice all fence admission and read. [Fixture and verified cuts](S3_1_GUARDIAN_PRACTICE.md) |
| S3.2 | In the teacher's **Courses** page, save the synthetic worksheet, review that revision, inspect the named class and recipients, and open the separate send approval in **Responsibilities**. The learner reopens the shared worksheet from their **Courses** page. | The internal provider requires the active teacher course, current roster revision, and unexpired consent. Old reviews, removed learners, and unrelated teachers are refused. An expired unposted review can be renewed against the current audience. Operational fields in the worksheet stay limited to its title, body, revision and reviewed audience. [Classroom preview](S3_2_SYNTHETIC_CLASSROOM.md) |
| S4.1 | From a due **Practice** item, select **Prepare a study brief** and the enrolled worker. Save the requested focus. Close the original client and reopen the same result in **Inbox → Results** from another session. | The local and independent Windows worker use the same bounded extractive adapter and original brief records. It checks citations and leaves the requested focus marked for learner review, giving a partial result. The owner pins enrollment, stage, lease, source version, and artifact identity. Worker loss can leave a resumable checkpoint. A distinct qualified host and a live provider require separate evidence. |
| S4.2 | In the named workspace's **Inbox → Results**, select **Course file proposal**. Preview the allowed file and its revision, start the specialist, and open the cited proposal. | One ordinary top-level text or Markdown file, one cited excerpt, and one proposed location. The specialist runs separately and proposes no file action. File replacement or withdrawal removes the result from the authorized projection. |
| S5.1 | In **Courses**, open the granted synthetic course and connect its **Course feed**. Its panel shows the source, revision, and time of the last successful check. | A local read-only provider supplies a bounded snapshot. The service persists a cursor, deduplicates replays, catches up after restart, hides a revoked source, and keeps transient failures visibly stale. [Feed setup](S5_1_COURSE_FEED.md) |
| S5.2 | On a test responsibility, choose the sandbox study calendar. Set the title and UTC interval, prepare the action, review its destination and operation identity, and approve. **Check original outcome** reconciles a lost reply. | An independently launched loopback provider owns the test calendar records. Its fault cut commits once and drops the response. AVEN looks up the original operation without sending the approved body again. [Calendar sandbox setup](S5_2_SANDBOX_CALENDAR.md) |
| S6.1 | In **Responsibilities → Computer**, start the sealed worksheet. A second native session can watch. One controller can take over, save the form and explicitly hand control back. | The Windows AppContainer fixture has exclusive semantic form control, contact expiry, stop and cleanup. Watch-only mode and laptop edits ran in two signed-in contexts. A complete two-context handback and result reopen remain pending on the packaged client. Live remote navigation, private external sign-in, and physical-device acceptance also remain pending. |
| S6.2 | **Responsibilities → Computer → Isolated desktop** shows the host availability reason. The offline test applies the same control and artifact contract to a fixed desktop worksheet. | The adapter simulation covers exclusive input, handback, stop, contact loss, cleanup and stable result. Production desktop execution awaits a separately qualified host and adapter run. |
| S6.3 | On a test responsibility, choose **Paired study-notes copy**. Stage the source, destination and revision, then approve the exact create-only operation. Use **Check original outcome** if the helper goes away after publication. | One Windows loopback device helper and one chosen disposable NTFS directory. It pins the file and grant, refuses redirection and replacement, and recovers a single receipt after interruption. Physical-device pairing and remote transport remain pending. [Paired helper setup](S6_3_PAIRED_NOTES.md) |

## Verification commands

Set `DEEPTUTOR_HOME` to a new empty disposable directory before a backend
test command. Use CPython 3.13.15 with SQLite 3.53.1 for Windows custody
tests. The sealed browser phase also requires the repository's pinned
Chromium 143.0.7499.4 image on Windows AppContainer.

~~~text
python -m pytest -q tests/multi_user/test_study_permissions.py tests/multi_user/test_entitlements.py
python -m pytest -q tests/responsibility/test_classroom_worksheet.py tests/responsibility/test_managed_study_brief.py tests/responsibility/test_workspace_specialist.py
python -m pytest -q tests/services/test_course_feed.py tests/responsibility/test_course_feed_http.py tests/responsibility/test_study_calendar.py
python -m pytest -q tests/responsibility/test_computer_store.py tests/responsibility/test_desktop_worksheet_simulation.py tests/responsibility/test_paired_notes.py
python scripts/verify_responsibility_slice.py --phase n8-native
python scripts/verify_responsibility_slice.py --phase n8-handoff-browser --packaged-runtime web/.next-aven-control-work/standalone
python scripts/export_frontend_contracts.py --check
npm --prefix web run contracts:check
npm --prefix web run architecture:check
npm --prefix web run i18n:check
~~~

The package can be reused across evaluation profiles. Configure the local
launcher with the appropriate loopback backend and `DEEPTUTOR_AUTH_ENABLED=true`.
The classroom, browser and provider fixtures run under the effects evaluation
profile. The managed brief and specialist run under canonical study-review
storage. Each proof uses a separate disposable home.

The Windows package for the integrated S3–S5 and paired-file proof is
`bFD_gccchk1B-G7iO58Yn`. Its standalone server
SHA-256 is `eec2957ae8ca784f469854911cd7f01405ea598bd068e14d0c549b4259f271d7`.
The production build and its TypeScript pass completed. Python and frontend
architecture checks, API contract checks, and translation audit passed.
The focused Vitest run passed 93 tests across 11 suites.

The combined backend run during the first webpack build recorded 359 passes,
6 skips, 13 failures and one fixture error. The affected tests reported
storage, queue, or transaction deadlines, including on existing effects paths.
A serial run after the build passed all 49 selected classroom, calendar, paired
helper, and effects checks, including every earlier failing case.

The worksheet follow-up checks the durable controller deadline on ordinary
polls, then uses the full cancellation path when contact expires. The
trusted input holder joins the existing authority lock waiters within its
original deadline and still rechecks authority before input. The control
store and desktop simulation suites passed 31 checks after these changes.
The final isolated backend run passed 81 tests across native access,
canonical reviews, standing routines, briefs, desktop simulation and
computer control.
The client renews a verified controller independently of status reads.
A confirmed authorization refusal hides the prior worksheet immediately.
Losing scope, closing the page, completing handback and confirming cancel
stop the renewal. The Computer section passed 15 frontend checks after that
change.

The resulting standalone package is `C1IM1Med0wf33JpAaZsLp`, with
server SHA-256
`2a4aeb14680aba4c55d3dc0eca45a14e9e33e565af2ea1997a2911e040e6faa4`.
Its production build generated 45 pages and passed TypeScript.

Earlier packaged Windows runs on `bFD_gccchk1B-G7iO58Yn` confirmed a distinct
phone-emulated watch-only session while the laptop held and saved the
worksheet. The mobile audit passed native restart, cleanup recovery, report
withdrawal and cancellation. A single packaged run has yet to finish the
two-context handback and retrieve the original report from the watcher.
On the rebuilt package, the tracked browser audit recorded zero passes out of
two projects. Desktop stored the takeover, then the original receipt lookup
timed out amid owner queue pressure and Windows reported a scratch-file
sharing violation. The product showed **Cleanup required** and blocked owner
input. Mobile timed out while waiting for **Start sandbox run** to become
available. Both fixtures and their processes were reaped.

On the integrated package, S3.1 passed in two independently authenticated
Chromium contexts, with Pixel 7 emulation for the learner. The check reopened
the original suggestion after reload and withheld it from the stale context
after guardian revocation. S3.2 passed in three Chromium contexts, including
a 390 px learner view. The browser exercise verified the private draft, named
audience, old-roster refusal, exact approval, learner return and removal, and
isolation from an unrelated teacher. The preview's guarded preparer needed a
startup retry on the first run. The corrected launcher was used for the pass.

The packaged S6.3 journey staged the exact file copy, showed the uncertain
state after helper loss, and found the original receipt after restart. A browser
reload showed that same receipt. One NTFS copy and one committed effect were
observed. Grant revocation blocked further staging and the outside fixture
remained intact. The Chromium client and helper were separate processes on the
same Windows machine.

The final package repeated S4.1, S4.2, S5.1 and S5.2 after the initial
`H9PXoDltgSucne9AF_1Fb` runs. The managed brief finished after the
initiating laptop context closed. A separate emulated phone reopened the
original partial result and the cited specialist proposal. The specialist
left the source file and directory intact. The feed showed revision 2 once
and hid the source title after revocation. The calendar stayed uncertain
after the provider dropped its response. The independently inspected sandbox
database held one event with the exact operation and receipt recovered in the
client.

## Explicit release decisions

- Institutional age and consent authority, withdrawal and retention policy, and
  reviewed learner-memory corrections need a live G4 policy before enrolling real
  minors. A school must separately authorize its roster, recipients, and fields of
  learner evidence. The classroom fixture exposes the reviewed worksheet.
- A managed provider needs a qualified distinct host, protected enrollment and
  transport, and egress scope. Use a fresh worker generation for each new
  enrollment. Keep the owner master with the owner and deliver only the derived
  key for that generation to the helper.
- Linux release and packaged Linux testing, coordinated restore rehearsal, and
  physical device qualification are open. Local Windows browser emulation and
  independent same-host processes each have their own evidence.

The browser handback fixture opens a fresh level-9 effects evaluation store.
Existing level-8 fixture stores retain their original schema and controls.

## Local preview profiles

The guardian preview seeds the guardian and learner, plus one due Practice
item in General. The classroom preview seeds the teacher's and learner's
course and starts the local worksheet preparer. Both are native account
fixtures. Run the setup command for either from the checkout root with the
qualified Python interpreter.

~~~text
python -m tests.responsibility.study_permission_preview --port 58942
python -m tests.responsibility.classroom_preview --port 58945 --listener-port 58946
~~~

Each prints its disposable login file. The standalone client selects the
fixture by its loopback backend URL. The managed study preview uses a
separate canonical service home and one enrolled local worker.
Use independent browser profiles for different roles or fixtures to keep their
native login cookies separate.
