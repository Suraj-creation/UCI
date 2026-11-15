import { expect, test, type Page, type Route } from "@playwright/test";

// The institutional development server can compile a new route on the first visit.
test.setTimeout(90_000);

const body = {
  organization: { display_name: "नई दिशा संस्थान", category: "training_provider" },
  programme: { existing_key: "", title: "Digital finance", key: "", sessions: [{ title: "Payments", key: "", activity: "concept" }] },
  cohort: { label: "November cohort", key: "", starts_on: "2026-11-20", ends_on: "2026-12-20" },
  facts: { age_policy: "adult_only", content_rights_attested_by: "Alex Owner" },
};
const changes = [{ kind: "organization", key: "school", action: "update" }, { kind: "run", key: "cohort-d1", action: "create" }];
type LaunchFixture = { missingFacts?: string[]; localDemo?: boolean; tutorReady?: boolean; canApprove?: boolean; activateFails?: boolean };

async function backend(page: Page, options: { submitted?: boolean; writable?: boolean; conflict?: boolean; existingProgramme?: boolean; releaseStatus?: "approved" | "applied" | "degraded" | "complete"; completionMetadata?: boolean; metadataGate?: Promise<void>; metadataFailureOnce?: boolean; rosterColumns?: Record<string, string>; emptySummary?: boolean; launch?: LaunchFixture; applyAllowed?: boolean } = {}) {
  const calls: { path: string; method: string; body: unknown }[] = [];
  let saved = { id: "d1", revision: 1, status: options.submitted ? "submitted" : "draft", release_id: options.submitted ? "r1" : null as string | null, updated_at: "2026-11-14T10:00:00Z", body };
  let status = options.releaseStatus ?? (options.submitted ? "approved" : "pending_approval");
  let metadataRequests = 0;
  let runStatus = options.launch ? "draft" : "active";
  let tutorReady = options.launch?.tutorReady ?? !options.launch;
  let quotas: { learner_daily_tokens: number; org_monthly_cost: number; concurrent_turns: number } | null = tutorReady ? { learner_daily_tokens: 10000, org_monthly_cost: 10, concurrent_turns: 1 } : null;
  const facts = new Map<string, unknown>([
    ["age_policy", "adult_only"], ["content_rights_attested_by", "Fixture owner"],
    ["roster_source", "Direct institutional enrollment"], ["success_criteria", "Fixture learning outcomes"],
    ["contract_signed", "Synthetic fixture agreement reference"], ["llm_routes_approved", tutorReady ? { approved: true } : null],
  ]);
  for (const key of options.launch?.missingFacts ?? []) facts.set(key, null);
  const missingFacts = () => [...facts].filter(([, value]) => value == null).map(([key]) => key);
  const json = (route: Route, value: unknown, code = 200) => route.fulfill({ status: code, contentType: "application/json", body: JSON.stringify(value) });
  const host = new URL(test.info().project.use.baseURL ?? "http://localhost:3000").hostname;
  await page.context().addCookies([{ name: "aven_at", value: "test", domain: host, path: "/" }]);
  await page.route("**/api/**", async (route) => {
    const request = route.request();
    const path = new URL(request.url()).pathname;
    const payload = request.headers()["content-type"]?.includes("application/json") && request.postData() ? request.postDataJSON() : request.postData();
    calls.push({ path, method: request.method(), body: payload });
    if (path === "/api/auth/status") return json(route, { error: { code: "not_found" } }, 404);
    if (path === "/api/inst/me") return json(route, {
      person: { id: "p", email: "owner@example.org", display_name: "Alex", email_verified: true },
      memberships: [{ id: "m", role_key: "owner", status: "active" }], contexts: [],
      permissions: { m: ["dashboard.read", "programme.read", "config.read", "config.approve", "people.import", ...(options.applyAllowed === false ? [] : ["config.apply"]), ...(options.writable === false ? [] : ["config.write"])] },
    });
    if (path === "/api/inst/studio/tutor") return json(route, {
      model_label: "Azure institution tutor", local_demo_supported: options.launch?.localDemo !== false,
      configured: true, approved: tutorReady, tutor_ready: tutorReady,
      can_approve: options.launch?.canApprove ?? true,
      missing_requirements: tutorReady ? [] : ["owner_approval"],
      limitations: options.launch?.localDemo === false ? [] : ["Local demo reference pricing only."], quotas,
    });
    if (path === "/api/inst/studio/tutor/approve-demo" || path === "/api/inst/studio/tutor/approve") {
      tutorReady = true; quotas = payload.quotas; facts.set("llm_routes_approved", { approved: true });
      return json(route, { status: "approved" });
    }
    if (path === "/api/inst/runs/cohort-d1/readiness") return json(route, { status: runStatus, missing_facts: missingFacts(), tutor_ready: tutorReady, can_activate: runStatus === "draft" && missingFacts().length === 0 && tutorReady, mode: options.launch?.localDemo === false ? "deployment" : "local_demo" });
    if (path === "/api/inst/runs/cohort-d1/summary") return json(route, { key: "cohort-d1", label: "November cohort", status: runStatus, learners_active: 0, learners_invited: 0, undeliverable: 0, instructors: 0, submissions_week: 0, feedback_pending: 0, evidence_week: 0 });
    if (path === "/api/inst/runs/cohort-d1/activate") {
      if (options.launch?.activateFails || missingFacts().length || !tutorReady) return json(route, { error: { code: "readiness.missing", message: "Launch requirements changed. Review readiness again." } }, 409);
      runStatus = "active"; return json(route, { status: runStatus });
    }
    if (path === "/api/inst/studio") {
      const refresh = options.completionMetadata && status === "complete";
      if (refresh) {
        metadataRequests++;
        await options.metadataGate;
        if (options.metadataFailureOnce && metadataRequests === 1) return json(route, { error: { code: "unavailable", message: "Could not refresh institution." } }, 503);
      }
      return json(route, {
        organization: { key: "school", display_name: refresh ? "Server-confirmed institution" : "School", category: "training_provider" },
        programmes: [{ key: "published", title: "Published programme", published_version: 1 }, ...(refresh ? [{ key: "server-programme", title: "Published finance curriculum", published_version: 1 }] : [])],
        drafts: options.submitted ? [saved] : [],
        ...(options.rosterColumns ? { roster_columns: options.rosterColumns } : {}),
      });
    }
    if (path === "/api/inst/studio/drafts") { saved = { ...saved, body: payload.body }; return json(route, saved); }
    if (path === "/api/inst/studio/drafts/d1") {
      if (request.method() === "PUT") saved = { ...saved, body: payload.body, revision: saved.revision + 1 };
      return json(route, saved);
    }
    if (path.endsWith("/preview")) return json(route, { draft_id: "d1", revision: saved.revision, plan_hash: "hash", changes, impact: { runs_affected: 0, enrollments_affected: 0, evidence_rows_on_removed_nodes: 0 }, provisioning_items: [], template: "professional-programme@1.1.0" });
    if (path.endsWith("/submit")) {
      if (options.conflict) return json(route, { error: { code: "studio.stale", message: "The preview is stale." } }, 409);
      saved = { ...saved, status: "submitted", release_id: "r1" }; return json(route, { release_id: "r1", status });
    }
    if (path === "/api/inst/releases/r1/approve") { status = "approved"; return json(route, { status }); }
    if (path === "/api/inst/releases/r1/apply") { status = "complete"; return json(route, { status }); }
    if (path === "/api/inst/releases/r1/resume") { status = "complete"; return json(route, { status }); }
    if (path === "/api/inst/releases/r1") return json(route, { id: "r1", status, template: "professional-programme@1.1.0", created_at: "2026-11-14T10:00:00Z", ...(options.existingProgramme ? { configuration_summary: {
      organization_name: "नई दिशा संस्थान", programme_title: "Published programme", programme_key: "published", cohort_label: "November cohort", starts_on: "2026-11-20", ends_on: "2026-12-20", sessions: [{ key: "s1", title: "Published session" }],
    } } : options.emptySummary ? { configuration_summary: {} } : {}), configuration: { operations: [
      { op: "set_org_profile", display_name: "नई दिशा संस्थान" },
      { op: "create_definition", title: "Digital finance" },
      { op: "add_node", title: "Payments", node_label: "session" },
      { op: "create_run", display_label: "November cohort", starts_on: "2026-11-20", ends_on: "2026-12-20" },
    ] }, plan: { changes, impact: {}, provisioning_items: [], plan_hash: "hash" } });
    if (path === "/api/inst/facts") {
      if (request.method() === "POST") { facts.set(payload.fact_key, payload.value); return route.fulfill({ status: 204 }); }
      return json(route, [...facts].map(([fact_key, value]) => ({ fact_key, value, gate: ["age_policy", "content_rights_attested_by"].includes(fact_key) ? "apply" : "go_live" })));
    }
    if (path === "/api/inst/roster-imports") return json(route, { import_id: "import1", status: "preview", counts: { invite: 1 }, rows: [{ line_no: 2, email: "asha@example.org", name: "आशा", role: "learner", run: "cohort-d1", outcome: "invite", reasons: [], warnings: [] }], ignored_columns: [], expires_at: "2026-12-01T00:00:00Z" });
    if (path === "/api/inst/roster-imports/import1/commit") return json(route, { status: "committed", rollback_until: null });
    return json(route, []);
  });
  return calls;
}

