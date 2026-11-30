/** Shapes of the JSON the API returns (only the fields the screens use). */

export interface Assignment {
  id: number;
  role: string;
  role_name: string;
  unit: number | null;
  unit_name: string | null;
  position: string;
  title: string;
  ends_on: string | null;
}

export interface Profile {
  id: number;
  email: string;
  full_name: string;
  is_student: boolean;
  must_change_password: boolean;
  university: string;
  assignments: Assignment[];
  permissions: string[];
  scopes: Record<string, "all" | string[]>;
}

export interface Paged<T> {
  results: T[];
  count: number;
}

export interface OrgLevel { id: number; name: string; rank: number }
export interface OrgUnit {
  id: number; name: string; code: string; level: number; level_name: string;
  parent: number | null; children?: OrgUnit[];
}
export interface Programme { id: number; unit: number; name: string; code: string }
export interface Semester { id: number; year_label: string; number: number; is_current: boolean; registration_open: boolean }
export interface Offering {
  id: number; course: number; course_code: string; course_title: string;
  semester: number; capacity: number; registered: number;
}
export interface RegistrationRow {
  id: number; student: number; offering: number; status: string; kind: string;
  course_code: string; course_title: string; credits: number;
}
export interface ResultRow {
  id: number; registration: number; course_code: string; student_number: string;
  coursework: string | null; exam: string | null; total: string | null;
  letter: string; status: string; return_note: string;
}
export interface TranscriptCourse {
  course_code: string; course_title: string; credits: number; total: string; letter: string; passed: boolean;
}
export interface Transcript {
  student_number: string; name: string; programme: string; cgpa: string; credits_earned: number;
  semesters: { semester: string; gpa: string; courses: TranscriptCourse[] }[];
}
export interface Invoice {
  id: number; student: number; student_number: string; semester: number;
  amount: string; paid: string; balance: string; due_date: string | null;
}
export interface StudentRow {
  id: number; student_number: string; full_name: string; email: string;
  programme: number; programme_code: string; status: string; year_of_study: number;
}
export interface MyStudent extends StudentRow {
  phone: string; programme_name: string; biodata_confirmed_at: string | null;
}
export interface Role { id: number; code: string; name: string; permissions: string[]; is_protected: boolean }
export interface PermissionInfo { code: string; description: string }
export interface AssignmentRow {
  id: number; user: number; user_email: string; role: number; role_name: string;
  unit: number | null; unit_name: string | null; position: string; title: string;
}
export interface UserRow { id: number; email: string; first_name: string; last_name: string }
export interface SettingInfo { value: unknown; default: unknown; description: string }
export interface FlowStep { id?: number; order: number; role: number; label: string }
export interface Flow { id: number; action: string; name: string; is_active: boolean; steps: FlowStep[] }
export interface ApprovalRequest {
  id: number; action: string; summary: string; requested_by_name: string;
  steps: { order: number; role: string; label: string }[]; current_step: number;
  status: string; created_at: string; can_act: boolean;
  decisions: { decided_by_name: string; approved: boolean; note: string }[];
}
export interface Rule {
  id: number; name: string; trigger: string; action: string; is_enabled: boolean; order: number;
}
export interface LogRow { id: number; trigger: string; ok: boolean; message: string; created_at: string }
export interface Notice { id: number; title: string; body: string; created_at: string; read: boolean }
