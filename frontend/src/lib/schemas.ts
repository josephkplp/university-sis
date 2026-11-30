/** Zod schemas for form input; the server re-checks everything. */
import { z } from "zod";

export const loginSchema = z.object({
  university: z.string().trim().min(1, "Enter your university key"),
  email: z.string().trim().email("Enter a valid email address"),
  password: z.string().min(1, "Enter your password"),
});

export const marksSchema = (courseworkMax: number, examMax: number) =>
  z.object({
    coursework: z.coerce.number().min(0).max(courseworkMax, `At most ${courseworkMax}`),
    exam: z.coerce.number().min(0).max(examMax, `At most ${examMax}`),
  });

export const paymentSchema = z.object({
  amount: z.coerce.number().positive("Amount must be greater than zero"),
  method: z.enum(["cash", "bank", "mobile_money"]),
  reference: z.string().trim().min(1, "Enter the receipt or transaction reference"),
});

export const unitSchema = z.object({
  name: z.string().trim().min(2, "Enter a name"),
  code: z.string().trim().min(1, "Enter a short code"),
  level: z.coerce.number().int().positive("Choose a level"),
});

/** First error message of a zod result, or null when valid. */
export function firstError(result: { success: boolean; error?: z.ZodError }): string | null {
  return result.success ? null : (result.error?.issues[0]?.message ?? "Check your input");
}