async function fillSetup(page: Page) {
  await page.getByLabel("Institution name", { exact: true }).fill(body.organization.display_name);
  await page.getByLabel("Programme title", { exact: true }).fill(body.programme.title);
  await page.getByLabel("Session 1 title", { exact: true }).fill("Payments");
  await page.getByLabel("Cohort name", { exact: true }).fill(body.cohort.label);
  await page.getByLabel("Start date", { exact: true }).fill(body.cohort.starts_on);
  await page.getByLabel("End date", { exact: true }).fill(body.cohort.ends_on);
  await page.getByRole("combobox", { name: "Learner age policy", exact: true }).selectOption("adult_only");
  await page.getByLabel("Content rights confirmed by", { exact: true }).fill("Alex Owner");
}

test("owner creates a Unicode institution, explicitly approves and applies, then previews and adds a student", async ({ page }) => {
  const calls = await backend(page);
  await page.goto("/institution/studio");
  await fillSetup(page);
  await page.getByRole("button", { name: "Preview changes", exact: true }).click();
  await expect(page.getByRole("heading", { name: "Review proposed changes", exact: true })).toBeVisible();
  expect(calls.find((call) => call.path === "/api/inst/studio/drafts")?.body).toEqual({ body });
  await page.getByRole("button", { name: "Submit for approval", exact: true }).click();
  await expect(page.getByRole("button", { name: "Approve", exact: true })).toBeVisible();
  expect(calls.some((call) => call.path.endsWith("/apply"))).toBe(false);
  await page.getByRole("button", { name: "Approve", exact: true }).click();
  await page.getByRole("button", { name: "Apply approved changes", exact: true }).click();
  await expect(page.getByRole("heading", { name: "Add students", exact: true })).toBeVisible();
  await page.getByLabel("Student 1 name", { exact: true }).fill("आशा");
  await page.getByLabel("Student 1 email", { exact: true }).fill("asha@example.org");
  await expect(page.getByRole("button", { name: "Preview students", exact: true })).toBeDisabled();
  await page.getByLabel("Student 1 is 18 or older", { exact: true }).check();
  await page.getByRole("button", { name: "Preview students", exact: true }).click();
  await expect(page.getByText("asha@example.org", { exact: true })).toBeVisible();
  expect(calls.some((call) => call.path.endsWith("/commit"))).toBe(false);
  await page.getByRole("button", { name: "Confirm student invitations", exact: true }).click();
  await expect(page.getByRole("status").filter({ hasText: "Students added" })).toBeVisible();
  const upload = calls.find((call) => call.path === "/api/inst/roster-imports");
  expect(upload?.body).toContain("adult_confirmed");
  expect(upload?.body).toContain("asha@example.org");
  expect(await page.evaluate(() => Object.values(localStorage).some((value) => /asha@example|आशा/.test(value)))).toBe(false);
});

