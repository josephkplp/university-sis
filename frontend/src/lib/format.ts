/** Small display helpers. */

/** Format a money string like "1500000.00" as "UGX 1,500,000". */
export function ugx(value: string | number): string {
  const n = Number(value);
  return `UGX ${Number.isFinite(n) ? n.toLocaleString("en-UG", { maximumFractionDigits: 0 }) : value}`;
}

/** Turn a code like "head_of_department" into "Head of department". */
export function humanise(code: string): string {
  const text = code.replace(/[._]/g, " ");
  return text.charAt(0).toUpperCase() + text.slice(1);
}

/** Format an ISO date-time for people in Uganda. */
export function when(iso: string): string {
  return new Date(iso).toLocaleString("en-UG", { dateStyle: "medium", timeStyle: "short" });
}
