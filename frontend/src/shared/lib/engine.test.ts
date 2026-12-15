import { describe, expect, it } from "vitest";

import { engineLabel } from "./engine";

describe("engineLabel", () => {
  it("names the offline engine", () => {
    expect(engineLabel("offline")).toBe("Offline engine");
  });
  it("marks a fallback", () => {
    expect(engineLabel("offline (fallback)")).toBe(
      "Offline engine · the AI model was unavailable or too slow",
    );
  });
  it("shows models and Azure deployments", () => {
    expect(engineLabel("claude-sonnet-5-5")).toBe("claude-sonnet-5-5");
    expect(engineLabel("azure:gpt-ctc")).toBe("Azure OpenAI · gpt-ctc");
  });
  it("shows a model on this machine", () => {
    expect(engineLabel("local:qwen3:8b")).toBe("Local model · qwen3:8b");
  });
});
