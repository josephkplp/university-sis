/**
 * The single API layer (RTK Query). Every request carries the signed-in token
 * and the `X-University` header; a 401 triggers one silent token refresh.
 */
import { createApi, fetchBaseQuery, type BaseQueryFn } from "@reduxjs/toolkit/query/react";
import { signedOut, tokenRefreshed } from "../app/authSlice";
import type {
  ApprovalRequest, AssignmentRow, Flow, Invoice, LogRow, MyStudent, Notice, Offering, OrgLevel,
  OrgUnit, Paged, PermissionInfo, Profile, Programme, RegistrationRow, ResultRow, Role, Rule,
  Semester, SettingInfo, StudentRow, Transcript, UserRow,
} from "./types";

export const API_URL: string = import.meta.env.VITE_API_URL ?? "http://localhost:8000/api";

interface AuthShape {
  auth: { access: string | null; refresh: string | null; university: string };
}

const rawQuery = fetchBaseQuery({
  baseUrl: API_URL,
  prepareHeaders: (headers, { getState }) => {
    const { access, university } = (getState() as AuthShape).auth;
    if (access) headers.set("Authorization", `Bearer ${access}`);
    headers.set("X-University", university);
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
    "Courses", "Fees", "Results", "Notices"],
  endpoints: (b) => ({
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
    users: b.query<UserRow[], void>({ query: () => "/users/", transformResponse: rows<UserRow> }),
    addUser: b.mutation<void, Body>({ query: (body) => post("/users/", body) }),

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
    register: b.mutation<void, { offering: number; kind: string }>({
      query: ({ offering, kind }) => post(`/offerings/${offering}/register/`, { kind }), invalidatesTags: ["Courses", "Fees"],
    }),
    myRegistrations: b.query<RegistrationRow[], void>({ query: () => "/me/registrations/", providesTags: ["Courses"] }),
    dropRegistration: b.mutation<void, number>({
      query: (id) => post(`/registrations/${id}/drop/`), invalidatesTags: ["Courses"],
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
  }),
});

export const {
  useLoginMutation, useGoogleLoginMutation, useMeQuery, useChangePasswordMutation,
  useOrgLevelsQuery, useAddLevelMutation, useOrgTreeQuery, useOrgUnitsQuery, useAddUnitMutation,
  useProgrammesQuery, useAddProgrammeMutation, useSemestersQuery,
  useRolesQuery, usePermissionCatalogueQuery, useUpdateRoleMutation, useAddRoleMutation,
  useAssignmentsQuery, useAddAssignmentMutation, useRemoveAssignmentMutation, useDelegateMutation,
  useUsersQuery, useAddUserMutation,
  useSettingsQuery, useSaveSettingsMutation, useFlowsQuery, useSaveFlowMutation,
  useInboxQuery, useMyRequestsQuery, useDecideMutation, useRulesQuery, useToggleRuleMutation,
  useAutomationLogsQuery, useNoticesQuery,
  useStudentsQuery, useRequestDeenrolMutation, useMyStudentQuery, useSaveMyPhoneMutation,
  useConfirmBiodataMutation, useRequestProgrammeChangeMutation,
  useOfferingsQuery, useRegisterMutation, useMyRegistrationsQuery, useDropRegistrationMutation,
  useOfferingRegistrationsQuery, useOfferingResultsQuery, useEnterMarksMutation, useSubmitResultMutation,
  useTranscriptQuery, useMyInvoicesQuery, useInvoicesQuery, useRecordPaymentMutation, useIssueInvoicesMutation,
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
