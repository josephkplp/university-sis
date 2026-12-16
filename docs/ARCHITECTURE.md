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

**How a request finds its university** (`config/middleware.py`), in this order:

1. the `X-University` header, only when `ALLOW_TENANT_HEADER=1` (free demo hosting and local development,
   where one API address serves everyone; the key `platform` selects the Platform Console);
2. the web address: each university has its own domain (`sis.niu.ac.ug`), the platform its own
   (`PLATFORM_DOMAINS`);
3. on-premise only (`DEPLOYMENT_MODE=onprem`): any other address opens the installation's single
   university, or the install screen while none exists.

An address that matches nothing gets a JSON `404` (`unknown_address`); a paused university gets a `403`
(`university_suspended`). `/health/` and `/internal/` are always answered by the platform, because container
health checks and the web server's certificate question arrive by IP or service name.

**Why that is safe.** JSON Web Tokens carry a `tenant` claim and are only accepted by the university
that issued them (`accounts/authentication.py`). A valid token from one university is rejected at another,
even if user ids coincide. This is covered by `tests/test_isolation.py`.

## 3. Applications (Django apps)

| App | Responsibility |
| --- | --- |
| `universities` | Tenants and domains, provisioning, the Platform Console API, the on-premise install, example universities (`seed_demo`). |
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
| `onboarding` | The first-run setup wizard: a registry of steps, each answer configuring the system through the other apps' services. |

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

## 8b. Two deployment modes, the Platform Console and the setup wizard

The same two images run in both modes; only configuration differs (`DEPLOYMENT_MODE`).

| | Hosted | On-premise |
| --- | --- | --- |
| Tenants | Many | One |
| Routing | By domain; unknown addresses refused | By domain, then any address falls back to the one university |
| Creating a university | Platform Console (`POST /api/platform/universities/`) by an operator | Install screen (`POST /api/install/`) with a one-time setup code |
| Certificates | Caddy *on-demand TLS*, asking `/internal/tls-allowed/` first | Caddy for one name: Let's Encrypt, own files, or internal CA |

**Platform operators** are staff users of the `public` schema. Their tokens carry `tenant: "public"`, so,
like any token, they are refused at every university; university tokens are likewise refused by the console.

**The setup code** (on-premise) is generated at start-up while no university exists, printed only to the
server log, stored as a password hash, and destroyed after a successful install. Whoever reaches the
address first therefore cannot take over the installation without access to the server.

**The setup wizard** (`onboarding/steps.py`) is a registry, in the style of the settings, approval and
automation registries. Each step declares its questions (with `show_if` conditions on earlier answers),
`applies()` (whether it runs, or why it is skipped), `defaults()` read from the current configuration,
`notes()` and `apply()`. `apply()` calls the ordinary services (`set_setting`, `create_unit`,
`replace_grade_scale`, approval flows), so the wizard adds no rule that the set-up screens could not set.
Answers are stored as `"step.question"`, which lets later steps depend on earlier ones: the structure
answer, for example, decides whether the Head of Department or the Dean approves results first. The
frontend draws whatever steps the API describes. The NIU example (`universities/examples.py`) is configured
by calling the same steps with NIU's answers.

**Delivery.** `backend/Dockerfile` (gunicorn; static files collected at build time) and
`frontend/Dockerfile` (nginx; `config.js` written from environment variables at start-up) are independent:
either can be deployed alone. `deploy/hosted` and `deploy/onprem` add PostgreSQL, Caddy and (on-premise) a
backup container; the root `compose.yml` is for development.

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
