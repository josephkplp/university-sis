# API reference (summary)

All endpoints are under `/api/`. Send `Authorization: Bearer <access token>` and, when the API is
served on one address for all universities, `X-University: <university key>`.
Errors return `{"detail": "...", "code": "..."}`.

## Authentication

| Method | Path | Purpose |
| --- | --- | --- |
| POST | `/auth/login/` | Email + password. Returns `access`, `refresh`, `user`. |
| POST | `/auth/google/` | Google ID token (`id_token`). Invite-only. |
| POST | `/auth/refresh/` | New access token from a refresh token. |
| POST | `/auth/change-password/` | Change own password. |
| GET | `/me/` | Profile, current assignments, permissions and scopes. |

## Structure and people

| Path | Notes |
| --- | --- |
| `/org-levels/`, `/org-units/`, `/org-units/tree/` | The university's hierarchy. |
| `/programmes/`, `/semesters/` (`POST /semesters/{id}/set-current/`) | |
| `/staff/`, `/students/` | Limited to the caller's scope. |
| `/applications/` (`POST .../admit/`, `.../reject/`) | Admissions. Admitting creates the login and student, then runs automation. |
| `/users/` | Needs `users.manage`. |
| `/roles/`, `/permissions/`, `/role-assignments/` (`POST .../delegate/`) | Roles and who holds them where. |

## Student self-service

`/me/student/` (PATCH phone), `/me/student/confirm-biodata/`, `/me/student/programme-change/` (creates an approval request),
`/me/registrations/`, `/me/results/`, `/me/transcript/`, `/me/invoices/`, `/me/notifications/`.

## Courses and results

`/courses/`, `/curriculum/`, `/offerings/` (`POST .../register/` with `kind`), `/timetable-slots/`,
`/registrations/` (`POST .../drop/`), `PUT /registrations/{id}/marks/`, `/results/` (`POST .../submit/`),
`/grade-bands/`, `GET /students/{id}/transcript/`.

## Fees

`/fee-categories/`, `/fee-structures/`, `/invoices/` (`POST /invoices/issue/`, `POST /invoices/{id}/payments/`).

## Configuration

| Path | Purpose |
| --- | --- |
| `GET/PATCH /settings/` | The university's rules (marks limits, clearance percent, registration kinds, number format). |
| `/approval-flows/`, `GET /approval-actions/` | Approval chains. |
| `/approval-requests/` (`inbox/`, `POST .../approve/`, `.../reject/`, `.../cancel/`) | Deciding requests. |
| `/automation-rules/`, `/automation-logs/`, `GET /automation-catalogue/` | Automation. |

## Permission codes

| Code | Meaning |
| --- | --- |
| `structure.manage` | Change the hierarchy, programmes and courses within scope |
| `staff.view`, `students.view`, `students.manage` | See / change people within scope |
| `admissions.manage` | Review applications |
| `marks.enter`, `marks.override` | Enter own marks / enter or correct marks within scope |
| `results.view` | See results and transcripts within scope |
| `fees.view`, `fees.manage`, `payments.record` | See, set up and record fees |
| `requests.create`, `approvals.act` | Start requests; decide approval steps |
| `users.manage`, `roles.manage`, `settings.manage` | University administration |
