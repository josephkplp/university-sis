/** Helpers that decide which screens a signed-in person sees. */
import type { Profile } from "../api/types";

/** True if the user holds `code` anywhere (the server still checks the unit). */
export function can(profile: Profile | undefined, code: string): boolean {
  if (!profile) return false;
  return profile.permissions.includes("*") || profile.permissions.includes(code);
}

/** True if the user holds at least one of the codes. */
export function canAny(profile: Profile | undefined, ...codes: string[]): boolean {
  return codes.some((c) => can(profile, c));
}

/** The module each page belongs to; pages not listed are always available. */
const PAGE_MODULE: Record<string, string> = {
  "/courses": "courses", "/progress": "courses", "/timetable": "courses", "/planning": "courses", "/coordination": "courses",
  "/results": "results", "/marks": "results", "/grading": "results",
  "/fees": "fees", "/payments": "fees",
  "/learn": "learning", "/teaching": "learning",
  "/documents": "documents", "/desk": "documents",
  "/help": "helpdesk", "/tickets": "helpdesk",
  "/admissions": "admissions",
};

/** True when the university has switched this module on (an old server that sends no list means everything is on). */
export function hasModule(profile: Profile | undefined, key: string): boolean {
  return !profile?.modules || profile.modules.includes(key);
}

/** True when the page's module is on, or the page belongs to no module. */
export function pageOn(profile: Profile | undefined, to: string): boolean {
  const key = PAGE_MODULE[to];
  return !key || hasModule(profile, key);
}
