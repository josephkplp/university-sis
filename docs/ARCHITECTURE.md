# Architecture

This document explains how the system is built and why. It complements the docstrings in the code.

## 1. Goals that shaped the design

1. **Many universities, one system.** Data of one university must never be visible to another.
2. **The university decides.** Structure, roles, rules and approvals are *data*, edited by the university, not constants in code.
3. **Explicit business rules.** Rules live in small service functions that can be read and tested, not in hidden signals.
4. **Safe by default.** Nothing is approved when no approval chain is configured; protected actions go through approval.

## 2. Multi-tenancy: one schema per university

Each university is a *tenant* with its own PostgreSQL **schema**, created and routed by
[`django-tenants`](https://django-tenants.readthedocs.io/). Tables of shared concern (the list of
universities and their domains) live in the `public` schema. Everything else (users, roles, students,
courses, results, fees, approvals, automation) lives in the university's own schema.

| Isolation model | Trade-off | Used here |
| --- | --- | --- |
| Database per tenant | Strongest isolation, highest cost | No |
| **Schema per tenant** | Strong isolation, moderate cost, one database | **Yes** |
| Shared tables with a tenant column | Cheapest, isolation relies on every query being filtered | No |

**How a request finds its university.** In production each university has its own domain
(`mak.example.com`). On free hosting there is one API address, so the browser sends the university
key in an `X-University` header (`config/middleware.py`, enabled by `ALLOW_TENANT_HEADER=1`).

**Why that is safe.** JSON Web Tokens carry a `tenant` claim and are only accepted by the university
that issued them (`accounts/authentication.py`). A valid token from one university is rejected at another,
even if user ids coincide. This is covered by `tests/test_isolation.py`.

## 3. Applications (Django apps)

| App | Responsibility |
| --- | --- |
| `universities` | Tenants and domains, provisioning a new university, `seed_demo`. |
| `accounts` | Users, password and Google sign-in, tenant-bound tokens. |
| `core` | Per-university settings registry, in-app notifications, domain errors. |
| `access` | Roles, role assignments, scope, delegation, permission checks. |
| `academics` | Hierarchy (levels, units), programmes, semesters, staff, students, admissions. |
| `courses` | Course catalogue, curriculum, offerings, timetable, registration. |
| `results` | Grading scale, marks entry, transcripts and GPA. |
| `fees` | Fee categories and structures, invoices, payments, clearance. |
| `approvals` | Configurable approval chains, requests, decisions. |
| `automation` | Rules ("when X happens, do Y"), the engine and its log. |
| `learning` | Course resources, assignments, student submissions and marking. |
| `credentials` | Graduation clearance, document requests and delivery tracking, issued documents with verification codes. |
| `support` | Help-desk tickets with reply deadlines. |

`results` also owns degree classes and the CGPA rules; `fees` also owns PRN payment references and partner payment channels.

Each app follows the same layout: `models.py` (data), `services.py` (rules), `serializers.py` and
`views.py` (HTTP), `urls.py`. Views stay thin; services hold the rules and raise `DomainError`,
which the API turns into a clear `400` response with a machine-readable `code`
(`403` for the `forbidden` code).

## 4. The configurable hierarchy

```
OrgLevel (rank)         OrgUnit (tree, materialised path)
 1  School          ->   /1/            Science
 2  Department      ->   /1/4/          Computing
                         /1/5/          Mathematics
```

* A university creates its own **levels** and their order (rank).
* A **unit** belongs to a level; its parent must sit on a lower rank. Each unit stores a
  *materialised path* such as `/1/4/`, so "everything below this unit" is one indexed prefix query.

## 5. Roles, scope and delegation

* A **role** is a named set of permission codes from a fixed catalogue (`access/catalog.py`).
  The university creates, edits and deletes roles. Only `admin` is protected, so a university can
  never lock itself out.
* A **role assignment** puts a user in a role at a unit (or university-wide) with a position:
  `head`, `assistant`, `acting` or `member`, and optional start/end dates.
* **Scope** is where a permission applies: the unit and everything below it. `scope_for(user, permission)`
  returns a `Scope` that can answer "does this cover unit U?" and filter a queryset by path prefix.
* **Delegation** lets a head hand their role, for a limited time, to a colleague. Cover cannot outlast the
  original assignment and cannot be delegated again.

Every protected view either filters its queryset with the user's scope or checks a unit with `require(...)`.

## 6. Approval chains

