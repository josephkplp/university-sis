/** Home: each kind of user gets their own dashboard (students, or staff by the work they do). */
import type { Profile } from "../api/types";
import StaffHome from "./home/StaffHome";
import StudentHome from "./home/StudentHome";

export default function HomePage({ profile }: { profile: Profile }) {
  return profile.is_student && profile.assignments.length === 0 ? <StudentHome profile={profile} /> : <StaffHome profile={profile} />;
}
