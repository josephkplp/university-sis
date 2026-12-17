/**
 * The single API layer (RTK Query). Every request carries the signed-in token
 * and the `X-University` header; a 401 triggers one silent token refresh.
 */
import { createApi, fetchBaseQuery, type BaseQueryFn } from "@reduxjs/toolkit/query/react";
import { signedOut, tokenRefreshed } from "../app/authSlice";
import { config } from "../lib/config";
import type {
  ApprovalRequest, AssignmentItem, DnsCheck, Onboarded, Operator, PlatformOverview, PlatformUniversity, SetupState,
  SiteInfo, AssignmentRow, Channel, ClearanceInfo, DegreeClass, DocRequest, Flow,
  GradeBand, IssuedDoc, Invoice, LogRow, MyStudent, Notice, Offering, OrgLevel, OrgUnit, Paged, Payment,
  PermissionInfo, Profile, Programme, Reference, RegistrationRow, Resource, ResultRow, Role, Rule, Semester,
  CoordinationOptions, CoordinationProgress, ModuleInfo, Progress, SettingInfo, StudentRow, Submission, TicketItem, Transcript, UserRow, WorkBlock, ApplicationRow, OfferInfo, PlanningView, TimetableRow, UniversityAdmin, Enquiry, StaffRow,
} from "./types";

export const API_URL: string = config.apiUrl;

interface AuthShape {
  auth: { access: string | null; refresh: string | null; university: string };
}

const rawQuery = fetchBaseQuery({
  baseUrl: API_URL,
  prepareHeaders: (headers, { getState }) => {
    const { access, university } = (getState() as AuthShape).auth;
    if (access) headers.set("Authorization", `Bearer ${access}`);
    // On a university's own domain the address picks the university; the key is only for shared addresses.
    if (config.tenantMode === "key") headers.set("X-University", university);
    return headers;
  },
});

/** Wraps the base query: on 401, try the refresh token once, then retry. */
const baseQuery: BaseQueryFn = async (args, api, extra) => {
  let result = await rawQuery(args, api, extra);
  const { refresh } = (api.getState() as AuthShape).auth;
  if (result.error?.status === 401 && refresh) {
    const renewed = await rawQuery(
      { url: "/auth/refresh/", method: "POST", body: { refresh } }, api, extra,
    );
    const data = renewed.data as { access?: string } | undefined;
    if (data?.access) {
      api.dispatch(tokenRefreshed(data.access));
      result = await rawQuery(args, api, extra);
    } else {
      api.dispatch(signedOut());
    }
  }
  return result;
};

/** Lists may come paginated (`{results}`) or plain; this returns the array. */
const rows = <T,>(data: Paged<T> | T[]): T[] => (Array.isArray(data) ? data : data.results);

type Body = Record<string, unknown>;
const post = (url: string, body?: Body) => ({ url, method: "POST", body });

