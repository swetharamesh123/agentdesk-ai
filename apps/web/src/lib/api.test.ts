import { describe, expect, it } from "vitest";
import { API_URL, pct } from "./api";

describe("pct", () => {
  it("formats fractions as percentages", () => {
    expect(pct(1)).toBe("100.0%");
    expect(pct(0.9375)).toBe("93.8%");
    expect(pct(0)).toBe("0.0%");
  });
  it("handles missing values", () => {
    expect(pct(null)).toBe("—");
    expect(pct(undefined)).toBe("—");
  });
});

describe("API_URL", () => {
  it("has no trailing slash so paths join cleanly", () => {
    expect(API_URL.endsWith("/")).toBe(false);
    expect(`${API_URL}/health`).toMatch(/^https?:\/\//);
  });
});