test("stale submission clears the old preview and lets the owner preview again", async ({ page }) => {
  await backend(page, { conflict: true });
  await page.goto("/institution/studio"); await fillSetup(page);
  await page.getByRole("button", { name: "Preview changes", exact: true }).click();
  await page.getByRole("button", { name: "Submit for approval", exact: true }).click();
  await expect(page.getByRole("alert").filter({ hasText: /changed|stale/i })).toBeVisible();
  await expect(page.getByRole("button", { name: "Submit for approval", exact: true })).toHaveCount(0);
  await expect(page.getByRole("button", { name: "Preview changes", exact: true })).toBeEnabled();
});

test("a saved submitted draft resumes its approved release without resubmitting", async ({ page }) => {
  const calls = await backend(page, { submitted: true });
  await page.goto("/institution/studio?draft=d1");
  await expect(page.getByRole("button", { name: "Apply approved changes", exact: true })).toBeVisible();
  await expect(page.getByLabel("Institution name", { exact: true })).toHaveValue("नई दिशा संस्थान");
  expect(calls.some((call) => call.path.endsWith("/submit"))).toBe(false);
});

test("configuration readers cannot author studio drafts", async ({ page }) => {
  const calls = await backend(page, { writable: false });
  await page.goto("/institution/studio");
  await expect(page.getByRole("alert").filter({ hasText: "Institution setup is managed by your programme team." })).toBeVisible();
  await expect(page.getByRole("button", { name: "Preview changes", exact: true })).toHaveCount(0);
  expect(calls.some((call) => call.path === "/api/inst/studio")).toBe(false);
});

