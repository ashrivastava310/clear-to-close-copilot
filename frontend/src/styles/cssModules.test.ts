import { readdirSync, readFileSync } from "node:fs";
import { join } from "node:path";

import { describe, expect, it } from "vitest";

// A rule that starts with a bare attribute or element selector is global even inside a CSS
// module, so it can restyle other pages (this once turned the triage risk numbers into red
// blocks). Every rule in a module must start from one of its own classes.
const SRC = join(__dirname, "..");
const modules = Object.fromEntries(
  readdirSync(SRC, { recursive: true, encoding: "utf8" })
    .filter((f) => f.endsWith(".module.css"))
    .map((f) => [f, readFileSync(join(SRC, f), "utf8")]),
);

const unscoped = (css: string): string[] =>
  css
    .replace(/\/\*[\s\S]*?\*\//g, "")
    .split("}")
    .map((block) => block.split("{")[0]?.trim() ?? "")
    .filter((sel) => sel && !sel.startsWith("@") && !/^(from|to|\d+%)$/.test(sel))
    .flatMap((sel) => sel.split(",").map((s) => s.trim()))
    .filter((s) => s && !s.startsWith(".") && !s.startsWith(":global"));

describe("CSS modules", () => {
  it("found the module files", () => {
    expect(Object.keys(modules).length).toBeGreaterThan(5);
  });
  it.each(Object.entries(modules))("%s has no global selectors", (_file, css) => {
    expect(unscoped(css)).toEqual([]);
  });
});