export const api = createApi({
  reducerPath: "api",
  baseQuery,
  tagTypes: ["Me", "Structure", "Roles", "Settings", "Flows", "Rules", "Approvals", "Students",
    "Courses", "Fees", "Results", "Notices", "Grading", "Learning", "Documents", "Tickets", "Channels",
    "Setup", "Platform", "People", "Admissions", "Offer"],
  endpoints: (b) => ({
    // What this address is (university, Platform Console or install screen). The
    // argument is the university key, so changing the key asks again.
    site: b.query<SiteInfo, string>({ query: () => "/site/" }),
    install: b.mutation<{ university: string; admin_email: string }, Body>({ query: (body) => post("/install/", body) }),

    // First-run setup wizard
    setup: b.query<SetupState, void>({ query: () => "/setup/", providesTags: ["Setup"] }),
    saveSetupStep: b.mutation<SetupState, { key: string; answers: Record<string, unknown> }>({
      query: ({ key, answers }) => post(`/setup/steps/${key}/`, { answers }),
      invalidatesTags: ["Setup", "Me", "Settings", "Structure", "Flows", "Grading"],
    }),
    finishSetup: b.mutation<SetupState, void>({ query: () => post("/setup/finish/"), invalidatesTags: ["Setup", "Me"] }),
    reopenSetup: b.mutation<SetupState, void>({ query: () => post("/setup/reopen/"), invalidatesTags: ["Setup", "Me"] }),
    setupDns: b.query<DnsCheck[], void>({ query: () => "/setup/dns/" }),

    // Platform Console (University SIS team)
    operatorLogin: b.mutation<{ access: string; refresh: string; user: Operator }, { email: string; password: string }>({
      query: (body) => post("/auth/login/", body),
    }),
    operatorMe: b.query<Operator, void>({ query: () => "/me/" }),
    platformOverview: b.query<PlatformOverview, void>({ query: () => "/platform/overview/", providesTags: ["Platform"] }),
    platformUniversities: b.query<PlatformUniversity[], void>({
      query: () => "/platform/universities/", providesTags: ["Platform"],
    }),
    onboardUniversity: b.mutation<Onboarded, Body>({
      query: (body) => post("/platform/universities/", body), invalidatesTags: ["Platform"],
    }),
    updateUniversity: b.mutation<PlatformUniversity, { id: number } & Body>({
      query: ({ id, ...body }) => ({ url: `/platform/universities/${id}/`, method: "PATCH", body }),
      invalidatesTags: ["Platform"],
    }),
    addDomain: b.mutation<PlatformUniversity, { id: number; domain: string; make_primary: boolean }>({
      query: ({ id, ...body }) => post(`/platform/universities/${id}/domains/`, body), invalidatesTags: ["Platform"],
    }),
    removeDomain: b.mutation<PlatformUniversity, number>({
      query: (id) => ({ url: `/platform/domains/${id}/`, method: "DELETE" }), invalidatesTags: ["Platform"],
    }),
    checkDomain: b.query<DnsCheck, number>({ query: (id) => `/platform/domains/${id}/check/` }),
    sendEnquiry: b.mutation<{ detail: string }, Body>({ query: (body) => post("/enquiries/", body) }),
    enquiries: b.query<Enquiry[], void>({ query: () => "/platform/enquiries/", providesTags: ["Platform"] }),
    updateEnquiry: b.mutation<Enquiry, { id: number; status: Enquiry["status"] }>({
      query: ({ id, ...body }) => ({ url: `/platform/enquiries/${id}/`, method: "PATCH", body }), invalidatesTags: ["Platform"],
    }),
    universityAdmins: b.query<UniversityAdmin[], number>({
      query: (id) => `/platform/universities/${id}/admins/`, providesTags: ["Platform"],
    }),
    addUniversityAdmin: b.mutation<{ email: string; one_time_password: string | null }, { id: number } & Body>({
      query: ({ id, ...body }) => post(`/platform/universities/${id}/admins/`, body), invalidatesTags: ["Platform"],
    }),
    resetUniversityAdmin: b.mutation<{ email: string; one_time_password: string }, { id: number; user: number }>({
      query: ({ id, user }) => post(`/platform/universities/${id}/admins/${user}/reset/`), invalidatesTags: ["Platform"],
    }),

    login: b.mutation<
      { access: string; refresh: string; user: Profile },
      { email: string; password: string }
    >({ query: (body) => post("/auth/login/", body) }),
    googleLogin: b.mutation<{ access: string; refresh: string; user: Profile }, { id_token: string }>({
      query: (body) => post("/auth/google/", body),
    }),
    me: b.query<Profile, void>({ query: () => "/me/", providesTags: ["Me"] }),
    changePassword: b.mutation<void, { old_password: string; new_password: string }>({
      query: (body) => post("/auth/change-password/", body),
    }),

    // Structure
    orgLevels: b.query<OrgLevel[], void>({
      query: () => "/org-levels/", transformResponse: rows<OrgLevel>, providesTags: ["Structure"],
    }),
    addLevel: b.mutation<void, Body>({ query: (body) => post("/org-levels/", body), invalidatesTags: ["Structure"] }),
    orgTree: b.query<OrgUnit[], void>({ query: () => "/org-units/tree/", providesTags: ["Structure"] }),
    orgUnits: b.query<OrgUnit[], void>({
      query: () => "/org-units/", transformResponse: rows<OrgUnit>, providesTags: ["Structure"],
    }),
    addUnit: b.mutation<void, Body>({ query: (body) => post("/org-units/", body), invalidatesTags: ["Structure"] }),
    programmes: b.query<Programme[], void>({
      query: () => "/programmes/", transformResponse: rows<Programme>, providesTags: ["Structure"],
    }),
    addProgramme: b.mutation<void, Body>({ query: (body) => post("/programmes/", body), invalidatesTags: ["Structure"] }),
    semesters: b.query<Semester[], void>({
      query: () => "/semesters/", transformResponse: rows<Semester>, providesTags: ["Structure"],
    }),

    // Roles and people
    roles: b.query<Role[], void>({ query: () => "/roles/", transformResponse: rows<Role>, providesTags: ["Roles"] }),
    permissionCatalogue: b.query<PermissionInfo[], void>({ query: () => "/permissions/" }),
    updateRole: b.mutation<void, { id: number; name?: string; permissions?: string[] }>({
      query: ({ id, ...body }) => ({ url: `/roles/${id}/`, method: "PATCH", body }), invalidatesTags: ["Roles"],
    }),
    addRole: b.mutation<void, Body>({ query: (body) => post("/roles/", body), invalidatesTags: ["Roles"] }),
    assignments: b.query<AssignmentRow[], void>({
      query: () => "/role-assignments/", transformResponse: rows<AssignmentRow>, providesTags: ["Roles"],
    }),
    addAssignment: b.mutation<void, Body>({
      query: (body) => post("/role-assignments/", body), invalidatesTags: ["Roles", "Me"],
    }),
    removeAssignment: b.mutation<void, number>({
      query: (id) => ({ url: `/role-assignments/${id}/`, method: "DELETE" }), invalidatesTags: ["Roles"],
    }),
    delegate: b.mutation<void, { id: number; to_user: number; ends_on: string }>({
      query: ({ id, ...body }) => post(`/role-assignments/${id}/delegate/`, body), invalidatesTags: ["Roles"],
    }),
    users: b.query<UserRow[], void>({ query: () => "/users/", transformResponse: rows<UserRow>, providesTags: ["People"] }),
    addUser: b.mutation<UserRow, Body>({ query: (body) => post("/users/", body), invalidatesTags: ["People"] }),
    updateUser: b.mutation<UserRow, { id: number } & Body>({
      query: ({ id, ...body }) => ({ url: `/users/${id}/`, method: "PATCH", body }), invalidatesTags: ["People"],
    }),

    // Staff
    staff: b.query<StaffRow[], void>({ query: () => "/staff/", transformResponse: rows<StaffRow>, providesTags: ["People"] }),
    enrolStaff: b.mutation<{ staff: StaffRow; one_time_password: string | null }, Body>({
      query: (body) => post("/staff/enrol/", body), invalidatesTags: ["People", "Roles"],
    }),

    // Admissions
    applications: b.query<ApplicationRow[], void>({
      query: () => "/applications/", transformResponse: rows<ApplicationRow>, providesTags: ["Admissions"],
    }),
    addApplication: b.mutation<ApplicationRow, Body>({
      query: (body) => post("/applications/", body), invalidatesTags: ["Admissions"],
    }),
    offerLetter: b.query<{ text: string }, number>({ query: (id) => `/applications/${id}/offer-letter/` }),
    setCondition: b.mutation<ApplicationRow, { id: number; condition: string; met: boolean }>({
      query: ({ id, ...body }) => post(`/applications/${id}/condition/`, body), invalidatesTags: ["Admissions", "Offer"],
    }),
    myOffer: b.query<OfferInfo, void>({ query: () => "/me/offer/", providesTags: ["Offer"] }),
    acceptOffer: b.mutation<unknown, void>({ query: () => post("/me/offer/", {}), invalidatesTags: ["Offer", "Admissions"] }),
    decideApplication: b.mutation<{ student_number?: string }, { id: number; verb: "admit" | "reject"; note?: string; password?: string | null }>({
      query: ({ id, verb, ...body }) => post(`/applications/${id}/${verb}/`, body),
      invalidatesTags: ["Admissions", "Students", "People"],
    }),

    // Settings, approvals, automation
    settings: b.query<Record<string, SettingInfo>, void>({ query: () => "/settings/", providesTags: ["Settings"] }),
    saveSettings: b.mutation<void, Body>({
      query: (body) => ({ url: "/settings/", method: "PATCH", body }), invalidatesTags: ["Settings"],
    }),
    flows: b.query<Flow[], void>({ query: () => "/approval-flows/", transformResponse: rows<Flow>, providesTags: ["Flows"] }),
    saveFlow: b.mutation<void, Flow>({
      query: ({ id, ...body }) => ({ url: `/approval-flows/${id}/`, method: "PUT", body }), invalidatesTags: ["Flows"],
    }),
    inbox: b.query<ApprovalRequest[], void>({ query: () => "/approval-requests/inbox/", providesTags: ["Approvals"] }),
    myRequests: b.query<ApprovalRequest[], void>({
      query: () => "/approval-requests/", transformResponse: rows<ApprovalRequest>, providesTags: ["Approvals"],
    }),
    decide: b.mutation<void, { id: number; verb: "approve" | "reject"; note: string }>({
      query: ({ id, verb, note }) => post(`/approval-requests/${id}/${verb}/`, { note }),
      invalidatesTags: ["Approvals", "Results", "Students", "Courses"],
    }),
    rules: b.query<Rule[], void>({ query: () => "/automation-rules/", transformResponse: rows<Rule>, providesTags: ["Rules"] }),
    toggleRule: b.mutation<void, { id: number; is_enabled: boolean }>({
      query: ({ id, ...body }) => ({ url: `/automation-rules/${id}/`, method: "PATCH", body }), invalidatesTags: ["Rules"],
    }),
    automationLogs: b.query<LogRow[], void>({
      query: () => "/automation-logs/", transformResponse: rows<LogRow>, providesTags: ["Rules"],
    }),
    notices: b.query<Notice[], void>({ query: () => "/me/notifications/", providesTags: ["Notices"] }),

    // Students, courses, marks
    students: b.query<StudentRow[], void>({
      query: () => "/students/", transformResponse: rows<StudentRow>, providesTags: ["Students"],
    }),
    requestDeenrol: b.mutation<void, { id: number; reason: string }>({
      query: ({ id, reason }) => post(`/students/${id}/deenrol/`, { reason }), invalidatesTags: ["Approvals"],
    }),
    myStudent: b.query<MyStudent, void>({ query: () => "/me/student/", providesTags: ["Students"] }),
    saveMyPhone: b.mutation<void, { phone: string }>({
      query: (body) => ({ url: "/me/student/", method: "PATCH", body }), invalidatesTags: ["Students"],
    }),
    confirmBiodata: b.mutation<void, void>({
      query: () => post("/me/student/confirm-biodata/"), invalidatesTags: ["Students"],
    }),
    requestProgrammeChange: b.mutation<void, { programme: number; reason: string }>({
      query: (body) => post("/me/student/programme-change/", body), invalidatesTags: ["Approvals"],
    }),
    offerings: b.query<Offering[], number | void>({
      query: (semester) => `/offerings/${semester ? `?semester=${semester}` : ""}`,
      transformResponse: rows<Offering>, providesTags: ["Courses"],
    }),
    /** Courses the signed-in lecturer teaches (optionally in one term). */
    myTeaching: b.query<Offering[], number | void>({
      query: (semester) => `/offerings/?mine=1${semester ? `&semester=${semester}` : ""}`,
      transformResponse: rows<Offering>, providesTags: ["Courses"],
    }),
    planning: b.query<PlanningView, void>({ query: () => "/planning/", providesTags: ["Courses"] }),
    planLecturer: b.mutation<Offering, { offering: number; staff: number | null }>({
      query: ({ offering, staff }) => ({ url: `/planning/offerings/${offering}/lecturer/`, method: "PUT", body: { staff } }), invalidatesTags: ["Courses"],
    }),
    planAddSlot: b.mutation<unknown, { offering: number; weekday: number; start_time: string; end_time: string; venue: string }>({
      query: ({ offering, ...body }) => post(`/planning/offerings/${offering}/slots/`, body), invalidatesTags: ["Courses"],
    }),
    planRemoveSlot: b.mutation<void, number>({ query: (id) => ({ url: `/planning/slots/${id}/`, method: "DELETE" }), invalidatesTags: ["Courses"] }),
    myTimetable: b.query<TimetableRow[], void>({ query: () => "/me/timetable/", providesTags: ["Courses"] }),
    register: b.mutation<void, { offering: number; kind: string }>({
      query: ({ offering, kind }) => post(`/offerings/${offering}/register/`, { kind }), invalidatesTags: ["Courses", "Fees"],
    }),
    myRegistrations: b.query<RegistrationRow[], void>({ query: () => "/me/registrations/", providesTags: ["Courses"] }),
    dropRegistration: b.mutation<RegistrationRow, { id: number; reason?: string }>({
      query: ({ id, reason }) => post(`/registrations/${id}/drop/`, { reason: reason ?? "" }), invalidatesTags: ["Courses"],
    }),
    answerAssignment: b.mutation<RegistrationRow, { id: number; accept: boolean }>({
      query: ({ id, accept }) => post(`/registrations/${id}/${accept ? "accept" : "decline"}/`), invalidatesTags: ["Courses", "Fees"],
    }),
    modules: b.query<ModuleInfo[], void>({ query: () => "/modules/", providesTags: ["Settings"] }),
    saveModules: b.mutation<ModuleInfo[], string[]>({
      query: (enabled) => ({ url: "/modules/", method: "PUT", body: { enabled } }), invalidatesTags: ["Settings", "Me"],
    }),
    myProgress: b.query<Progress, void>({ query: () => "/me/progress/", providesTags: ["Courses"] }),
    coordinationProgress: b.query<CoordinationProgress, number>({ query: (p) => `/coordination/progress/?programme=${p}`, providesTags: ["Courses"] }),
    uploadModules: b.mutation<{ saved: number }, { programme: number; modules: { code: string; stage: number; is_core: boolean; offered_terms: number[] }[] }>({
      query: (body) => post("/coordination/curriculum/", body), invalidatesTags: ["Courses"],
    }),
    proposeCourses: b.mutation<{ students: number; assigned: number; skipped: number }, { programme: number }>({
      query: (body) => post("/coordination/propose/", body), invalidatesTags: ["Courses"],
    }),
    coordinationQueue: b.query<RegistrationRow[], void>({ query: () => "/registrations/pending/", providesTags: ["Courses"] }),
    coordinationOptions: b.query<CoordinationOptions, void>({ query: () => "/coordination/options/", providesTags: ["Courses"] }),
    assignCourses: b.mutation<{ assigned: number; skipped: number }, { offerings: number[]; programme: number; kind?: string }>({
      query: (body) => post("/coordination/assign/", body), invalidatesTags: ["Courses"],
    }),
    decideRegistration: b.mutation<RegistrationRow, { id: number; action: "approve" | "reject" | "approve-drop" | "reject-drop"; note?: string }>({
      query: ({ id, action, note }) => post(`/registrations/${id}/${action}/`, { note: note ?? "" }), invalidatesTags: ["Courses"],
    }),
    offeringRegistrations: b.query<RegistrationRow[], number>({
      query: (offering) => `/registrations/?offering=${offering}`,
      transformResponse: rows<RegistrationRow>, providesTags: ["Courses"],
    }),
    offeringResults: b.query<ResultRow[], number>({
      query: (offering) => `/results/?offering=${offering}`,
      transformResponse: rows<ResultRow>, providesTags: ["Results"],
    }),
    enterMarks: b.mutation<void, { registration: number; coursework: number; exam: number }>({
      query: ({ registration, ...body }) => ({ url: `/registrations/${registration}/marks/`, method: "PUT", body }),
      invalidatesTags: ["Results"],
    }),
    submitResult: b.mutation<void, number>({
      query: (id) => post(`/results/${id}/submit/`), invalidatesTags: ["Results", "Approvals"],
    }),
    transcript: b.query<Transcript, void>({ query: () => "/me/transcript/", providesTags: ["Results"] }),

    // Fees
    myInvoices: b.query<Invoice[], void>({ query: () => "/me/invoices/", providesTags: ["Fees"] }),
    invoices: b.query<Invoice[], void>({
      query: () => "/invoices/", transformResponse: rows<Invoice>, providesTags: ["Fees"],
    }),
    recordPayment: b.mutation<void, { id: number; amount: string; method: string; reference: string }>({
      query: ({ id, ...body }) => post(`/invoices/${id}/payments/`, body), invalidatesTags: ["Fees", "Courses"],
    }),
    issueInvoices: b.mutation<{ created: number }, { semester: number }>({
      query: (body) => post("/invoices/issue/", body), invalidatesTags: ["Fees"],
    }),

    // Grading (registrar)
    gradeBands: b.query<GradeBand[], void>({
      query: () => "/grade-bands/", transformResponse: rows<GradeBand>, providesTags: ["Grading"],
    }),
    replaceGradeBands: b.mutation<GradeBand[], GradeBand[]>({
      query: (bands) => ({ url: "/grade-bands/replace/", method: "PUT", body: { bands } }), invalidatesTags: ["Grading"],
    }),
    degreeClasses: b.query<DegreeClass[], void>({
      query: () => "/degree-classes/", transformResponse: rows<DegreeClass>, providesTags: ["Grading"],
    }),
    replaceDegreeClasses: b.mutation<DegreeClass[], DegreeClass[]>({
      query: (classes) => ({ url: "/degree-classes/replace/", method: "PUT", body: { classes } }), invalidatesTags: ["Grading"],
    }),

    // PRN payments
    choosePlan: b.mutation<Invoice, { invoice: number; plan: string }>({
      query: ({ invoice, plan }) => post(`/me/invoices/${invoice}/plan/`, { plan }), invalidatesTags: ["Fees"],
    }),
    generatePrn: b.mutation<Reference, { invoice: number; amount?: string }>({
      query: ({ invoice, amount }) => post(`/me/invoices/${invoice}/prn/`, amount ? { amount } : {}), invalidatesTags: ["Fees"],
    }),
    sandboxPay: b.mutation<Payment, string>({
      query: (prn) => post(`/me/prn/${prn}/sandbox-pay/`), invalidatesTags: ["Fees", "Courses", "Notices"],
    }),
    paymentInfo: b.query<{ instructions: string; plans: { code: string; label: string }[] }, void>({ query: () => "/me/payment-info/" }),
    recordByPrn: b.mutation<Payment, { prn: string; amount: string; method: string; reference: string }>({
      query: (body) => post("/payments/by-prn/", body), invalidatesTags: ["Fees", "Courses"],
    }),
    channels: b.query<Channel[], void>({
      query: () => "/payment-channels/", transformResponse: rows<Channel>, providesTags: ["Channels"],
    }),
    addChannel: b.mutation<Channel, { name: string; kind: string }>({
      query: (body) => post("/payment-channels/", body), invalidatesTags: ["Channels"],
    }),
    revokeChannel: b.mutation<void, number>({
      query: (id) => ({ url: `/payment-channels/${id}/`, method: "DELETE" }), invalidatesTags: ["Channels"],
    }),

    // Learning
    myWork: b.query<WorkBlock[], void>({ query: () => "/me/work/", providesTags: ["Learning"] }),
    submitWork: b.mutation<Submission, { id: number; text: string; url: string }>({
      query: ({ id, ...body }) => post(`/assignments/${id}/submit/`, body), invalidatesTags: ["Learning"],
    }),
    resources: b.query<Resource[], number>({
      query: (offering) => `/resources/?offering=${offering}`, transformResponse: rows<Resource>, providesTags: ["Learning"],
    }),
    addResource: b.mutation<void, Body>({ query: (body) => post("/resources/", body), invalidatesTags: ["Learning"] }),
    deleteResource: b.mutation<void, number>({
      query: (id) => ({ url: `/resources/${id}/`, method: "DELETE" }), invalidatesTags: ["Learning"],
    }),
    assignmentsOf: b.query<AssignmentItem[], number>({
      query: (offering) => `/assignments/?offering=${offering}`, transformResponse: rows<AssignmentItem>, providesTags: ["Learning"],
    }),
    addAssignment2: b.mutation<void, Body>({ query: (body) => post("/assignments/", body), invalidatesTags: ["Learning"] }),
    submissionsOf: b.query<Submission[], number>({
      query: (id) => `/assignments/${id}/submissions/`, providesTags: ["Learning"],
    }),
    markSubmission: b.mutation<void, { id: number; score: string; feedback: string }>({
      query: ({ id, ...body }) => post(`/submissions/${id}/mark/`, body), invalidatesTags: ["Learning"],
    }),

    // Documents and clearance
    myClearance: b.query<ClearanceInfo, void>({ query: () => "/me/clearance/", providesTags: ["Documents", "Fees"] }),
    myDocRequests: b.query<DocRequest[], void>({ query: () => "/me/document-requests/", providesTags: ["Documents"] }),
    requestDoc: b.mutation<DocRequest, { kind: string; delivery: string; address?: string }>({
      query: (body) => post("/me/document-requests/", body), invalidatesTags: ["Documents", "Approvals"],
    }),
    createResultsStatement: b.mutation<IssuedDoc, void>({
      query: () => post("/me/results-statement/", {}), invalidatesTags: ["Documents"],
    }),
    documentPreview: b.query<{ text: string; signatory: string; footer: string }, string>({ query: (kind) => `/documents/preview/?kind=${kind}` }),
    myDocuments: b.query<IssuedDoc[], void>({ query: () => "/me/documents/", providesTags: ["Documents"] }),
    docDesk: b.query<DocRequest[], string | void>({
      query: (status) => `/document-requests/${status ? `?status=${status}` : ""}`,
      transformResponse: rows<DocRequest>, providesTags: ["Documents"],
    }),
    advanceDoc: b.mutation<void, { id: number; status: string; tracking_ref?: string; note?: string }>({
      query: ({ id, ...body }) => post(`/document-requests/${id}/advance/`, body), invalidatesTags: ["Documents"],
    }),
    clearanceOf: b.query<ClearanceInfo, number>({ query: (student) => `/clearance/?student=${student}`, providesTags: ["Documents"] }),
    setClearance: b.mutation<void, { student: number; item: string; cleared: boolean; note: string }>({
      query: (body) => post("/clearance/set/", body), invalidatesTags: ["Documents"],
    }),

    // Help desk
    myTickets: b.query<TicketItem[], void>({ query: () => "/me/tickets/", providesTags: ["Tickets"] }),
    openTicket: b.mutation<TicketItem, { category: string; subject: string; body: string }>({
      query: (body) => post("/me/tickets/", body), invalidatesTags: ["Tickets"],
    }),
    studentReply: b.mutation<TicketItem, { id: number; body: string }>({
      query: ({ id, body }) => post(`/me/tickets/${id}/reply/`, { body }), invalidatesTags: ["Tickets"],
    }),
    ticketQueue: b.query<TicketItem[], string | void>({
      query: (filter) => `/tickets/${filter ? `?${filter}` : ""}`, transformResponse: rows<TicketItem>, providesTags: ["Tickets"],
    }),
    staffReply: b.mutation<TicketItem, { id: number; body: string; close: boolean }>({
      query: ({ id, ...body }) => post(`/tickets/${id}/reply/`, body), invalidatesTags: ["Tickets"],
    }),
  }),
});

