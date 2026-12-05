# S5.1 read-only course feed

A course owner sees **Course feed** on the course detail page when a provider has offered a feed to that exact native account, workspace and course. **Connect read-only feed** approves the displayed origin. The AVEN background leader checks connected courses during its recovery interval, including while the browser is closed. The learner can check immediately or disconnect. The UI shows the latest successful check and up to 25 current item revisions. The provider can withdraw an item or revoke the feed grant.

## Disposable provider contract

The bounded adapter reads two files in the provisioned directory `<DEEPTUTOR_HOME>/data/system/aven-course-feed/`. A trusted operator controls this directory and its ancestors. Use a disposable home and synthetic native accounts for engineering. The browser accepts no URL, provider path or credential. The adapter leaves both provider files untouched and stores its subscription state in a separate SQLite file. Each explicit permission lifetime must use a fresh grant ID.

Create the synthetic course through the normal Courses page. Set `grant.json` to the exact native IDs from that disposable deployment. The general workspace uses the empty string.

```json
{"owner_id":"u_example","workspace_id":"","course_id":"course_example","source_id":"physics","grant_id":"physics-test-1","origin":"Sandbox physics announcements","state":"active"}
```

Set `events.json` to the feed's initial full history.

```json
{"source_id":"physics","changes":[{"item_id":"lab-2","revision":1,"title":"Bring the graph worksheet to the Friday lab"}]}
```

The provider publishes a new snapshot using atomic file replacement. It appends events in delivery order and retains the checked prefix. An identical redelivery is allowed. New revisions for each item increase. A null title deletes the item. Changing `state` in the grant to `revoked` or `deleted` immediately suppresses all titles on the next read. An unreadable source, altered checked prefix or conflicting revision withholds titles and preserves the last successful cursor. A different origin, source or grant requires a fresh connection. This adapter bounds one provider to 512 changes and 512 KiB. The operator must provision a new grant and source for a replacement feed.

## Evidence

Service checks use a disposable file provider and SQLite. The native HTTP test uses two synthetic accounts, closes the first client, exercises a background check and reopens the same course. An institutional LMS service, actual classes and remote provider credentials require separate owner authorization and provider qualification.
