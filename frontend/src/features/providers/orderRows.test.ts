import { describe, expect, it } from "vitest";
import {
  hasBlankModel,
  modelSuggestions,
  moveRow,
  newRow,
  providerName,
  toEntries,
  toRows,
} from "./orderRows";

describe("order rows", () => {
  it("round-trips entries without leaking the row key", () => {
    const rows = toRows([
      { provider: "gemini", model: " gemini-flash-latest ", enabled: true },
      { provider: "groq", model: "openai/gpt-oss-120b", enabled: false },
    ]);
    expect(new Set(rows.map((r) => r.key)).size).toBe(2);
    expect(toEntries(rows)).toEqual([
      { provider: "gemini", model: "gemini-flash-latest", enabled: true },
      { provider: "groq", model: "openai/gpt-oss-120b", enabled: false },
    ]);
  });

  it("moves rows up and down and ignores out-of-range moves", () => {
    expect(moveRow([1, 2, 3], 2, -1)).toEqual([1, 3, 2]);
    expect(moveRow([1, 2, 3], 0, 1)).toEqual([2, 1, 3]);
    expect(moveRow([1, 2, 3], 0, -1)).toEqual([1, 2, 3]);
    expect(moveRow([1, 2, 3], 2, 1)).toEqual([1, 2, 3]);
  });

  it("new rows start with the catalog default model, enabled", () => {
    const row = newRow("gemini");
    expect(row.model).toBe("gemini-flash-latest");
    expect(row.enabled).toBe(true);
    expect(newRow("groq").model).toBe("openai/gpt-oss-120b");
    expect(newRow("local").model).toBe("llama3.1:8b");
  });

  it("flags blank model ids and names providers", () => {
    expect(hasBlankModel([{ ...newRow("groq"), model: "  " }])).toBe(true);
    expect(hasBlankModel([newRow("groq")])).toBe(false);
    expect(providerName("nim")).toBe("NVIDIA NIM");
    expect(modelSuggestions()).toContain("gemini-flash-latest");
  });
});