export const {
  useSiteQuery, useInstallMutation,
  useSetupQuery, useSaveSetupStepMutation, useFinishSetupMutation, useReopenSetupMutation, useSetupDnsQuery,
  useOperatorLoginMutation, useOperatorMeQuery, usePlatformOverviewQuery, usePlatformUniversitiesQuery,
  useOnboardUniversityMutation, useUpdateUniversityMutation, useAddDomainMutation, useRemoveDomainMutation,
  useLazyCheckDomainQuery, useSendEnquiryMutation, useEnquiriesQuery, useUpdateEnquiryMutation, useUniversityAdminsQuery, useAddUniversityAdminMutation, useResetUniversityAdminMutation,
  useLoginMutation, useGoogleLoginMutation, useMeQuery, useChangePasswordMutation,
  useOrgLevelsQuery, useAddLevelMutation, useOrgTreeQuery, useOrgUnitsQuery, useAddUnitMutation,
  useProgrammesQuery, useAddProgrammeMutation, useSemestersQuery,
  useRolesQuery, usePermissionCatalogueQuery, useUpdateRoleMutation, useAddRoleMutation,
  useAssignmentsQuery, useAddAssignmentMutation, useRemoveAssignmentMutation, useDelegateMutation,
  useUsersQuery, useAddUserMutation, useUpdateUserMutation, useStaffQuery, useEnrolStaffMutation,
  useApplicationsQuery, useOfferLetterQuery, useSetConditionMutation, useMyOfferQuery, useAcceptOfferMutation, useAddApplicationMutation, useDecideApplicationMutation,
  useDocumentPreviewQuery, useSettingsQuery, useSaveSettingsMutation, useFlowsQuery, useSaveFlowMutation,
  useInboxQuery, useMyRequestsQuery, useDecideMutation, useRulesQuery, useToggleRuleMutation,
  useAutomationLogsQuery, useNoticesQuery,
  useStudentsQuery, useRequestDeenrolMutation, useMyStudentQuery, useSaveMyPhoneMutation,
  useConfirmBiodataMutation, useRequestProgrammeChangeMutation,
  usePlanningQuery, usePlanLecturerMutation, usePlanAddSlotMutation, usePlanRemoveSlotMutation, useMyTimetableQuery, useOfferingsQuery, useMyTeachingQuery, useRegisterMutation, useMyRegistrationsQuery, useDropRegistrationMutation,
  useOfferingRegistrationsQuery, useOfferingResultsQuery, useEnterMarksMutation, useSubmitResultMutation,
  useTranscriptQuery, useMyInvoicesQuery, useInvoicesQuery, useRecordPaymentMutation, useIssueInvoicesMutation,
  useGradeBandsQuery, useReplaceGradeBandsMutation, useDegreeClassesQuery, useReplaceDegreeClassesMutation,
  useGeneratePrnMutation, useChoosePlanMutation, useSandboxPayMutation, usePaymentInfoQuery, useRecordByPrnMutation,
  useChannelsQuery, useAddChannelMutation, useRevokeChannelMutation,
  useMyWorkQuery, useSubmitWorkMutation, useResourcesQuery, useAddResourceMutation, useDeleteResourceMutation,
  useAssignmentsOfQuery, useAddAssignment2Mutation, useSubmissionsOfQuery, useMarkSubmissionMutation,
  useModulesQuery, useSaveModulesMutation, useMyProgressQuery, useCoordinationProgressQuery, useUploadModulesMutation, useProposeCoursesMutation, useAnswerAssignmentMutation, useCoordinationQueueQuery, useCoordinationOptionsQuery, useAssignCoursesMutation, useDecideRegistrationMutation,
  useMyClearanceQuery, useMyDocRequestsQuery, useRequestDocMutation, useCreateResultsStatementMutation, useMyDocumentsQuery, useDocDeskQuery,
  useAdvanceDocMutation, useClearanceOfQuery, useSetClearanceMutation,
  useMyTicketsQuery, useOpenTicketMutation, useStudentReplyMutation, useTicketQueueQuery, useStaffReplyMutation,
} = api;

/** Turn an API error into a sentence for the user. */
export function errorText(error: unknown): string {
  const e = error as { data?: { detail?: string } & Record<string, unknown>; status?: number | string };
  if (e?.data?.detail) return String(e.data.detail);
  if (e?.data && typeof e.data === "object") {
    const first = Object.entries(e.data)[0];
    if (first) return `${first[0]}: ${Array.isArray(first[1]) ? first[1].join(" ") : String(first[1])}`;
  }
  if (e?.status === "FETCH_ERROR") return "Cannot reach the server. It may be waking up; try again in a moment.";
  return "Something went wrong. Please try again.";
}
