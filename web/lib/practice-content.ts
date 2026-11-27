/** Guided checks display stored content without loading media or opening links. */
export const INERT_PRACTICE_MARKDOWN = {
  allowHtml: false,
  enableCode: false,
  enableMermaid: false,
  enableImages: false,
  enableLinks: false,
} as const;

/** Older generated stems sometimes put a fenced block directly after prose. */
export function practiceMarkdown(content: string): string {
  return content.replace(/([^\n])(```[\w+-]*[ \t]*\r?\n)/g, "$1\n\n$2");
}