test("release review shows the actual institution, curriculum and cohort dates before applying", async ({ page }) => {
  await backend(page, { submitted: true });
  await page.goto("/institution/releases/r1");
  const proposal = page.getByRole("region", { name: "Proposed configuration", exact: true });
  await expect(proposal).toContainText("नई दिशा संस्थान");
  await expect(proposal).toContainText("Digital finance");
  await expect(proposal).toContainText("Payments");
  await expect(proposal).toContainText("November cohort");
  await expect(proposal).toContainText("2026-11-20");
  await expect(proposal).toContainText("2026-12-20");
});

test("an incomplete curriculum saves on the server and resumes after a reload", async ({ page }) => {
  const calls = await backend(page);
  await page.goto("/institution/studio");
  await page.getByLabel("Institution name", { exact: true }).fill("नया संस्थान");
  await page.getByRole("button", { name: "Add session", exact: true }).click();
  await page.getByLabel("Session 2 title", { exact: true }).fill("Research methods");
  await page.getByRole("combobox", { name: "Session 2 activity", exact: true }).selectOption("lab");
  await expect(page.getByRole("button", { name: "Preview changes", exact: true })).toBeDisabled();
  await page.getByRole("button", { name: "Save draft", exact: true }).click();
  await expect(page.getByRole("status").filter({ hasText: "Draft saved" })).toBeVisible();
  expect(calls.find((call) => call.path === "/api/inst/studio/drafts")?.body).toMatchObject({
    body: { organization: { display_name: "नया संस्थान" }, programme: { sessions: [{ title: "", activity: "concept" }, { title: "Research methods", activity: "lab" }] } },
  });
  await page.reload();
  await expect(page.getByLabel("Session 2 title", { exact: true })).toHaveValue("Research methods");
  await expect(page.getByRole("combobox", { name: "Session 2 activity", exact: true })).toHaveValue("lab");
});

test("editing a reviewed draft invalidates submission until a fresh preview", async ({ page }) => {
  const calls = await backend(page);
  await page.goto("/institution/studio"); await fillSetup(page);
  await page.getByRole("button", { name: "Preview changes", exact: true }).click();
  await expect(page.getByRole("button", { name: "Submit for approval", exact: true })).toBeVisible();
  await page.getByLabel("Cohort name", { exact: true }).fill("Changed cohort");
  await expect(page.getByRole("button", { name: "Submit for approval", exact: true })).toHaveCount(0);
  expect(calls.some((call) => call.path.endsWith("/submit"))).toBe(false);
  await page.getByRole("button", { name: "Preview changes", exact: true }).click();
  await expect(page.getByRole("button", { name: "Submit for approval", exact: true })).toBeVisible();
  expect(calls.find((call) => call.method === "PUT")?.body).toMatchObject({ revision: 1, body: { cohort: { label: "Changed cohort" } } });
});

test("the studio fits a phone while retaining session and preview controls", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await backend(page);
  await page.goto("/institution/studio");
  await expect(page.getByLabel("Institution name", { exact: true })).toBeVisible();
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true);
  await page.getByRole("button", { name: "Add session", exact: true }).click();
  await expect(page.getByLabel("Session 2 title", { exact: true })).toBeVisible();
  await page.getByRole("button", { name: "Save draft", exact: true }).scrollIntoViewIfNeeded();
  await expect(page.getByRole("button", { name: "Save draft", exact: true })).toBeInViewport();
});

