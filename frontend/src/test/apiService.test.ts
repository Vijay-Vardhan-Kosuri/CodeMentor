import { describe, expect, it } from "vitest";
import { extractErrorMessage } from "../services/api";

describe("api extractErrorMessage", () => {
  it("returns fallback for non-axios errors", () => {
    expect(extractErrorMessage(new Error("boom"), "Default error")).toBe("Default error");
  });
});
