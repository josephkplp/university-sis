import { describe, expect, it } from "vitest";
import type { SetupQuestion, SetupState } from "../api/types";
import { isVisible } from "./setup";

const state = {
  mode: "hosted", university: "U", completed: false, completed_at: null,
  steps: [{ key: "fees", title: "", intro: "", applies: true, skip_reason: "", done: true, questions: [], notes: [], answers: { require_clearance: true } }],
} as SetupState;

const googleDomain: SetupQuestion = { key: "google_domain", label: "", type: "text", show_if: { "signin.method": ["google", "both"] } };

describe("setup wizard: show_if", () => {
  it("shows a question only for the matching answer in the same step", () => {
    expect(isVisible(googleDomain, "signin", { method: "google" }, state)).toBe(true);
    expect(isVisible(googleDomain, "signin", { method: "password" }, state)).toBe(false);
  });
  it("reads answers of earlier steps from the saved state", () => {
    const q: SetupQuestion = { key: "x", label: "", type: "number", show_if: { "fees.require_clearance": [true] } };
    expect(isVisible(q, "other", {}, state)).toBe(true);
  });
  it("always shows a question without conditions", () => {
    expect(isVisible({ key: "y", label: "", type: "text" }, "s", {}, state)).toBe(true);
  });
});
