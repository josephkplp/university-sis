import { describe, expect, it } from "vitest";
import { marksSchema, paymentSchema } from "./schemas";
import { humanise, ugx } from "./format";

describe("marks schema", () => {
  it("accepts marks inside the university's limits", () => {
    expect(marksSchema(40, 60).safeParse({ coursework: "35", exam: 55 }).success).toBe(true);
  });
  it("rejects marks above the limits", () => {
    expect(marksSchema(30, 70).safeParse({ coursework: 35, exam: 10 }).success).toBe(false);
  });
});

describe("payment schema", () => {
  it("needs a positive amount and a reference", () => {
    expect(paymentSchema.safeParse({ amount: 0, method: "cash", reference: "R1" }).success).toBe(false);
    expect(paymentSchema.safeParse({ amount: 10, method: "cash", reference: " " }).success).toBe(false);
    expect(paymentSchema.safeParse({ amount: 10, method: "bank", reference: "R1" }).success).toBe(true);
  });
});

describe("format helpers", () => {
  it("formats money and codes", () => {
    expect(ugx("1500000.00")).toContain("1,500,000");
    expect(humanise("head_of_department")).toBe("Head of department");
  });
});
