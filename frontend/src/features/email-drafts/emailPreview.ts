/** Turns a plain-text draft into blocks for the "How it will look" preview. */

export type PreviewBlock =
  { kind: "paragraph"; lines: string[] } | { kind: "list"; items: string[] };

const BULLET = /^\s*[-•*]\s+/;

/** Paragraphs split on blank lines; consecutive "- item" lines become one list. */
export function previewBlocks(body: string): PreviewBlock[] {
  const blocks: PreviewBlock[] = [];
  for (const raw of body.replace(/\r\n/g, "\n").split("\n")) {
    const line = raw.trimEnd();
    const last = blocks.at(-1);
    if (line.trim() === "") {
      // A blank line closes the current block.
      if (last) blocks.push({ kind: "paragraph", lines: [] });
      continue;
    }
    if (BULLET.test(line)) {
      const item = line.replace(BULLET, "");
      if (last?.kind === "list") last.items.push(item);
      else blocks.push({ kind: "list", items: [item] });
    } else if (last?.kind === "paragraph") {
      last.lines.push(line);
    } else {
      blocks.push({ kind: "paragraph", lines: [line] });
    }
  }
  return blocks.filter((b) => (b.kind === "list" ? b.items.length > 0 : b.lines.length > 0));
}

export type EngineTone = "model" | "fallback" | "template";

/** Which badge to show: written by the AI model, template because the model failed, or template. */
export function engineTone(engine: string): EngineTone {
  if (engine.endsWith(" (fallback)")) return "fallback";
  return engine === "offline" ? "template" : "model";
}
