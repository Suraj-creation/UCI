# services/research

## Overview
Read-only, bounded "primary-source evidence" primitives for scientific research (issue #1629). The package is a single module, `primitives.py`, with no state beyond a process-wide arXiv pacing lock. It fetches arXiv Atom metadata, arXiv PDFs and pinned GitHub repository snapshots, and returns plain dicts. It never executes repository code and never infers experimental reproduction from static inspection (every result is tagged `execution: "not_run"` / `experimental_reproduction: "not_run"`).

Data flow: `deeptutor/tools/research_tools.py` builds a `ResearchClient` (cache under `PathService.get_parse_cache_root()/research`, GitHub token only for admin / non-multi-user callers) and calls `search` / `paper` / `read_paper` / `code` / `literature` / `audit_checks`. Every outbound request goes through `ResearchClient.fetch`, which enforces an HTTPS + host allow-list, an SSRF check via `validate_mcp_url_async(strict=True)`, manual redirect handling and a byte budget.

## Key files
| File | Role |
| --- | --- |
| `primitives.py` | Identifier validators, `ResearchClient`, Atom/PDF parsers, static audit-check comparator, literature pass |
| `__init__.py` | Docstring only ("Read-only scientific research primitives") |

### Complete source ownership

- `deeptutor/services/research/__init__.py`.
- `deeptutor/services/research/primitives.py`.

## Interface
- `[deeptutor/services/research/primitives.py:ResearchError]` - `ValueError` subclass for every user-facing validation / retrieval failure.
- `[deeptutor/services/research/primitives.py:arxiv_id]` - normalises `arxiv:` prefixes and canonical arxiv.org/alphaxiv.org `/abs|/pdf` URLs (no query/fragment/userinfo); regex `_ID` accepts new-style and legacy IDs, optional `vN`.
- `[deeptutor/services/research/primitives.py:repository]` - accepts only `https://github.com/owner/repo` (owner `[A-Za-z0-9_-]{1,39}`, name `[A-Za-z0-9_.-]{1,100}`), returns `(owner, name)`.
- `[deeptutor/services/research/primitives.py:source_path]` - bounded (<=300 chars) relative POSIX path; rejects absolute, `..`, backslashes.
- `[deeptutor/services/research/primitives.py:ResearchClient]` (`__init__(client_factory, cache_root, github_token)`):
  - `fetch(url, *, limit, accept)` - 45 s overall timeout, max 4 hops, redirects followed manually.
  - `search(query, *, limit=6)` - arXiv API relevance search (query <=1000 chars, 1..8 results).
  - `paper(identifier)` - single arXiv metadata record; verifies returned ID (and version if requested).
  - `read_paper(identifier, *, pages, figures)` -> `(paper_dict, png_bytes_list)`; PDF <=32 MiB, must start `%PDF-`; adds `source_sha256`, `evidence_level="primary_pdf"`.
  - `code(url, *, files, ref="HEAD")` - resolves `ref` to an immutable 40-hex commit via GitHub API, reads recursive tree, reads <=8 files (<=128 KiB each, text truncated to 24000 chars).
- `[deeptutor/services/research/primitives.py:parse_feed]` - defusedxml Atom parser, max 8 entries, abstract capped at 12000 chars.
- `[deeptutor/services/research/primitives.py:read_pdf]` - PyMuPDF (`fitz`) extraction: <=500 pages, <=20 pages selected, 4000 chars/page and 36000 total text budget, <=2 rendered PNG pages (<=5 MiB each, scale<=2.0).
- `[deeptutor/services/research/primitives.py:choose_files]` - heuristic selection of up to 6 README/model/train/eval/config files by extension whitelist.
- `[deeptutor/services/research/primitives.py:normalize_quote]`, `[deeptutor/services/research/primitives.py:audit_checks]` - candidate numeric discrepancy detection; <=12 checks; both quotes must appear verbatim (whitespace-normalised) in the paper page and in the cited file.
- `[deeptutor/services/research/primitives.py:literature]` - topic + <=3 follow-up queries, de-duplicated by version-less arXiv ID; returns `comparative_matrix` with `agreement/contention = "requires_full_text_comparison"`.
- Constants: `[deeptutor/services/research/primitives.py:ARXIV_INTERVAL]` = 3.0 s, `_HOSTS` allow-list `{arxiv.org, export.arxiv.org, api.github.com, raw.githubusercontent.com}`.

## Depends on / used by
- Depends on: `deeptutor.services.mcp.network.validate_mcp_url_async`; third-party `httpx`, `defusedxml`, `fitz` (lazy import in `read_pdf`).
- Used by: `deeptutor/tools/research_tools.py` (imports `ResearchClient` and helpers); also `tests/services/research/`.

## Invariants
- Only HTTPS to hosts in `_HOSTS`; no userinfo in URLs; redirects are re-validated on every hop (host check + SSRF check) and capped at 4.
- Download size is always bounded by the `limit` argument; exceeding it raises `ResearchError`, never truncates silently.
- All arXiv API calls are serialised through `_pace_arxiv` so that successive calls are >= `ARXIV_INTERVAL` apart across threads (guarded by `_API_LOCK`).
- GitHub `Authorization` header is attached only when host is `api.github.com` and a token was supplied.
- XML containing `<!DOCTYPE` / `<!ENTITY` is rejected before parsing.
- Repository content is pinned to a commit SHA before any file is read; symlink blobs (mode 120000) are excluded.
- Results never claim reproduction: `execution == "not_run"`, status values for audit are limited to `unverified`, `values_match`, `candidate_discrepancy`, `requires_semantic_review`.
- PDF caches are written complete-or-not-at-all (tempfile in `cache_root`, then `replace` to `<sha256>.pdf`).



### Explicit failure-path evidence

The table records surrounding local branch/exception contexts, not a claim that any single condition alone guarantees failure.

| Local context | Raised failure | Implementation |
| --- | --- | --- |
| `if '://' in value; if parsed.scheme not in {'http', 'https'} or parsed.hostname not in {'arxiv.org', 'www.arxiv.org', 'alphaxiv.org', 'www.alphaxiv.org'} or parsed.username or parsed.password or parsed.query or parsed.fragment` | `ResearchError` — Use an arXiv identifier or canonical arXiv/alphaXiv paper URL. | [deeptutor/services/research/primitives.py:arxiv_id] |
| `if not _ID.fullmatch(value)` | `ResearchError` — Invalid arXiv identifier; versions and legacy archive IDs are supported. | [deeptutor/services/research/primitives.py:arxiv_id] |

## Side Effects
- Network: HTTPS GETs to arxiv.org, export.arxiv.org, api.github.com, raw.githubusercontent.com (plus DNS resolution via `validate_mcp_url_async`).
- Disk: when `cache_root` is set, writes `<cache_root>/<sha256>.pdf` (creates directory).
- Process-global mutable state: `_NEXT_API` (pacing clock) under `_API_LOCK`.
- CPU: PDF parse via `asyncio.to_thread(read_pdf, ...)`.
- Env/settings: none read directly (token injected by caller).

## Verification

- Source selectors/ownership and target existence were checked statically; no application imports or tests were run.
- Run: `pytest tests/services/research`
