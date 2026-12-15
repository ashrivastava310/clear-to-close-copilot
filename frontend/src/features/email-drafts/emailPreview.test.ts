import { describe, expect, it } from "vitest";

import { engineTone, previewBlocks } from "./emailPreview";

describe("email preview", () => {
  it("splits paragraphs on blank lines and groups bullet lines into one list", () => {
    const body =
      "Hi,\n\nI'm following up\non the order.\n\nStill open:\n- Payoff\n- Release\n\nThanks,\nDana";
    expect(previewBlocks(body)).toEqual([
      { kind: "paragraph", lines: ["Hi,"] },
      { kind: "paragraph", lines: ["I'm following up", "on the order."] },
      { kind: "paragraph", lines: ["Still open:"] },
      { kind: "list", items: ["Payoff", "Release"] },
      { kind: "paragraph", lines: ["Thanks,", "Dana"] },
    ]);
  });
  it("handles Windows line endings, extra blank lines and other bullet marks", () => {
    expect(previewBlocks("\r\n\r\nA\r\n\r\n\r\n• one\r\n* two")).toEqual([
      { kind: "paragraph", lines: ["A"] },
      { kind: "list", items: ["one", "two"] },
    ]);
  });
  it("is empty for an empty draft", () => {
    expect(previewBlocks("")).toEqual([]);
  });
  it("tells the three engines apart", () => {
    expect(engineTone("local:qwen3:8b")).toBe("model");
    expect(engineTone("offline")).toBe("template");
    expect(engineTone("offline (fallback)")).toBe("fallback");
  });
});
