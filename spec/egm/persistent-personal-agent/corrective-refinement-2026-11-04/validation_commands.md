# Actual local documentation validation

Run from `C:/Users/Govin/Desktop/deeptutor/DeepTutor-work`:

```powershell
python -X utf8 C:\Users\Govin\AppData\Local\Temp\uci-step3-corrective-x1ysvtd6\validate_documents.py
```

This standard-library scratch checker reads documents/Git metadata only and writes the new evidence reports. Its prerequisite `baseline.json` and seven before-byte snapshots were captured outside the repository before edits. No application imports, tests, build or runtime calls occur. Exact Git commands, exit codes and outputs are in [validation.json](validation.json); frozen and before/after hashes are in the accompanying reports.

The source below is documentation of the actual scratch checker, not an application implementation.

```python
from pathlib import Path
import datetime, hashlib, html, json, re, subprocess, sys, urllib.parse, zipfile

scratch = Path(__file__).parent
base = json.loads((scratch / "baseline.json").read_text(encoding="utf-8"))
root, packet = Path(base["root"]), Path(base["packet"])
out = packet / "corrective-refinement-2026-11-04"
sha = lambda b: hashlib.sha256(b).hexdigest()


def dump(p, obj):
    p.write_text(json.dumps(obj, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


commands, checks = [], []


def command(args, cwd=root):
    p = subprocess.run(args, cwd=cwd, capture_output=True, text=True, encoding="utf-8")
    commands.append(
        {
            "argv": args,
            "cwd": str(cwd),
            "exit_code": p.returncode,
            "stdout": p.stdout,
            "stderr": p.stderr,
        }
    )
    return p


def check(name, ok, detail):
    checks.append({"check": name, "result": "pass" if ok else "FAIL", "detail": detail})


def section(data, heading):
    marker = heading.encode() + b"\n"
    start = data.index(marker)
    depth = len(heading) - len(heading.lstrip("#"))
    nxt = re.search(rb"^#{1," + str(depth).encode() + rb"} ", data[start + len(marker) :], re.M)
    return data[start : start + len(marker) + nxt.start()] if nxt else data[start:]


head = command(["git", "rev-parse", "HEAD"]).stdout.strip()
branch = command(["git", "branch", "--show-current"]).stdout.strip()
cached = command(["git", "diff", "--cached", "--name-only"]).stdout.strip()
changed = command(["git", "diff", "--name-only"]).stdout.splitlines()
whitespace = command(["git", "diff", "--check"])
refs = command(
    ["git", "for-each-ref", "--format=%(refname) %(objectname)", "refs/heads/"]
).stdout.strip()
worktrees = command(["git", "worktree", "list", "--porcelain"]).stdout.strip()
status = command(["git", "status", "--short", "--branch"]).stdout
untracked = command(["git", "ls-files", "--others", "--exclude-standard"]).stdout.splitlines()
check(
    "same work branch and HEAD; no commit/history rewrite",
    head == base["head"] and branch == base["branch"],
    {"head": head, "branch": branch},
)
check(
    "staged work unchanged",
    not cached and not base["index_diff"],
    "No staged changes before or after; nothing staged by this pass.",
)
check(
    "only seven authorized existing documentation files changed",
    set(changed) == set(base["allowed"]),
    changed,
)
check("tracked whitespace", whitespace.returncode == 0, whitespace.stdout + whitespace.stderr)
check("local branch heads preserved", refs == base["refs"], refs)
check("worktree inventory preserved", worktrees == base["worktrees"], worktrees)
prefix = out.relative_to(root).as_posix() + "/"
old_untracked = [line[3:] for line in base["status"].splitlines() if line.startswith("?? ")]
check(
    "untracked scope preserved",
    all(p in untracked for p in old_untracked)
    and all(p in old_untracked or p.startswith(prefix) for p in untracked),
    untracked,
)

protected = {p: h for p, h in base["existing_spec_sha256"].items() if p not in base["allowed"]}
bad = [
    p for p, h in protected.items() if not (root / p).is_file() or sha((root / p).read_bytes()) != h
]
check(
    "all protected existing spec files byte-identical",
    not bad,
    {"files": len(protected), "changed_or_missing": bad},
)
preserved = []
for n in [
    "u2_workload_decision.md",
    "source_study.md",
    "refinement_review.md",
    "validation.json",
    "evidence_manifest.json",
    "owner_alignment.md",
]:
    rel = (packet / n).relative_to(root).as_posix()
    preserved.append(
        {
            "path": rel,
            "before_sha256": protected[rel],
            "after_sha256": sha((root / rel).read_bytes()),
            "byte_identical": protected[rel] == sha((root / rel).read_bytes()),
        }
    )
for n in ["u2_workload_decision.md", "source_study.md"]:
    rel = (packet / n).relative_to(root).as_posix()
    original = subprocess.check_output(["git", "show", base["head"] + ":" + rel], cwd=root)
    current = (root / rel).read_bytes()
    check(
        "direct repository-byte comparison: " + n,
        original == current,
        {"bytes": len(current), "sha256": sha(current)},
    )
    next(x for x in preserved if x["path"] == rel)["direct_git_blob_byte_equality"] = (
        original == current
    )
for p, h in base["frozen_original_sha256"].items():
    check("original frozen input preserved: " + Path(p).name, sha(Path(p).read_bytes()) == h, h)
prov = json.loads((out / "provenance.json").read_text(encoding="utf-8"))
with zipfile.ZipFile(out / "frozen_review_inputs.zip") as z:
    archive_ok = len(z.namelist()) == 13 and all(
        z.read(x["member"]) == Path(x["original_path"]).read_bytes()
        and sha(z.read(x["member"])) == x["sha256"]
        for x in prov["archive_members"]
    )
check(
    "exact original frozen/archive bytes",
    archive_ok,
    "13 members: original manifest, criteria, nine candidates and two outputs; no reconstructed records.",
)
approved = command(
    [
        "git",
        "show",
        "5f8616af0faa0cd411be270742f2790b50ab01e6:spec/egm/persistent-personal-agent/concepts_brief.md",
    ]
)
check(
    "prior owner-approved brief still retained in Git",
    sha(approved.stdout.encode("utf-8")) == base["approved_brief_sha256"],
    base["approved_brief_sha256"],
)

before = {n: (scratch / "before" / n).read_bytes() for n in [Path(p).name for p in base["allowed"]]}
now = {n: (packet / n).read_bytes() for n in before}
preserved_sections = []
for n, headings in {
    "concepts_brief.md": [
        "## Overview",
        "### What the existing product supplies",
        "### The user journey",
        "### Concepts with separate lifetimes",
        "### Persistence, recovery and availability",
        "### Capability-based execution and specialist autonomy",
        "### Governed proactive intelligence",
        "## Goals vs. Non-Goals",
    ],
    "execution_and_security.md": [
        "## Effects and exact-action approval",
        "## Budget and bounded delegation",
        "## Capability-based execution selection",
        "## Evidence, artifacts and delivery",
        "## Identity, computer and memory boundaries",
        "## Proactive admission, occurrences and attention",
        "## Persistence, recovery and execution-host availability",
        "## Regression and rollout requirements",
    ],
    "acceptance_plan.md": [
        "## A: research and verified delivery",
        "## C: actual isolated computer and human control",
        "## D: exact-action approval",
        "## E: proactive work and notification policy",
        "## F: non-admin cross-user denial",
        "## G: authenticated continuity across interfaces",
        "## Classification of results",
    ],
    "working_hypothesis.md": ["## Counterarguments to test"],
}.items():
    for heading in headings:
        a, b = section(before[n], heading), section(now[n], heading)
        preserved_sections.append(
            {
                "file": n,
                "heading": heading,
                "before_sha256": sha(a),
                "after_sha256": sha(b),
                "byte_identical": a == b,
            }
        )
check(
    "unaffected approved sections exact bytes",
    all(x["byte_identical"] for x in preserved_sections),
    preserved_sections,
)
check(
    "historical workflow narrative retained verbatim",
    now["workflow_state.md"].endswith(before["workflow_state.md"].split(b"\n\n", 1)[1]),
    "Current corrective notice added before original narrative.",
)
check(
    "original traceability and GF dispositions retained verbatim",
    now["requirements_traceability.md"].startswith(
        before["requirements_traceability.md"].rstrip(b"\n")
    ),
    "Only current LR mapping appended; original capability/REF/pillar/GF rows unchanged.",
)
check(
    "existing LF line endings preserved",
    all(b"\r\n" not in now[n] and b"\r\n" not in before[n] for n in now),
    "No line-ending normalization of protected files or unchanged sections.",
)

brief, security, acceptance, trace = [
    now[n].decode("utf-8")
    for n in [
        "concepts_brief.md",
        "execution_and_security.md",
        "acceptance_plan.md",
        "requirements_traceability.md",
    ]
]
states = re.findall(r"^\| `([^`]+)` \|", brief, re.M)
expected = [
    "proposed",
    "accepted",
    "planning",
    "running",
    "waiting",
    "paused",
    "completed",
    "partially_completed",
    "failed",
    "cancelled",
]
check("ten parent states unchanged", states == expected, states)
meaning = (
    "authorized assignment execution is outstanding within the current responsibility revision"
)
check(
    "stable running meaning in lifecycle/assurance/details",
    brief.lower().count(meaning) == 2
    and meaning in security
    and "current authorized execution attempt" not in brief + security + acceptance,
    "Text consistency check; not a runtime state-machine proof.",
)
for ident, text in [("CAP", trace), ("GF", trace)]:
    expected_ids = {f"{ident}-{i:02}" for i in range(1, 11 if ident == "CAP" else 13)}
    found = set(re.findall(r"\b" + ident + r"-\d{2}\b", text))
    check(ident + " obligations retained", expected_ids <= found, sorted(expected_ids))
u2 = (packet / "u2_workload_decision.md").read_text(encoding="utf-8")
local_ids = set(re.findall(r"LOCAL-W\d{2}", u2))
check(
    "all twenty LOCAL-W obligations retained",
    {f"LOCAL-W{i:02}" for i in range(1, 21)} <= local_ids,
    "U2 exact bytes separately verified; no check status promoted.",
)
check(
    "all A-G and four B-LR subcases specified",
    all(f"## {c}:" in acceptance for c in "ABCDEFG")
    and all(f"### B-LR{i:02}:" in acceptance for i in range(1, 5)),
    "All scenarios remain specified, not executed.",
)
check(
    "focused author contract checklist represented",
    all(
        s in brief + security + acceptance
        for s in [
            "parent remains `paused`",
            "different action identity",
            "unchanged provider effect count",
            "recovery reserve",
            "original action",
            "retention window",
            "observation freshness",
        ]
    ),
    "Presence check plus recorded author self-review; does not establish enforcement feasibility.",
)

# Record the exact checker as Markdown documentation, not an application code file.
source = Path(__file__).read_text(encoding="utf-8")
commands_text = "# Actual local documentation validation\n\n"
commands_text += "Run from `C:/Users/Govin/Desktop/deeptutor/DeepTutor-work`:\n\n"
commands_text += "```powershell\npython -X utf8 " + str(Path(__file__)) + "\n```\n\n"
commands_text += "This standard-library scratch checker reads documents/Git metadata only and writes the new evidence reports. Its prerequisite `baseline.json` and seven before-byte snapshots were captured outside the repository before edits. No application imports, tests, build or runtime calls occur. Exact Git commands, exit codes and outputs are in [validation.json](validation.json); frozen and before/after hashes are in the accompanying reports.\n\n"
commands_text += (
    "The source below is documentation of the actual scratch checker, not an application implementation.\n\n```python\n"
    + source
    + "\n```\n"
)
(out / "validation_commands.md").write_text(commands_text, encoding="utf-8")

docs = [root / p for p in base["allowed"]] + list(out.glob("*.md"))
link_errors, format_errors, checked_links, skipped_external = [], [], 0, 0


def visible(text):
    return re.sub(r"^(```|~~~)[^\n]*\n.*?^\1[^\n]*(?:\n|$)", "", text, flags=re.M | re.S)


def anchors(path):
    counts, result = {}, set()
    for heading in re.findall(
        r"^#{1,6}\s+(.+?)\s*#*\s*$", visible(path.read_text(encoding="utf-8")), re.M
    ):
        s = html.unescape(re.sub(r"<[^>]+>", "", heading)).lower()
        s = re.sub(r"[^\w -]", "", s).replace(" ", "-")
        count = counts.get(s, 0)
        counts[s] = count + 1
        result.add(s if count == 0 else f"{s}-{count}")
    return result


for p in docs:
    text = p.read_text(encoding="utf-8")
    content = visible(text)
    if sum(bool(re.match(r"^```", l)) for l in text.splitlines()) % 2:
        format_errors.append({"file": str(p.relative_to(root)), "error": "unpaired fenced block"})
    for i, line in enumerate(content.splitlines(), 1):
        if line.rstrip() != line or "\t" in line:
            format_errors.append(
                {"file": str(p.relative_to(root)), "line": i, "error": "trailing whitespace or tab"}
            )
    table = None
    for line in content.splitlines() + [""]:
        if line.startswith("|"):
            cols = len(re.split(r"(?<!\\)\|", line))
            if table is None:
                table = cols
            elif table != cols:
                format_errors.append(
                    {"file": str(p.relative_to(root)), "error": "inconsistent table column count"}
                )
        else:
            table = None
    for target in re.findall(r"\[[^\]\n]+\]\(([^)\n]+)\)", content):
        target = target.strip("<>")
        if re.match(r"^(https?://|mailto:|plugin:)", target):
            skipped_external += 1
            continue
        pathpart, _, anchor = urllib.parse.unquote(target).partition("#")
        dest = p.parent / pathpart if pathpart else p
        checked_links += 1
        if not dest.is_file() or anchor and (dest.suffix != ".md" or anchor not in anchors(dest)):
            link_errors.append({"file": str(p.relative_to(root)), "target": target})
check(
    "local links and anchors in all changed/current report Markdown",
    not link_errors,
    {
        "documents": len(docs),
        "local_links_checked": checked_links,
        "errors": link_errors,
        "external_urls_not_fetched": skipped_external,
    },
)
check("Markdown formatting", not format_errors, {"documents": len(docs), "errors": format_errors})

other = base.get("other_checkout_validation_baseline")
other_after = None
if other:
    cwd = Path(other["path"])
    oh = command(["git", "rev-parse", "HEAD"], cwd).stdout.strip()
    ob = command(["git", "branch", "--show-current"], cwd).stdout.strip()
    ip = Path(command(["git", "rev-parse", "--git-path", "index"], cwd).stdout.strip())
    ip = ip if ip.is_absolute() else cwd / ip
    os = command(["git", "status", "--porcelain=v1", "-uall"], cwd).stdout.strip()
    other_after = {
        "head": oh,
        "branch": ob,
        "index_sha256": sha(ip.read_bytes()),
        "status_sha256": sha(os.encode()),
    }
    check(
        "separate checkout unchanged during validation window",
        all(other_after[k] == other[k] for k in other_after),
        {
            "before": other,
            "after": other_after,
            "limitation": "Index/status baseline captured after active-document edits; no claim of full task-start byte snapshot. No write command targets this checkout.",
        },
    )

dump(
    out / "preservation.json",
    {
        "baseline_head": base["head"],
        "current_head": head,
        "branch": branch,
        "existing_spec_files_checked": len(base["existing_spec_sha256"]),
        "protected_existing_spec_files": len(protected),
        "protected_file_sha256": protected,
        "protected_changes": bad,
        "important_exact_files": preserved,
        "unaffected_sections": preserved_sections,
        "other_checkout_observation": other_after,
        "original_frozen_inputs_sha256": base["frozen_original_sha256"],
        "scope": "Tracked diff restricted to seven Markdown documents; protected spec files include all prior reports, raw reviews, drafting/owner records, formal design, and four untracked recovery files. No application code, index, branch or history mutation.",
    },
)
errors = [x for x in checks if x["result"] != "pass"]
dump(
    out / "validation.json",
    {
        "date": datetime.datetime.now().astimezone().isoformat(),
        "kind": "local documentation validation and focused author self-review only",
        "command": ["python", "-X", "utf8", str(Path(__file__))],
        "checker_sha256": sha(source.encode()),
        "baseline_capture": str(scratch / "baseline.json"),
        "results": checks,
        "actual_git_commands": commands,
        "errors": errors,
        "result": "pass" if not errors else "FAIL",
        "prior_validation_attempts": json.loads(
            (scratch / "validation_attempts.json").read_text(encoding="utf-8")
        )
        if (scratch / "validation_attempts.json").exists()
        else [],
        "exceptions": [
            "An initial PowerShell rg wildcard path decisions/*.md failed with OS error 123; retried using pathlib and actual file reads. No evidence conclusion relied on the failed call.",
            "Some combined read/search displays were truncated. Relevant current/frozen inputs and owner contract portions were read in bounded follow-ups; hashes were computed directly from bytes. Broad search also included historical records; their old statements are not treated as active contracts.",
            "No independent reviewer was used under the explicit no-subagent boundary; author self-review is not independent or Goldfish review.",
            "No network research, external-link fetching, application imports/tests/builds, runtime experiments, deployment or provider effects were performed.",
            "The approved formal design and historical record bodies remain unchanged; later authorized formal work must reconcile corrected paused-revision wording after owner alignment.",
            "Application preservation uses unchanged HEAD/index and the exact tracked-diff scope, not execution of application tests or a fresh runtime qualification.",
            "No commit or staging was performed. The candidate and new evidence remain local worktree changes awaiting owner alignment.",
        ],
        "acceptance_status": "A-G, LOCAL-W01 through LOCAL-W20 and historical GF-01 through GF-12 not passed or closed by this task; existing statuses retained.",
        "next_gate": "Explicit owner alignment on corrected concepts_brief.md; stop before Step 4 or any later stage.",
    },
)
summed = sorted(p for p in out.iterdir() if p.is_file() and p.name != "SHA256SUMS")
(out / "SHA256SUMS").write_text(
    "".join(f"{sha(p.read_bytes())}  {p.name}\n" for p in summed), encoding="utf-8"
)
print(
    json.dumps(
        {
            "result": "pass" if not errors else "FAIL",
            "checks": len(checks),
            "failures": errors,
            "protected_files": len(protected),
            "links_checked": checked_links,
            "report_checksum_entries": len(summed),
        },
        indent=2,
        ensure_ascii=False,
    )
)
sys.exit(1 if errors else 0)
```
