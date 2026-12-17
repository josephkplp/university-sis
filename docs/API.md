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
| `/staff/`, `/students/` | Limited to the caller's scope. Each row carries its `faculty` and `faculty_name` (the top-level unit). |
| `POST /staff/enrol/` | Needs `users.manage`. Creates the login, the staff record (next staff number) and optionally a role assignment; returns `{staff, one_time_password}` (the password is `null` for Google Workspace sign-in). |
| `/applications/` (`POST .../admit/`, `.../reject/`) | Admissions. Admitting creates the login and student, then runs automation. |
| `/users/` | Needs `users.manage`. |
| `/roles/`, `/permissions/`, `/role-assignments/` (`POST .../delegate/`) | Roles and who holds them where. |

## Student self-service

`/me/student/` (PATCH phone), `/me/student/confirm-biodata/`, `/me/student/programme-change/` (creates an approval request),
`/me/registrations/`, `/me/results/`, `/me/transcript/`, `/me/invoices/`, `/me/notifications/`.

## Courses and results

`/courses/`, `/curriculum/`, `/offerings/` (`POST .../register/` with `kind`), `/timetable-slots/`,
`/modules/` (`GET` list, `PUT {enabled: [keys]}` to switch parts on or off), `/me/progress/`, `GET /coordination/progress/?programme=`, `POST /coordination/curriculum/` (submit all modules), `POST /coordination/propose/` (offer each student their next courses), `POST /channel/applications/` and `GET /channel/applications/<reference>/` (admission-portal key), `/registrations/` (`POST .../drop/` with optional `reason`; `.../accept/`, `.../decline/` for a student's assigned course; `.../approve/`, `.../reject/`, `.../approve-drop/`, `.../reject-drop/` for a coordinator; `GET /registrations/pending/` the coordinator's queue), `POST /coordination/assign/` (`offerings`, and `programme` or `students`), `GET /coordination/options/`, `PUT /registrations/{id}/marks/`, `/results/` (`POST .../submit/`),
`/grade-bands/`, `GET /students/{id}/transcript/`.

## Fees

`/fee-categories/`, `/fee-structures/`, `/invoices/` (`POST /invoices/issue/`, `POST /invoices/{id}/payments/`).

## Grading and terms (registrar)

`/grade-bands/` (`PUT /grade-bands/replace/` replaces the whole scale after validation), `/degree-classes/` (`PUT .../replace/`). Needs `grading.manage`.
Settings `academics.term_system` (semester or trimester), `grading.retake_policy`, `graduation.required_credits`, `graduation.min_cgpa` are changed by `PATCH /settings/`.

## PRN payments

| Method | Path | Purpose |
| --- | --- | --- |
| POST | `/me/invoices/{id}/prn/` | Student generates a PRN for an amount (default: balance). Cancels the earlier pending PRN. |
| GET | `/me/payment-info/` | Instructions, and the payment plans the university offers (`plans`). |
| POST | `/me/invoices/{id}/plan/` | Student chooses `full` or one of the university's plans (`plan`). Errors: `bad_plan`, `plan_locked` (a payment was already made). Invoices carry `plan` and a `schedule`. |
| GET | `/documents/preview/?kind=` | The registrar's template for `certificate`, `transcript`, `letter` or `results` filled with sample facts. Templates and `documents.auto_issue` are university rules saved through `/settings/` (registrar). |
| GET | `/applications/{id}/offer-letter/` | Offer letter text written from the university's own template. |
| POST | `/applications/{id}/condition/` | Tick or untick one admission condition (`condition`, `met`). |
| GET, POST | `/me/offer/` | Student's own offer letter and conditions; POST accepts the offer. |
| POST | `/me/prn/{prn}/sandbox-pay/` | **Demo only**; works only when `PAYMENTS_SANDBOX=1`. |
| GET | `/channel/prn/{prn}/` | Partner validates a PRN. Header `Authorization: Channel <key>`. |
| POST | `/channel/payments/` | Partner reports a payment (`prn`, `amount`, `reference`). Idempotent on `reference`. Errors: `bad_prn`, `unknown_prn`, `prn_paid`, `prn_replaced`, `prn_expired`, `wrong_amount`. |
| POST | `/payments/by-prn/`, GET `/payments/prn/{prn}/` | Finance records or looks up a PRN payment by hand. |
| | `/payment-channels/` | Create (key shown once), list, `DELETE` to revoke. Needs `channels.manage`. |

## Learning

`/resources/`, `/assignments/` (`POST .../submit/`, `GET .../submissions/`), `POST /submissions/{id}/mark/`, `GET /me/work/`.

## Graduation documents and support

