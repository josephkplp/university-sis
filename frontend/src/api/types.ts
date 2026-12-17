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
  setup_complete?: boolean;
  modules?: string[];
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
export interface ModuleInfo { key: string; name: string; description: string; requires: string[]; enabled: boolean }
export interface ModuleRow {
  curriculum: number; course: number; code: string; title: string; credits: number; stage: number; is_core: boolean;
  offered_terms: number[]; state: "passed" | "failed" | "in_progress" | "offered" | "remaining"; reason: string; proposed: boolean;
}
export interface Progress {
  modules: ModuleRow[]; proposal: (ModuleRow & { offering: number })[];
  summary: { modules_total: number; modules_passed: number; credits_total: number; credits_passed: number; failed: number; core_remaining: number; percent: number };
}
export interface CoordinationProgress {
  programme: string; modules: number;
  students: { id: number; name: string; student_number: string; modules_passed: number; modules_total: number; failed: number; core_remaining: number; percent: number; proposed: string[] }[];
}
export interface CoordinationOptions {
  programmes: { id: number; name: string; students: number }[];
  offerings: { id: number; course_code: string; course_title: string; credits: number }[];
}
export interface Programme { id: number; unit: number; name: string; code: string }
export interface Semester { id: number; year_label: string; number: number; is_current: boolean; registration_open: boolean }
export interface Offering {
  id: number; course: number; course_code: string; course_title: string;
  semester: number; capacity: number; registered: number; lecturer?: number | null; lecturer_name?: string;
  slots?: { id: number; weekday: number; start_time: string; end_time: string; venue: string }[];
}
export interface PlanningView { semester: number; offerings: Offering[]; staff: { id: number; name: string; staff_number: string }[] }
export interface TimetableRow { weekday: number; start_time: string; end_time: string; venue: string; course_code: string; course_title: string; lecturer_name: string; semester: number }
export interface RegistrationRow {
  id: number; student: number; offering: number; status: string; kind: string; semester?: number;
  course_code: string; course_title: string; credits: number;
  drop_requested?: boolean; note?: string; student_name?: string; student_number?: string; status_label?: string;
}
export interface ResultRow {
  id: number; registration: number; course_code: string; student_number: string;
  coursework: string | null; exam: string | null; total: string | null;
  letter: string; status: string; return_note: string;
}
export interface TranscriptCourse {
  course_code: string; course_title: string; credits: number; total: string; letter: string; points: string;
  passed: boolean; counted: boolean;
}
export interface Transcript {
  student_number: string; name: string; programme: string; cgpa: string; credits_earned: number;
  classification: string; term_system: "semester" | "trimester"; retake_policy: "latest" | "best" | "all";
  terms: { term: string; year_label: string; number: number; gpa: string; courses: TranscriptCourse[] }[];
  years: { year_label: string; gpa: string }[];
}
export interface Payment { id: number; receipt_no: string; amount: string; method: string; reference: string; received_at: string }
export interface Reference {
  id: number; invoice: number; prn: string; amount: string; status: string; status_label: string;
  expired: boolean; expires_at: string; created_at: string; paid_at: string | null;
}
export interface Invoice {
  id: number; student: number; student_number: string; semester: number;
  amount: string; paid: string; balance: string; due_date: string | null;
  plan: string; schedule: { label: string; due: string | null; amount: string; paid: string; done: boolean }[];
  active_prn: Reference | null; payments: Payment[];
}
export interface GradeBand { id?: number; letter: string; min_score: string | number; points: string | number; is_pass: boolean }
export interface DegreeClass { id?: number; name: string; min_cgpa: string | number }
export interface Channel {
  id: number; name: string; kind: string; key_prefix: string; is_active: boolean; created_at: string;
  last_used_at: string | null; key?: string;
}
export interface Resource { id: number; offering: number; title: string; description: string; kind: string; url: string; created_at: string }
export interface Submission {
  id: number; assignment: number; student_number: string; student_name: string; text: string; url: string;
  submitted_at: string; is_late: boolean; score: string | null; feedback: string; graded_at: string | null;
}
export interface AssignmentItem {
  id: number; offering: number; title: string; instructions: string; due_at: string | null; max_score: string;
  my_submission: Submission | null; submission_count: number;
}
export interface WorkBlock {
  offering: number; course_code: string; course_title: string; semester: string;
  resources: Resource[]; assignments: AssignmentItem[];
}
export interface ClearanceRow {
  code: string; name: string; description: string; cleared: boolean; auto: boolean; note: string; office: string;
}
export interface Eligibility {
  earned_credits: number; required_credits: number; cgpa: string; min_cgpa: string; eligible: boolean; classification: string;
}
export interface ClearanceInfo {
  clearance: { items: ClearanceRow[]; all_cleared: boolean }; eligibility: Eligibility;
  student_number?: string; name?: string;
}
export interface IssuedDoc {
  id: number; code: string; printed_code: string; kind: string; kind_label: string; issued_at: string;
  revoked: boolean; revoked_reason: string;
  snapshot: {
    name: string; student_number: string; programme: string; cgpa: string; classification: string;
    credits_earned: number; issued_on: string; transcript?: Transcript; interim?: boolean;
    rendered?: { text: string; signatory: string; footer: string };
  };
}
export interface DocRequest {
  id: number; student_number: string; student_name: string; kind: string; kind_label: string; delivery: string;
  delivery_label: string; address: string; status: string; status_label: string; tracking_ref: string; note: string;
  events: { status: string; note: string; at: string }[]; document: IssuedDoc | null; created_at: string;
}
export interface VerifyResult {
  valid: boolean; revoked_reason: string; kind: string; name: string; programme: string; classification: string;
  cgpa: string | null; issued_on: string; code: string; interim?: boolean;
}
export interface TicketItem {
  id: number; student_number: string; student_name: string; category: string; category_label: string; subject: string;
  status: string; status_label: string; created_at: string; first_response_at: string | null; respond_by: string; overdue: boolean;
  messages: { id: number; author_name: string; from_staff: boolean; body: string; created_at: string }[];
}
export interface StudentRow {
  id: number; student_number: string; full_name: string; email: string;
  programme: number; programme_code: string; status: string; year_of_study: number;
  programme_name?: string; faculty?: number | null; faculty_name?: string;
}
export interface StaffRow {
  id: number; user: number; staff_number: string; unit: number | null; unit_name: string; faculty: number | null;
  faculty_name: string; title: string; email: string; full_name: string; roles: string[]; is_active: boolean;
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
export interface UserRow {
  id: number; email: string; first_name: string; last_name: string;
  is_active?: boolean; must_change_password?: boolean; signin?: "password" | "google";
}
export interface ApplicationRow {
  id: number; first_name: string; last_name: string; email: string; phone: string;
  programme: number; entry_semester: number; fee_category: number | null;
  status: "submitted" | "admitted" | "rejected"; decision_note: string; decided_at: string | null; student: number | null;
  admission_stage: string; accepted_at: string | null; conditions: { text: string; met: boolean }[];
}
export interface OfferInfo { letter: string; status: { stage: string; accepted_at: string | null; conditions: { text: string; met: boolean }[] } | null }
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

// --- Deployment: what this address is, setup wizard, Platform Console --------

export interface SiteInfo {
  product: string;
  mode: "hosted" | "onprem";
  version: string;
  scope: "university" | "platform" | "install";
  name?: string;
  short_name?: string;
  google?: { enabled: boolean; client_id: string; domain: string };
  example?: { password: string; accounts: { role: string; email: string }[] };
  catalogue?: Catalogue;
  universities?: DirectoryEntry[];
}
export interface CatalogueProgramme { code: string; name: string; level: string; terms: number }
export interface Catalogue {
  faculties: { name: string; code: string; programmes: CatalogueProgramme[] }[];
  terms_per_year: number;
  current_term: { name: string; start: string; end: string; registration_open: boolean } | null;
}
export interface DirectoryEntry { name: string; short_name: string; address: string; is_example: boolean }
export interface UniversityAdmin {
  id: number; email: string; name: string; is_active: boolean; signin: "password" | "google";
  must_change_password: boolean; last_login: string | null;
}

export interface SetupOption { value: string; label: string; help?: string }
export interface SetupQuestion {
  key: string;
  label: string;
  type: "choice" | "text" | "boolean" | "number" | "date" | "lines";
  options?: SetupOption[];
  help?: string;
  required?: boolean;
  min?: number;
  max?: number;
  show_if?: Record<string, unknown[]>;
}
export interface DnsRecord { type: string; name: string; value: string }
export interface SetupStep {
  key: string;
  title: string;
  intro: string;
  applies: boolean;
  skip_reason: string;
  done: boolean;
  questions: SetupQuestion[];
  answers: Record<string, unknown>;
  notes: string[];
  records?: DnsRecord[];
}
export interface SetupState {
  mode: "hosted" | "onprem";
  university: string;
  completed: boolean;
  completed_at: string | null;
  steps: SetupStep[];
}
export interface DnsCheck {
  domain: string;
  status: "ok" | "elsewhere" | "missing" | "unknown";
  found: string[];
  expected: string[];
  record: DnsRecord;
}

export interface Operator { id: number; email: string; full_name: string; operator: true }
export interface PlatformDomain { id: number; domain: string; is_primary: boolean }
export interface PlatformUniversity {
  id: number;
  name: string;
  short_name: string;
  schema_name: string;
  is_active: boolean;
  is_example: boolean;
  created_on: string;
  google_workspace_domain: string;
  plan: Plan;
  paid_until: string | null;
  listed: boolean;
  domains: PlatformDomain[];
  setup: { complete: boolean; done: number; total: number };
  people: { users: number; students: number };
  dns?: DnsRecord[];
}
export interface PlatformOverview {
  product: string;
  mode: "hosted" | "onprem";
  version: string;
  universities: number;
  active: number;
  suspended: number;
  renewals_due: number;
  new_enquiries: number;
  database: string;
  cname_target: string;
  public_ips: string[];
  platform_domains: string[];
}
export type Plan = "starter" | "standard" | "enterprise";
export interface Enquiry {
  id: number; name: string; email: string; phone: string; institution: string; website: string;
  students: number | null; plan: Plan; deployment: "hosted" | "onprem"; message: string;
  status: "new" | "contacted" | "won" | "closed"; university: number | null; created_at: string;
}
export interface Onboarded {
  university: PlatformUniversity;
  admin: { email: string; one_time_password: string | null };
}