test("a missing draft link allows the owner to start a new draft", async ({ page }) => {
  await backend(page);
  await page.route("**/api/inst/studio/drafts/missing*", (route) => route.fulfill({
    status: 404, contentType: "application/json", body: JSON.stringify({ error: { code: "studio.not_found", message: "Draft not found." } }),
  }));
  await page.goto("/institution/studio?draft=missing");
  await expect(page.getByRole("alert").filter({ hasText: "Draft not found." })).toBeVisible();
  await expect(page.getByRole("button", { name: "New draft", exact: true })).toBeVisible();
  await page.getByRole("button", { name: "New draft", exact: true }).click();
  await expect(page.getByLabel("Institution name", { exact: true })).toBeVisible();
  await expect(page).toHaveURL(/\/institution\/studio$/);
});

test("an existing programme release uses the saved readable summary", async ({ page }) => {
  await backend(page, { submitted: true, existingProgramme: true });
  await page.goto("/institution/releases/r1");
  const proposal = page.getByRole("region", { name: "Proposed configuration", exact: true });
  await expect(proposal).toContainText("Published programme");
  await expect(proposal).toContainText("Published session");
  await expect(proposal).not.toContainText("Digital finance");
});

test("a rejected setup preview explains the server's individual validation requirements", async ({ page }) => {
  await backend(page);
  await page.route("**/api/inst/studio/drafts/d1/preview*", (route) => route.fulfill({ status: 422, contentType: "application/json", body: JSON.stringify({ error: {
    code: "config.invalid", message: "Review the highlighted setup requirements.", details: [{ code: "studio.invalid", message: "Choose an existing published programme." }],
  } }) }));
  await page.goto("/institution/studio"); await fillSetup(page);
  await page.getByRole("button", { name: "Preview changes", exact: true }).click();
  await expect(page.getByRole("alert").filter({ hasText: "Choose an existing published programme." })).toBeVisible();
  await expect(page.getByRole("button", { name: "Submit for approval", exact: true })).toHaveCount(0);
});

test("a completed release unlocks students without offering provisioning retries", async ({ page }) => {
  await backend(page, { submitted: true, releaseStatus: "complete" });
  await page.goto("/institution/studio?draft=d1");
  await expect(page.getByRole("heading", { name: "Add students", exact: true })).toBeVisible();
  await expect(page.getByRole("status").filter({ hasText: "Configuration published." })).toBeVisible();
  await expect(page.getByRole("button", { name: "Resume provisioning", exact: true })).toHaveCount(0);
});

for (const releaseStatus of ["applied", "degraded"] as const) {
  test(`${releaseStatus} release withholds students until provisioning completes`, async ({ page }) => {
    const calls = await backend(page, { submitted: true, releaseStatus });
    await page.goto("/institution/studio?draft=d1");
    await expect(page.getByRole("button", { name: "Resume provisioning", exact: true })).toBeVisible();
    await expect(page.getByRole("heading", { name: "Add students", exact: true })).toHaveCount(0);
    await expect(page.getByRole("status").filter({ hasText: "Configuration published." })).toHaveCount(0);
    await page.getByRole("button", { name: "Resume provisioning", exact: true }).click();
    await expect(page.getByRole("heading", { name: "Add students", exact: true })).toBeVisible();
    expect(calls.some((call) => call.path.endsWith("/resume"))).toBe(true);
    expect(calls.some((call) => call.path.endsWith("/apply"))).toBe(false);
  });
}

