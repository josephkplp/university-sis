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
