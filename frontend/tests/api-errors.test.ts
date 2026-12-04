import { describe, expect, it } from "vitest";
import { apiErrorMessage } from "../lib/api";

describe("API error compatibility", () => {
  it("prefers the standardized public message", () => {
    expect(apiErrorMessage({ error: { code: "PROVIDER_FAILURE", message: "Try again." }, detail: "old" }, 502))
      .toBe("Try again.");
  });
  it("supports existing detail responses", () => {
    expect(apiErrorMessage({ detail: { code: "UNCONFIRMED", message: "Confirm first." } }, 409))
      .toBe("Confirm first.");
    expect(apiErrorMessage({}, 500)).toBe("Request failed (HTTP 500).");
  });
});