```
start(action, requested_by, subject_unit)      ->  ApprovalRequest (steps copied from the flow)
decide(request, user, approve/reject)          ->  next step, or run the action's handler
```

* A **flow** is a list of steps; each step names a **role**. The holder of that role at (or above) the
  request's unit may decide the step.
* **Segregation of duties:** the requester cannot decide, and one person cannot approve two steps of the same request.
* The flow is **copied into the request** when it starts, so later edits never change a request in progress.
* If no active flow exists, starting a request fails with `no_flow`. Nothing is approved by default.
* Actions that can be put behind a chain are registered in `approvals/registry.py`
  (`results.approve`, `student.deenrol`, `student.programme_change`). Each maps to an "approved" and an
  optional "rejected" handler.

## 7. Automation

Rules are rows: *trigger*, *action*, *configuration*, *enabled*. Services emit events
(`student.admitted`, `payment.recorded`); `automation.engine.emit` runs the matching rules.

* Each rule runs in its own database savepoint.
* A failing rule **never breaks the event** that caused it (a payment is still recorded). The failure is
  written to `AutomationLog` where staff can see it.
* The system automates only **official, routine** steps. Choices that belong to the student (electives,
  retakes, contact details) are never done for them.

## 8. Security considerations

| Concern | Measure |
| --- | --- |
| Cross-university access | Schema per tenant; tenant-bound tokens; isolation tests |
| Weak passwords | Django validators; forced change for admin-set passwords |
| Brute force | Login throttle (10 requests per minute) |
| Google sign-in | ID token verified server side: issuer, audience, `hd` claim, verified email, university domain; invite-only (never creates accounts) |
| Over-powerful accounts | Least-privilege roles; scope by unit; protected `admin` role |
| Double or excess payment | Unique payment reference; row lock while checking the balance |
| Concurrent registration | Row lock on the offering while counting seats |
| Student tampering | Students can edit only their phone; integrity fields change through staff or approval |
| Secrets | Read from the environment; the app refuses to start in production with the development key |

Not yet done: formal penetration test, audit trail of every read, rate limits beyond login, 2-step verification.

## 8a. Grading, terms, PRN payments and documents

* **Grading and CGPA.** The registrar replaces the grade scale and degree classes as a whole (`results.services.replace_grade_scale`), which validates unique letters and scores, a zero band, non-rising points and at least one pass.
  `academics.term_system` (semester or trimester) names terms; `grading.retake_policy` (latest, best, all) decides which attempts count in `build_transcript`.
* **PRN.** `fees/prn.py` makes a 13-digit number with a Luhn check digit. A `PaymentReference` is for one amount and expires; a new one cancels the earlier pending one.
  Partners authenticate with `Authorization: Channel <key>` (only the SHA-256 hash is stored). `record_payment_by_prn` requires the exact amount and is idempotent on the partner's reference, inside one transaction with the invoice row locked.
* **Documents.** Issuing a document (through the `documents.issue` approval chain) freezes a snapshot of the data and a 12-character code. `GET /api/verify/<code>/` is public, throttled and returns only minimal fields. Certificates are refused until credits, CGPA and clearance items are met.
* **Help desk.** A ticket stores its due time from `support.response_hours`; "overdue" is computed, not stored.

## 9. Frontend

React 18 with TypeScript, MUI for components, Redux Toolkit Query for data (one API layer in
`frontend/src/api/api.ts`), Zod for form validation. The side menu is built from the permissions the API
returns, so people only see screens they can use. The layout is mobile first: a bottom navigation on phones,
a permanent side menu on larger screens.

## 10. Data model (simplified)

```mermaid
erDiagram
    OrgLevel ||--o{ OrgUnit : has
    OrgUnit ||--o{ OrgUnit : parent
    OrgUnit ||--o{ Programme : owns
    OrgUnit ||--o{ Course : owns
    Role ||--o{ RoleAssignment : given
    User ||--o{ RoleAssignment : holds
    OrgUnit ||--o{ RoleAssignment : scope
    Programme ||--o{ Student : enrols
    Student ||--o{ Registration : makes
    Offering ||--o{ Registration : receives
    Registration ||--o| Result : gets
    Student ||--o{ Invoice : owes
    Invoice ||--o{ Payment : receives
    ApprovalFlow ||--o{ ApprovalStep : has
    ApprovalRequest ||--o{ ApprovalDecision : records
    AutomationRule ||--o{ AutomationLog : writes
```