test("completion refreshes institution and programmes before a new draft without clearing student entries", async ({ page }) => {
  let releaseMetadata!: () => void;
  const metadataGate = new Promise<void>((resolve) => { releaseMetadata = resolve; });
  const calls = await backend(page, { submitted: true, completionMetadata: true, metadataGate });
  await page.goto("/institution/studio?draft=d1");
  await page.getByRole("button", { name: "Apply approved changes", exact: true }).click();
  await expect(page.getByRole("heading", { name: "Add students", exact: true })).toBeVisible();
  await expect(page.getByRole("button", { name: "New draft", exact: true })).toBeDisabled();
  await page.getByLabel("Student 1 name", { exact: true }).fill("Keep this student");
  await page.getByLabel("Student 1 email", { exact: true }).fill("keep@example.org");
  releaseMetadata();
  await expect(page.getByRole("button", { name: "New draft", exact: true })).toBeEnabled();
  await expect(page.getByLabel("Student 1 name", { exact: true })).toHaveValue("Keep this student");
  await expect(page.getByLabel("Institution name", { exact: true })).toHaveValue("नई दिशा संस्थान");
  expect(calls.filter((call) => call.path === "/api/inst/studio")).toHaveLength(2);
  await page.getByRole("button", { name: "Refresh release status", exact: true }).click();
  await expect(page.getByRole("button", { name: "Refresh release status", exact: true })).toBeEnabled();
  await expect(page.getByLabel("Student 1 email", { exact: true })).toHaveValue("keep@example.org");
  expect(calls.filter((call) => call.path === "/api/inst/studio")).toHaveLength(3);
  await page.getByRole("button", { name: "New draft", exact: true }).click();
  await expect(page.getByLabel("Institution name", { exact: true })).toHaveValue("Server-confirmed institution");
  await page.getByRole("combobox", { name: "Programme", exact: true }).selectOption("server-programme");
  await expect(page.getByRole("combobox", { name: "Programme", exact: true })).toHaveValue("server-programme");
  await expect(page.getByLabel("Programme title", { exact: true })).toHaveCount(0);
});

test("failed metadata refresh keeps new drafts disabled until an explicit refresh succeeds", async ({ page }) => {
  await backend(page, { submitted: true, completionMetadata: true, metadataFailureOnce: true });
  await page.goto("/institution/studio?draft=d1");
  await page.getByRole("button", { name: "Apply approved changes", exact: true }).click();
  await expect(page.getByRole("alert").filter({ hasText: "Could not refresh institution." })).toBeVisible();
  await expect(page.getByRole("button", { name: "New draft", exact: true })).toBeDisabled();
  await expect(page.getByRole("heading", { name: "Add students", exact: true })).toBeVisible();
  await page.getByRole("button", { name: "Refresh release status", exact: true }).click();
  await expect(page.getByRole("button", { name: "New draft", exact: true })).toBeEnabled();
  await page.getByRole("button", { name: "New draft", exact: true }).click();
  await expect(page.getByLabel("Institution name", { exact: true })).toHaveValue("Server-confirmed institution");
});

const rosterHeaderCases: { name: string; columns: Record<string, string>; header: string }[] = [
  { name: "custom", columns: { email: "Email Address", given_name: 'Student "legal", name', role: "Student Role", run: "Cohort Key", adult_confirmed: "Adult Check" }, header: '"Email Address","Student ""legal"", name","Student Role","Cohort Key","Adult Check"' },
  { name: "partial", columns: { email: "Email Address", given_name: 'Student "legal", name' }, header: '"Email Address","Student ""legal"", name","role","run","adult_confirmed"' },
];
for (const fixture of rosterHeaderCases) {
  test(`manual student preview respects ${fixture.name} roster headers and CSV escaping`, async ({ page }) => {
    const calls = await backend(page, { submitted: true, releaseStatus: "complete", rosterColumns: fixture.columns });
    await page.goto("/institution/studio?draft=d1");
    await page.getByLabel("Student 1 name", { exact: true }).fill('आशा, "शर्मा"');
    await page.getByLabel("Student 1 email", { exact: true }).fill("asha@example.org");
    await page.getByLabel("Student 1 is 18 or older", { exact: true }).check();
    await page.getByRole("button", { name: "Preview students", exact: true }).click();
    await expect(page.getByText("asha@example.org", { exact: true })).toBeVisible();
    const upload = calls.find((call) => call.path === "/api/inst/roster-imports");
    expect(upload?.body).toContain(fixture.header + '\r\n"asha@example.org","आशा, ""शर्मा""","learner","cohort-d1","yes"');
  });
}

