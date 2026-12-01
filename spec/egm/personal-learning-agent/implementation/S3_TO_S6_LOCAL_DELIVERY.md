# AVEN local delivery for S3.1–S6.3

The December 1 work uses disposable identities, sources, providers, and
directories. The owner selected synthetic G4 policy and kept distinct-worker
and isolated-desktop qualification pending. The product default requires
explicit configuration for all nine slices.

## What a person can try

| Slice | Product route and operation | Scope of the local implementation |
| --- | --- | --- |
| S3.1 | In **Settings → Guardian**, select the demo learner and propose one private Practice check. In the learner's **Settings → Learner profile**, accept, check, reopen, pause, or stop. The guardian can shorten or revoke the permission. | The guardian sees permission and check time. The item remains private to the learner. Current native login, exact guardian relationship, synthetic consent, and learner choice all fence admission and read. [Fixture and verified cuts](S3_1_GUARDIAN_PRACTICE.md) |
| S3.2 | In the teacher's **Courses** page, save the synthetic worksheet, review that revision, inspect the named class and recipients, and open the separate send approval in **Responsibilities**. The learner reopens the shared worksheet from their **Courses** page. | The internal provider requires the active teacher course, current roster revision, and unexpired consent. Old reviews, removed learners, and unrelated teachers are refused. An expired unposted review can be renewed against the current audience. Operational fields in the worksheet stay limited to its title, body, revision and reviewed audience. [Classroom preview](S3_2_SYNTHETIC_CLASSROOM.md) |
| S4.1 | From a due **Practice** item, select **Prepare a study brief** and the enrolled worker. Save the requested focus. Close the original client and reopen the same result in **Inbox → Results** from another session. | The local and independent Windows worker use the same bounded extractive adapter and original brief records. It checks citations and leaves the requested focus marked for learner review, giving a partial result. The owner pins enrollment, stage, lease, source version, and artifact identity. Worker loss can leave a resumable checkpoint. A distinct qualified host and a live provider require separate evidence. |
| S4.2 | In the named workspace's **Inbox → Results**, select **Course file proposal**. Preview the allowed file and its revision, start the specialist, and open the cited proposal. | One ordinary top-level text or Markdown file, one cited excerpt, and one proposed location. The specialist runs separately and proposes no file action. File replacement or withdrawal removes the result from the authorized projection. |
| S5.1 | In **Courses**, open the granted synthetic course and connect its **Course feed**. Its panel shows the source, revision, and time of the last successful check. | A local read-only provider supplies a bounded snapshot. The service persists a cursor, deduplicates replays, catches up after restart, hides a revoked source, and keeps transient failures visibly stale. [Feed setup](S5_1_COURSE_FEED.md) |
| S5.2 | On a test responsibility, choose the sandbox study calendar. Set the title and UTC interval, prepare the action, review its destination and operation identity, and approve. **Check original outcome** reconciles a lost reply. | An independently launched loopback provider owns the test calendar records. Its fault cut commits once and drops the response. AVEN looks up the original operation without sending the approved body again. [Calendar sandbox setup](S5_2_SANDBOX_CALENDAR.md) |
| S6.1 | In **Responsibilities → Computer**, start the sealed worksheet. A second native session can watch. One controller can take over, save the form and explicitly hand control back. Reopen the same report after completion. | The Windows AppContainer fixture has exclusive semantic form control, contact expiry, stop and cleanup. Live remote navigation, private external sign-in, and physical-device acceptance remain pending. |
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
python scripts/verify_responsibility_slice.py --phase n8-handoff-browser --packaged-runtime web/.next-aven-final-work/standalone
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

The integrated Windows package is `bFD_gccchk1B-G7iO58Yn`. Its standalone server
SHA-256 is `eec2957ae8ca784f469854911cd7f01405ea598bd068e14d0c549b4259f271d7`.
The production build and its TypeScript pass completed. Python and frontend
architecture checks, API contract checks, and translation audit passed.
The focused Vitest run passed 93 tests across 11 suites.

The combined backend run during the first webpack build recorded 359 passes,
6 skips, 13 failures and one fixture error. The affected tests reported
storage, queue, or transaction deadlines, including on existing effects paths.
A serial run after the build passed all 49 selected classroom, calendar, paired
helper, and effects checks, including every earlier failing case.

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