| Path | Purpose |
| --- | --- |
| `/clearance-items/`, `GET /clearance/`, `POST /clearance/set/` | Define items; clear or reopen a student's item. Needs `clearance.manage`. |
| `GET /me/clearance/` | Student's checklist, credits, CGPA and eligibility. |
| `/me/document-requests/`, `/me/documents/` | Student requests and issued documents. |
| `POST /me/results-statement/` | Student: issues at once a verifiable statement of approved results to date (setting `documents.results_statement`). Same-day repeat returns the same document. |
| `/document-requests/` (`POST .../advance/`), `POST /documents/{id}/revoke/` | Office handling. Needs `documents.manage`. |
| `GET /verify/{code}/` | **Public**, throttled (30/min). Returns name, programme, classification, issue date, validity. |
| `/me/tickets/` (`POST .../reply/`), `/tickets/` (`POST .../reply/`) | Help desk. Staff need `tickets.handle`. |

## Configuration

| Path | Purpose |
| --- | --- |
| `GET/PATCH /settings/` | The university's rules (marks limits, clearance percent, registration kinds, number format). |
| `/approval-flows/`, `GET /approval-actions/` | Approval chains. |
| `/approval-requests/` (`inbox/`, `POST .../approve/`, `.../reject/`, `.../cancel/`) | Deciding requests. |
| `/automation-rules/`, `/automation-logs/`, `GET /automation-catalogue/` | Automation. |

## What this address is, and the setup wizard

| Method | Path | Purpose |
| --- | --- | --- |
| GET | `/site/` | Anyone. `scope` is `university` (with its name, Google sign-in and, for examples, sample accounts), `platform` or `install`; also `mode` and `version`. |
| GET | `/setup/` | The wizard: every step with questions, answers, notes, whether it applies. Needs `settings.manage` university-wide. |
| POST | `/setup/steps/<key>/` | `{"answers": {...}}`: check, apply and mark the step done. |
| POST | `/setup/finish/`, `/setup/reopen/` | Finish (all applicable steps done) or go through it again. |
| GET | `/setup/dns/` | Whether each of the university's real addresses points at this installation. |

`GET /me/` also returns `setup_complete`.

## Platform (on the platform's own address only)

| Method | Path | Purpose |
| --- | --- | --- |
| POST | `/install/` | On-premise first run: setup code, university, first administrator. Works once. |
| POST | `/enquiries/` | Anyone: request a demonstration or quote from the home page (5 an hour per address). |
| POST | `/auth/login/` | Platform operators (staff of the public schema) only. |
| GET | `/me/` | The signed-in operator. |
| GET | `/platform/overview/` | Counts, renewals due, new enquiries, mode, version, database state, DNS target. |
| GET, POST | `/platform/universities/` | List; onboard with `plan`, `paid_until` and optionally `enquiry` (returns a one-time admin password and the DNS record). |
| GET, PATCH | `/platform/universities/<id>/` | Detail; change name, Google domain, `plan`, `paid_until`, `listed` (on the home page) or `is_active` (pause/resume). |
| GET, POST | `/platform/universities/<id>/admins/` | The university's administrators; add one (`signin`: `password` or `google`, Workspace emails only). |
| POST | `/platform/universities/<id>/admins/<user>/reset/` | A new one-time password for an administrator. |
| GET, PATCH | `/platform/enquiries/`, `/platform/enquiries/<id>/` | Enquiries from the home page; change `status`. |
| POST | `/platform/universities/<id>/domains/` | Add an address (`domain`, `make_primary`). |
| GET | `/platform/domains/<id>/check/` | DNS check: `ok`, `missing`, `elsewhere` or `unknown`. |
| DELETE | `/platform/domains/<id>/` | Remove an address (never the last one). |

Outside `/api/`: `GET /health/` (any address) and `GET /internal/tls-allowed/?domain=` (asked by Caddy before
issuing a certificate on demand).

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
| `grading.manage` | Grading scale, degree classes, retake policy, graduation rules |
| `clearance.manage`, `documents.manage` | Clear students; handle and revoke document requests |
| `tickets.handle` | Answer help-desk tickets |
| `channels.manage` | Create and revoke payment partner channels |


## Teaching plan and timetable

| Method | Path | Purpose |
| --- | --- | --- |
| GET | `/planning/` | Offerings of the current term in the user's area (permission `teaching.plan`), with lecturer and slots, and the staff who can be chosen. |
| PUT | `/planning/offerings/{id}/lecturer/` | Choose the lecturer (`staff` id, or null). Error: `lecturer_clash`. |
| POST | `/planning/offerings/{id}/slots/` | Add a slot: `weekday` 0-6, `start_time`, `end_time`, `venue`. Errors: `venue_clash`, `lecturer_clash`, `bad_slot`. |
| DELETE | `/planning/slots/{id}/` | Remove a slot. |
| GET | `/me/timetable/` | The signed-in student's weekly timetable. |