test("an older CLI release with an empty summary falls back to its readable operations", async ({ page }) => {
  const pageErrors: string[] = [];
  page.on("pageerror", (error) => pageErrors.push(error.message));
  await backend(page, { submitted: true, emptySummary: true });
  await page.goto("/institution/releases/r1");
  const proposal = page.getByRole("region", { name: "Proposed configuration", exact: true });
  await expect(proposal).toContainText("Digital finance");
  await expect(proposal).toContainText("Payments");
  await expect(page.getByRole("button", { name: "Apply approved changes", exact: true })).toBeVisible();
  expect(pageErrors).toEqual([]);
});

test("owner records launch declarations, explicitly approves a bounded demo tutor, and activates before enrolling students", async ({ page }) => {
  const calls = await backend(page, { submitted: true, releaseStatus: "complete", launch: { missingFacts: ["roster_source", "success_criteria", "contract_signed"] } });
  await page.goto("/institution/studio?draft=d1");
  await expect(page.getByRole("heading", { name: "Launch this cohort", exact: true })).toBeVisible();
  await expect(page.getByRole("heading", { name: "Add students", exact: true })).toHaveCount(0);
  await expect(page.getByRole("button", { name: "Activate cohort", exact: true })).toBeDisabled();
  for (const [label, value] of [
    ["Learner roster source", "Institution registration form"],
    ["Programme success criteria", "Students can explain payment settlement"],
    ["Institution agreement", "Synthetic local fixture agreement reference"],
  ]) {
    await page.getByLabel(label, { exact: true }).fill(value);
    await page.getByRole("button", { name: `Save ${label}`, exact: true }).click();
  }
  await expect(page.getByLabel("Daily token limit per learner", { exact: true })).toHaveValue("10000");
  await page.getByLabel("Daily token limit per learner", { exact: true }).fill("15000");
  await page.getByLabel("Reference monthly cost cap (USD)", { exact: true }).fill("7.5");
  await page.getByLabel("Concurrent tutor turns", { exact: true }).fill("2");
  await expect(page.getByRole("button", { name: "Approve local demo tutor", exact: true })).toBeDisabled();
  await page.getByLabel("I approve this configured tutor for a local demo only.", { exact: true }).check();
  await page.getByRole("button", { name: "Approve local demo tutor", exact: true }).click();
  await expect(page.getByRole("button", { name: "Activate cohort", exact: true })).toBeEnabled();
  expect(calls.find((call) => call.path.endsWith("/approve-demo"))?.body).toEqual({ confirmed: true, quotas: { learner_daily_tokens: 15000, org_monthly_cost: 7.5, concurrent_turns: 2 } });
  expect(calls.some((call) => call.path === "/api/inst/facts" && (call.body as { fact_key?: string })?.fact_key === "llm_routes_approved")).toBe(false);
  await page.getByRole("button", { name: "Activate cohort", exact: true }).click();
  await expect(page.getByRole("heading", { name: "Add students", exact: true })).toBeVisible();
  expect(calls.find((call) => call.path.endsWith("/activate"))?.body).toEqual({});
});

test("demo tutor approval enforces quota bounds and a fresh explicit confirmation", async ({ page }) => {
  const calls = await backend(page, { submitted: true, releaseStatus: "complete", launch: {} });
  await page.goto("/institution/studio?draft=d1");
  const approve = page.getByRole("button", { name: "Approve local demo tutor", exact: true });
  await page.getByLabel("I approve this configured tutor for a local demo only.", { exact: true }).check();
  await page.getByLabel("Daily token limit per learner", { exact: true }).fill("1000001");
  await expect(approve).toBeDisabled();
  await page.getByLabel("Daily token limit per learner", { exact: true }).fill("10000");
  await page.getByLabel("Reference monthly cost cap (USD)", { exact: true }).fill("1000.01");
  await expect(approve).toBeDisabled();
  await page.getByLabel("Reference monthly cost cap (USD)", { exact: true }).fill("10");
  await page.getByLabel("Concurrent tutor turns", { exact: true }).fill("11");
  await expect(approve).toBeDisabled();
  await page.getByLabel("Concurrent tutor turns", { exact: true }).fill("1");
  await page.getByLabel("I approve this configured tutor for a local demo only.", { exact: true }).uncheck();
  await expect(approve).toBeDisabled();
  expect(calls.some((call) => call.path.endsWith("/approve-demo"))).toBe(false);
});

