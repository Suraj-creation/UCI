# S3.2 synthetic classroom worksheet

The teacher opens **Algebra preview** in Courses, saves a private worksheet and marks its exact revision as reviewed. The course then shows the named class, roster revision and the names in the proposed audience. **Prepare class approval** creates the canonical responsibility and intent. **Open exact share approval** opens Responsibilities, where the teacher can confirm the same worksheet and audience. A learner with a current assignment and unexpired synthetic consent can open the worksheet from their course after the internal receiver confirms the share.

| Acceptance case | Expected result |
| --- | --- |
| Save a draft and mark its exact revision reviewed | Learners see no draft or review. |
| Stage and separately approve the share | The effects owner records the exact approval and the internal classroom receiver publishes one worksheet revision in a single transaction. |
| Change the draft or roster before approval | The previous approval cannot publish. The course shows the current draft and a new review is required. |
| Remove a learner or expire consent | The previous class share is unavailable. The class has to review its new roster before sharing again. |
| Reopen after restart or repeat the approval | The existing artifact, canonical work and original receipt keep their identities. |
| Switch class, workspace, teacher or account role | The worksheet is unavailable. |
| Submit learner evidence with a worksheet command | The route refuses extra fields. The fixture publishes worksheet content and the approved class audience. |

## Disposable preview

Run the preview command in the project's test environment.

~~~powershell
python -m tests.responsibility.classroom_preview --port 8001 --listener-port 8011
~~~

It serves ordinary AVEN, starts the bounded local preparer and prints the path to the fixture's disposable login file and course IDs. Point the packaged web app at that backend. Sign in as Alice to draft and approve. Sign in as Bob in an independent browser context to read the shared worksheet.

The synthetic classroom is off without the qualified effects configuration and the fixture roster. It uses one class, one assigned teacher, one worksheet and an internal receiver. Institution-managed assignments, a real authoritative consent source and an approved learner-evidence projection remain requirements for enabling G4 with actual schools. The fixture exposes no learner evidence fields. Packaged browser, physical-device and coordinated-restore qualification remain separate checks.
