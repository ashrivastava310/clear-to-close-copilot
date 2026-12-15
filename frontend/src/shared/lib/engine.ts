/** Human label for the engine that produced an AI result (ADR-0010). */
export function engineLabel(engine: string): string {
  const fallback = engine.endsWith(" (fallback)");
  const name = engine.replace(/ \(fallback\)$/, "");
  const base =
    name === "offline"
      ? "Offline engine"
      : name.startsWith("azure:")
        ? `Azure OpenAI · ${name.slice(6)}`
        : name.startsWith("local:")
          ? `Local model · ${name.slice(6)}`
          : name;
  return fallback ? `${base} · the AI model was unavailable or too slow` : base;
}
