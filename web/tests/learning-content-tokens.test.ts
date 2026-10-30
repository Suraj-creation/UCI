import fs from "node:fs";
import path from "node:path";
import test from "node:test";
import assert from "node:assert/strict";

/**
 * Learning-content tokens (Slice 2) meet WCAG 2.2 AA in every theme. Colours
 * are measured as rendered: translucent (glass) tokens are composited over
 * the surface below them and over each realistic page backdrop, never judged
 * by their raw value against one assumed background.
 */

const css = fs.readFileSync(path.resolve(process.cwd(), "app/globals.css"), "utf8");

type RGBA = [number, number, number, number];

function block(selector: string): string {
  const escaped = selector.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
  const found = css.match(new RegExp(`${escaped}\\s*\\{([^}]+)\\}`))?.[1];
  assert.ok(found, `missing theme block ${selector}`);
  return found;
}

function token(body: string, name: string): RGBA {
  const value = body.match(new RegExp(`${name}\\s*:\\s*([^;]+);`))?.[1]?.trim();
  assert.ok(value, `missing ${name}`);
  return parse(value);
}

function parse(value: string): RGBA {
  const hex = /^#([0-9a-f]{6})$/i.exec(value);
  if (hex) {
    const n = Number.parseInt(hex[1], 16);
    return [(n >> 16) & 255, (n >> 8) & 255, n & 255, 1];
  }
  const rgba = /^rgba?\(([^)]+)\)$/i.exec(value);
  assert.ok(rgba, `unsupported colour ${value}`);
  const [r, g, b, a = "1"] = rgba[1].split(",").map((part) => part.trim());
  return [Number(r), Number(g), Number(b), Number(a)];
}

/** `top` drawn over an opaque `bottom`. */
function over(top: RGBA, bottom: RGBA): RGBA {
  const a = top[3];
  return [0, 1, 2].map((i) => top[i] * a + bottom[i] * (1 - a)).concat(1) as RGBA;
}

function luminance([r, g, b]: RGBA): number {
  const channel = (c: number) => {
    const s = c / 255;
    return s <= 0.03928 ? s / 12.92 : ((s + 0.055) / 1.055) ** 2.4;
  };
  return 0.2126 * channel(r) + 0.7152 * channel(g) + 0.0722 * channel(b);
}

function contrast(a: RGBA, b: RGBA): number {
  const [hi, lo] = [luminance(a), luminance(b)].sort((x, y) => y - x);
  return (hi + 0.05) / (lo + 0.05);
}

// Page backdrops per theme; glass paints a radial gradient between two colours.
const themes: Array<[string, string[]]> = [
  [":root", ["--background"]],
  [".dark", ["--background"]],
  [".theme-snow", ["--background"]],
  [".theme-glass", ["--background", "#0d0d1a", "#1a1a2e"]],
];

for (const [selector, backdrops] of themes) {
  test(`${selector}: learning-content tokens keep AA contrast as rendered`, () => {
    const body = block(selector);
    const text = token(body, "--foreground");
    for (const backdropName of backdrops) {
      const backdrop = backdropName.startsWith("#") ? parse(backdropName) : token(body, backdropName);
      // The answer window sits on --popover, the side panel on --card.
      for (const surfaceName of ["--popover", "--card"]) {
        const surface = over(token(body, surfaceName), over(backdrop, [0, 0, 0, 1]));
        const where = `${selector} on ${surfaceName} over ${backdropName}`;
        const formula = over(token(body, "--learning-formula-surface"), surface);
        assert.ok(contrast(text, formula) >= 4.5, `${where}: text on formula block`);
        assert.ok(
          contrast(over(token(body, "--learning-formula-border"), formula), formula) >= 3,
          `${where}: formula border (non-text, 3:1)`,
        );
        const tableHead = over(token(body, "--learning-table-head"), surface);
        assert.ok(contrast(text, tableHead) >= 4.5, `${where}: text on table head`);
        const action = over(token(body, "--learning-action-surface"), surface);
        assert.ok(
          contrast(over(token(body, "--learning-action-foreground"), action), action) >= 4.5,
          `${where}: action label`,
        );
      }
      // The marked passage is page text under the highlight.
      const marked = over(token(body, "--learning-passage-highlight"), over(token(body, "--background"), over(backdrop, [0, 0, 0, 1])));
      assert.ok(contrast(text, marked) >= 4.5, `${selector} over ${backdropName}: text on marked passage`);
    }
  });
}

test("learning-content styles never carry meaning by colour alone", () => {
  // The action label is text, and the formula block keeps its own layout; the
  // rules exist only for structure the renderer already shows.
  assert.match(css, /\.learning-content \.katex-display\s*\{/);
  assert.match(css, /@media \(forced-colors: active\)/);
  assert.doesNotMatch(css, /\.learning-content p\s*\{/, "ordinary prose must stay unstyled");
});
