import { expect, test, type Locator, type Page } from "@playwright/test";

/**
 * Lesson figure journeys on stored figures (spec/egm/teaching_board_rung0_2/rung2_backlog.md, RR12;
 * acceptance_spec.md A11Y-2, A11Y-5, A11Y-7, A11Y-9). No model call draws anything here: the
 * figures are seeded from the shared validator fixture by `figure-seed.py`.
 * Run through `node scripts/e2e-fixture-stack.mjs --figures`.
 */
const SESSIONS = JSON.parse(process.env.E2E_FIGURE_SESSIONS || "{}") as { roles?: string; lanes?: string };

test.skip(!SESSIONS.roles || !SESSIONS.lanes, "Run through scripts/e2e-fixture-stack.mjs --figures");

async function openFigure(page: Page, session: string, name: string): Promise<Locator> {
  await page.goto(`/chat/${session}`);
  const figure = page.locator("[data-lesson-figure]");
  await expect(page.getByRole("img", { name })).toBeVisible({ timeout: 60_000 });
  return figure;
}

/** Press Tab until `target` has focus: the keyboard-only path a learner would take. */
async function tabTo(page: Page, target: Locator, limit = 80): Promise<void> {
  for (let i = 0; i < limit; i += 1) {
    if (await target.evaluate((el) => el === document.activeElement)) return;
    await page.keyboard.press("Tab");
  }
  throw new Error("control not reachable with Tab");
}

test.describe("lesson figures", () => {
  // The first visit compiles the session route on the dev server.
  test.describe.configure({ timeout: 120_000 });

  test("a stepped flow is stepped through with the keyboard alone, and focus stays on Next", async ({ page }) => {
    const figure = await openFigure(page, SESSIONS.roles!, "How a plant makes food");
    // Reading mode shows the complete figure, its role key and every node.
    await expect(figure.locator("[data-figure-node]")).toHaveCount(6);
    await expect(figure.locator("[data-figure-legend] li")).toHaveCount(3);
    const next = figure.locator('[data-figure-control="next"]');
    await expect(next).toHaveText("Step through");
    await tabTo(page, next);
    const shown: number[] = [];
    for (const step of [1, 2, 3]) {
      await page.keyboard.press("Enter");
      await expect(figure).toHaveAttribute("data-figure-step", String(step));
      await expect(figure.getByText(`Step ${step} of 3`)).toBeVisible();
      await expect(next).toBeFocused();
      shown.push(await figure.locator("[data-figure-node]").count());
    }
    expect(shown).toEqual([3, 4, 6]);
    // Next on the last step returns to the complete figure.
    await page.keyboard.press("Enter");
    await expect(figure).not.toHaveAttribute("data-figure-step", /.*/);
    await expect(figure.locator("[data-figure-node]")).toHaveCount(6);
  });

  test("an exchange is drawn sender to recipient, and Ask sends a question to Little Aven", async ({ page }) => {
    const figure = await openFigure(page, SESSIONS.lanes!, "The TCP handshake");
    const ends = await figure.locator("[data-figure-message] line").evaluateAll((lines) =>
      lines.map((line) => Math.sign(Number(line.getAttribute("x2")) - Number(line.getAttribute("x1")))),
    );
    // client -> server, server -> client, client -> server.
    expect(ends).toEqual([1, -1, 1]);
    await expect(figure.locator("details li")).toHaveText([
      "client sends SYN to server",
      "server sends SYN-ACK to client",
      "client sends ACK to server",
    ]);
    await figure.getByText("Ask about this").click();
    await figure.getByLabel("Figure element").selectOption("m2");
    const question = "Why does the server answer?";
    await figure.getByLabel("Your question about this element").fill(question);
    await figure.getByRole("button", { name: "Ask Little Aven" }).click();
    // The question leaves the figure: it shows up as a sent message in the Little Aven thread.
    await expect
      .poll(
        () =>
          page.evaluate((text) => {
            const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
            let node: Node | null;
            while ((node = walker.nextNode())) {
              if (node.textContent?.includes(text) && !node.parentElement?.closest("[data-lesson-figure]")) return true;
            }
            return false;
          }, question),
        { timeout: 60_000 },
      )
      .toBe(true);
  });

  for (const width of [320, 768, 1280]) {
    test(`at ${width} px the page does not scroll sideways and every figure control is at least 44 px`, async ({ page }) => {
      await page.setViewportSize({ width, height: 900 });
      const figure = await openFigure(page, SESSIONS.roles!, "How a plant makes food");
      await figure.getByText("Ask about this").click();
      const overflow = await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth);
      expect(overflow).toBeLessThanOrEqual(0);
      const small = await figure.locator("button, summary, select, textarea").evaluateAll((controls) =>
        controls
          .map((el) => ({ el: el.outerHTML.slice(0, 60), box: el.getBoundingClientRect() }))
          .filter(({ box }) => box.height < 44 || box.width < 44)
          .map(({ el, box }) => `${el} ${Math.round(box.width)}x${Math.round(box.height)}`),
      );
      expect(small).toEqual([]);
    });
  }

  for (const theme of ["light", "dark", "snow", "glass"]) {
    test(`in the ${theme} theme the drawing, the text version and the step status have at least 4.5:1 contrast`, async ({ page }) => {
      await page.addInitScript((value) => localStorage.setItem("deeptutor-theme", value), theme);
      const figure = await openFigure(page, SESSIONS.roles!, "How a plant makes food");
      const ratios = await figure.evaluate((root) => {
        const parse = (value: string) => {
          const [r, g, b, a = 1] = (value.match(/[\d.]+/g) ?? ["0", "0", "0", "0"]).map(Number);
          return { r, g, b, a };
        };
        // The painted background: composite every ancestor's background from the root down.
        // ponytail: ignores backdrop blur and background images, which the glass theme may add.
        const backgroundOf = (el: Element) => {
          const chain: Element[] = [];
          for (let at: Element | null = el; at; at = at.parentElement) chain.unshift(at);
          let c = { r: 255, g: 255, b: 255 };
          for (const at of chain) {
            const { r, g, b, a } = parse(getComputedStyle(at).backgroundColor);
            c = { r: r * a + c.r * (1 - a), g: g * a + c.g * (1 - a), b: b * a + c.b * (1 - a) };
          }
          return c;
        };
        const luminance = ({ r, g, b }: { r: number; g: number; b: number }) => {
          const lin = (v: number) => ((v /= 255) <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4);
          return 0.2126 * lin(r) + 0.7152 * lin(g) + 0.0722 * lin(b);
        };
        const ratio = (el: Element) => {
          const bg = backgroundOf(el);
          const fg = parse(getComputedStyle(el).color);
          const blended = { r: fg.r * fg.a + bg.r * (1 - fg.a), g: fg.g * fg.a + bg.g * (1 - fg.a), b: fg.b * fg.a + bg.b * (1 - fg.a) };
          const [hi, lo] = [luminance(blended), luminance(bg)].sort((x, y) => y - x);
          return (hi + 0.05) / (lo + 0.05);
        };
        const svg = root.querySelector("svg[role=img]")!;
        const textVersion = root.querySelector("details")!;
        const status = root.querySelector("[aria-live]")!;
        return { drawing: ratio(svg), textVersion: ratio(textVersion), status: ratio(status) };
      });
      // Every stroke and label in the drawing is currentColor, so the SVG's colour is the drawing's.
      expect(ratios.drawing).toBeGreaterThanOrEqual(4.5);
      expect(ratios.textVersion).toBeGreaterThanOrEqual(4.5);
      expect(ratios.status).toBeGreaterThanOrEqual(4.5);
    });
  }
});