test("an unconfigured deployment does not offer demo approval or a free-text provider approval", async ({ page }) => {
  await backend(page, { submitted: true, releaseStatus: "complete", launch: { localDemo: false, canApprove: false } });
  await page.goto("/institution/studio?draft=d1");
  await expect(page.getByText("Your platform team must finish the institution tutor configuration before approval.", { exact: true })).toBeVisible();
  await expect(page.getByRole("button", { name: "Approve local demo tutor", exact: true })).toHaveCount(0);
  await expect(page.getByRole("button", { name: "Approve institution tutor", exact: true })).toHaveCount(0);
  await expect(page.getByRole("textbox", { name: "Approved AI providers", exact: true })).toHaveCount(0);
  await expect(page.getByRole("button", { name: "Activate cohort", exact: true })).toBeDisabled();
  await expect(page.getByRole("heading", { name: "Add students", exact: true })).toHaveCount(0);
});

test("configured production approval uses its explicit endpoint and keeps demo approval absent", async ({ page }) => {
  const calls = await backend(page, { submitted: true, releaseStatus: "complete", launch: { localDemo: false, canApprove: true } });
  await page.goto("/institution/studio?draft=d1");
  await expect(page.getByRole("button", { name: "Approve local demo tutor", exact: true })).toHaveCount(0);
  await page.getByLabel("I approve this configured tutor for this institution.", { exact: true }).check();
  await page.getByRole("button", { name: "Approve institution tutor", exact: true }).click();
  await expect(page.getByRole("button", { name: "Activate cohort", exact: true })).toBeEnabled();
  expect(calls.find((call) => call.path === "/api/inst/studio/tutor/approve")?.body).toEqual({ confirmed: true, quotas: { learner_daily_tokens: 10000, org_monthly_cost: 10, concurrent_turns: 1 } });
  expect(calls.some((call) => call.path.endsWith("/approve-demo"))).toBe(false);
});

test("activation rejection preserves a closed cohort and shows the server refusal", async ({ page }) => {
  await backend(page, { submitted: true, releaseStatus: "complete", launch: { tutorReady: true, activateFails: true } });
  await page.goto("/institution/studio?draft=d1");
  await page.getByRole("button", { name: "Activate cohort", exact: true }).click();
  await expect(page.getByRole("alert").filter({ hasText: "Launch requirements changed." })).toBeVisible();
  await expect(page.getByRole("heading", { name: "Add students", exact: true })).toHaveCount(0);
});

test("a configuration author without apply permission cannot approve tutor routes or activate a cohort", async ({ page }) => {
  const calls = await backend(page, { submitted: true, releaseStatus: "complete", applyAllowed: false, launch: {} });
  await page.goto("/institution/studio?draft=d1");
  await expect(page.getByRole("heading", { name: "Launch this cohort", exact: true })).toBeVisible();
  await expect(page.getByRole("button", { name: "Activate cohort", exact: true })).toHaveCount(0);
  await expect(page.getByRole("button", { name: "Approve local demo tutor", exact: true })).toHaveCount(0);
  expect(calls.some((call) => call.path.endsWith("/activate") || call.path.endsWith("/approve-demo"))).toBe(false);
});

test("an owner can return to launch a cohort from its management page", async ({ page }) => {
  await backend(page, { launch: { tutorReady: true } });
  await page.goto("/institution/runs/cohort-d1");
  await expect(page.getByRole("heading", { name: "Launch this cohort", exact: true })).toBeVisible();
  await expect(page.getByRole("link", { name: "Import a roster", exact: true })).toHaveCount(0);
  await page.getByRole("button", { name: "Activate cohort", exact: true }).click();
  await expect(page.getByRole("link", { name: "Import a roster", exact: true })).toBeVisible();
});

test("configuration completion is a server-owned launch gate rather than an editable declaration", async ({ page }) => {
  await backend(page, { submitted: true, releaseStatus: "complete", launch: { tutorReady: true, missingFacts: ["configuration_complete"] } });
  await page.goto("/institution/studio?draft=d1");
  await expect(page.getByRole("heading", { name: "Launch this cohort", exact: true })).toBeVisible();
  await expect(page.getByRole("textbox", { name: "configuration complete", exact: true })).toHaveCount(0);
  await expect(page.getByRole("button", { name: "Activate cohort", exact: true })).toBeDisabled();
  await expect(page.getByRole("heading", { name: "Add students", exact: true })).toHaveCount(0);
});
