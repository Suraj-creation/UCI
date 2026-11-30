# Keep private review evidence inert in downloads

Capability G11, Slice 03. This slice protects the private Markdown download at the existing study-review result route. The [programme design](DESIGN.md#03--g11--treat-source-material-as-evidence) also covers provider requests and other content surfaces. Those broader paths remain **Pending**.

## User flow and acceptance

On desktop, tablet or phone, the learner opens the same authorized review revision, reads its recap and citations, and chooses the existing Markdown download. The learner can identify the revision, read the practice questions and answers, and copy the exact quoted text. A revoked reader receives the existing unavailable response. The file keeps the review structure and shows the source material as text, including Markdown-looking syntax copied from a lesson.

Downloading a review must never turn a saved quote or generated recap into a live image, link, HTML element or document section. Test the actual download endpoint with a synthetic review. In a Markdown renderer, verify that saved text remains text at desktop, tablet, and phone-sized widths and that rendering it requests no resources.

## Architecture

The study-review service owns admission, the accepted scope, source rechecks and the authorized projection. The existing router serves only the result from that projection for the requested revision. Keep the access gates and attachment filename at that boundary.

The web view already displays review text through React and builds its source links from scoped application routes. The Markdown endpoint currently inserts the title, model fields and source quotes directly into Markdown. This gives saved text control over a second renderer outside AVEN, even when the text passed all citation checks.

Use trusted section headings and place all variable text inside literal blocks. Choose each line of delimiting tildes one character longer than any run of tildes in that block, with a minimum of three. This preserves literal text and handles both ordinary prose and pre-existing fenced snippets. A punctuation-escaping approach could keep ordinary paragraph styling, but auto-linking differs between Markdown readers. Literal blocks also preserve copied source text without relying on the reader's HTML sanitizer.

## Implementation and verification

1. Start with a failing HTTP download test in `tests/responsibility/test_study_review_execution.py`. Cover real ledger output, a quote from the accepted source, a tilde run, a visible review revision, and withdrawn or foreign access.
2. Format only the authorized projection in `deeptutor/api/routers/study_reviews.py`. Use constant headings, typed revision and citation numbers, and literal blocks for the title, recap, example, questions, answers and citations.
3. Run the review execution and source tests. Check the normal result and download at the HTTP boundary. Render the exported document with the installed GFM Markdown renderer in separate browser viewports. Verify text, section hierarchy, and absence of live links, images and HTML from the supplied content.
4. Record the exact proof in the programme plan. Extend G11 to other source and action paths with their own contracts and evidence.

## Verified scope

**✓ Done** for the authorized private study-review Markdown attachment. The
review execution and source suites passed 28 tests. The download regression
exercised a stored revision with exact cited text, literal Markdown syntax and
a pre-existing fence, then confirmed foreign and withdrawn reads returned 404.

The returned HTTP attachment was parsed as GitHub-flavored Markdown and rendered
in Chromium at 1440, 820 and 360 px. All three layouts kept the fixed headings
and exact quote text and created zero links, images, HTML elements from the
supplied content or outbound requests. The browser check used a local renderer
with wrapping enabled.

The same checks passed on Linux on 2026-11-23, on Ubuntu 24.04.5 LTS, kernel
6.18.44, CPython 3.13.18 and SQLite 3.53.1. The source and execution suites
passed 33 tests with a fresh `DEEPTUTOR_HOME`. A one-time manual renderer check
also ran. It cannot be reproduced from the repository, because its script was
temporary and is not committed. Its 799-byte attachment came from the synthetic
download regression fixture. It was rendered with `react-markdown` 10.1.0 and
`remark-gfm` 4.0.1 in Chrome for Testing 153.0.8010.12. At 1440, 820 and 360 px,
each of two runs found the 10 fixed headings, 9 literal blocks, zero links, zero
images, zero supplied HTML elements, zero requests and no horizontal overflow.
The same file without its fences produced two links. Chrome for Testing
153.0.8010.12 stood in for Playwright 1.57.0's pinned Chromium 143 (build 1200).
Qualification on the pinned build remains **Pending**. Broader provider and
research boundaries, Firefox and WebKit, physical devices, OS-level isolation
and power loss remain **Pending**.
