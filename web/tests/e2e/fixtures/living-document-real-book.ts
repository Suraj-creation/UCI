import { readFileSync } from "node:fs";
import type { Locator } from "@playwright/test";

/** Compare ink density with MuPDF's independent rendering of the source page.
 * Coarse cells retain headings, margins, paragraphs and diagrams while allowing
 * PDF.js and MuPDF to differ in individual antialiased glyph edges. */
export function compareSourcePage(canvas: Locator, referencePath: string) {
  const reference = readFileSync(referencePath).toString("base64");
  return canvas.evaluate(async (element, encoded) => {
    const bytes = Uint8Array.from(atob(encoded), (ch) => ch.charCodeAt(0));
    const image = await createImageBitmap(new Blob([bytes], { type: "image/png" }));
    function ink(source: CanvasImageSource) {
      const grid = document.createElement("canvas");
      grid.width = 32;
      grid.height = 48;
      const context = grid.getContext("2d")!;
      context.fillStyle = "white";
      context.fillRect(0, 0, grid.width, grid.height);
      context.imageSmoothingQuality = "high";
      context.drawImage(source, 0, 0, grid.width, grid.height);
      const { data } = context.getImageData(0, 0, grid.width, grid.height);
      const cells: number[] = [];
      for (let i = 0; i < data.length; i += 4) {
        cells.push(255 - (data[i] + data[i + 1] + data[i + 2]) / 3);
      }
      return cells;
    }
    try {
      const actual = ink(element as HTMLCanvasElement);
      const expected = ink(image);
      const mean = (values: number[]) => values.reduce((sum, n) => sum + n, 0) / values.length;
      const a = mean(actual), b = mean(expected);
      let covariance = 0, varianceA = 0, varianceB = 0;
      for (let i = 0; i < actual.length; i++) {
        covariance += (actual[i] - a) * (expected[i] - b);
        varianceA += (actual[i] - a) ** 2;
        varianceB += (expected[i] - b) ** 2;
      }
      return varianceA && varianceB ? covariance / Math.sqrt(varianceA * varianceB) : 0;
    } finally {
      image.close();
    }
  }, reference);
}
