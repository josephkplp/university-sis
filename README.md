<div align="center">

# University Student Information System

**A multi-tenant web system where every university sets up its own structure, roles, rules and approval chains, and the routine steps run by themselves.**

[![CI](https://github.com/josephkplp/university-sis/actions/workflows/ci.yml/badge.svg?branch=dev)](https://github.com/josephkplp/university-sis/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/Python-3.12-1b2a4a)
![Django](https://img.shields.io/badge/Django-5.2-1b2a4a)
![React](https://img.shields.io/badge/React-18-1b2a4a)
![License](https://img.shields.io/badge/License-MIT-9a7421)

<img src="docs/images/desktop-structure.png" alt="University structure screen" width="780">

</div>

> **Final-year project** · Bachelor of Science in Computer Science
> Author: **Kalibbala Joseph** (NIU-2024-JAN-BSCS-004) · Supervisor: **Immaculate Namukose** · Institution: **Nexus International University**

---

## Contents

1. [Why this project exists](#why-this-project-exists)
2. [What it does](#what-it-does)
3. [How it is different](#how-it-is-different)
4. [Screens](#screens)
5. [Two ways to run it: hosted or on-premise](#two-ways-to-run-it-hosted-or-on-premise)
6. [Architecture at a glance](#architecture-at-a-glance)
7. [Try it](#try-it)
8. [Run it on your computer](#run-it-on-your-computer)
9. [Quality: tests and checks](#quality-tests-and-checks)
10. [Documentation](#documentation)
11. [Honest limits](#honest-limits)
12. [Licence](#licence)

## Why this project exists

Universities in Uganda and elsewhere run on student information systems for admissions, course
registration, marks and fees. Two problems keep coming back in the literature and in the news:
systems that are **slow or unreliable**, and systems that **do not fit how a particular university
organises itself**. Every university has its own faculties or schools, its own titles, its own
approval rules. Software that hard-codes one way of working forces the others to change their
rules, or to work around the software.

This project asks a practical question: *can one system serve many universities if each university
configures its own hierarchy, roles, rules and approvals, and the system only enforces them?*
The full argument, literature and method are in [`docs/PROJECT_PROPOSAL.md`](docs/PROJECT_PROPOSAL.md)
and [`docs/RESEARCH.md`](docs/RESEARCH.md).

## What it does

| Area | What a university can do |
| --- | --- |
| **Structure** | Name its own levels (College, School, Faculty, Department ...) and build its own tree. |
| **Roles & people** | Define roles from a list of permissions. Put people in a role *at a unit*: the power applies there and below it. Heads, assistants, acting cover (time-limited delegation). |
| **Rules** | Choose its own marks limits, fee-clearance percentage, registration kinds (normal, retake, supplementary ...), student-number format and grading scale. |
| **Approval chains** | Decide who must approve results, de-enrolment and programme changes, in how many steps. Nobody approves their own request. |
| **Automation** | Official, routine steps run by themselves: admit a student, then invoice them; payment cleared, then core courses are enrolled. Failures are logged, never hidden. |
| **Student self-service** | Students register for courses, see results and fees, update their phone and confirm their details. Anything that touches academic integrity goes through approval. |
| **Google Workspace** | Sign in with the university's own Google accounts (verified server side, invite-only). |
| **Multi-tenancy** | Each university has its own database schema. A token from one university never works at another. |
| **Hosted or on-premise** | Run by the University SIS team for many universities, or by one university on its own server. Same code, same Docker images. |
| **Setup wizard** | A new university answers a few questions; each answer configures the system and decides the next questions. |
| **Platform Console** | The University SIS team onboards universities, manages their web addresses, checks DNS, and pauses or resumes them. |

## How it is different

The design takes ideas from existing systems used in Ugandan public universities, such as ACMIS,
and changes one thing: **the university configures the rules; the system does not decide them.**

* A **hierarchy of your own**, not a fixed Faculty > Department.
* **Scoped authority**: a head of department acts for their department only; a dean for all departments below.
* **Segregation of duties** built in: the person who submits cannot approve, and one person cannot approve two steps of one request.
* **Automation that respects the student**: the system does the official steps; personal choices (which electives, retakes, contact details) stay with the student.

## Screens

<table>
  <tr>
    <td align="center"><img src="docs/images/mobile-login.png" width="230" alt="Sign-in on a phone"><br><sub>Sign-in (phone)</sub></td>
    <td align="center"><img src="docs/images/mobile-results.png" width="230" alt="Student results on a phone"><br><sub>Student results (phone)</sub></td>
  </tr>
</table>

<img src="docs/images/desktop-roles.png" alt="Roles and people" width="780">
<img src="docs/images/desktop-settings.png" alt="University rules" width="780">

The interface is designed **phone first** and scales up to desktop.

## Two ways to run it: hosted or on-premise

| | **Hosted** | **On-premise** |
| --- | --- | --- |
| Who runs the servers | The University SIS team | The university's ICT team |
| Universities per installation | Many, one database schema each | One |
| The university's address | Its own domain, e.g. `sis.niu.ac.ug`, pointed at the service | Its own domain, pointed at its own server |
| How a university starts | Onboarded in the **Platform Console** | **Install screen** on first visit, protected by a setup code from the server log |
| Then | The university's administrator answers the **setup wizard** | Same wizard |
| Bundle | [`deploy/hosted`](deploy/hosted) | [`deploy/onprem`](deploy/onprem) |

The worked example is **Nexus International University** (public information only): five faculties, three
terms a year, staff email on Google, and its own domain, so the SIS becomes `sis.niu.ac.ug`.
Choosing between the modes, and how the wizard's answers steer the setup:
[`docs/DEPLOYMENT_OPTIONS.md`](docs/DEPLOYMENT_OPTIONS.md).

<img src="docs/images/console-universities.png" alt="Platform Console: universities and their setup progress" width="780">
<img src="docs/images/wizard-approvals.png" alt="Setup wizard: the approval chain follows the structure chosen earlier" width="780">

## Architecture at a glance

```mermaid
flowchart LR
    subgraph Browser
      A[React + TypeScript app<br/>MUI, RTK Query, Zod]
    end
    subgraph API[Django REST API]
      B[Tenant middleware]
      C[Access: roles + scope]
      D[Services: academics, courses,<br/>results, fees]
      E[Approvals]
      F[Automation]
    end
    G[(PostgreSQL<br/>one schema per university)]
    P[Caddy: HTTPS,<br/>one domain per university] --> A
    A -- "JWT (+ X-University on shared addresses)" --> B --> C --> D
    D --> E
    D --> F
    D --> G
    E --> G
    F --> G
```

* **Backend:** Django 5, Django REST Framework, `django-tenants` (schema per university), JWT, Google ID-token verification.
* **Frontend:** React 18, TypeScript, MUI, Redux Toolkit Query, Zod. Settings are read at start-up (`config.js`), so one build serves every university.
* **Delivery:** two Docker images (`backend/Dockerfile`, `frontend/Dockerfile`) that run on their own or together behind Caddy (`deploy/`).
* **Style of code:** business rules live in explicit *service* functions, not in hidden signals; every public function has a docstring.

More detail: [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md).

## Try it

The quickest way is the hosted bundle on your own computer (needs Docker; ports 80 and 443 free):

```bash
cd deploy/hosted && cp .env.example .env && docker compose up -d --build
```

| Open | |
| --- | --- |
| http://niu.localhost | NIU example university: portal home page, Student portal (`/student`) and Staff portal (`/staff`). Every account and the presentation script: [`docs/DEMO.md`](docs/DEMO.md) (password `Demo@12345`). |
| http://demo.localhost | Demo University (accounts below). |
| http://console.localhost | The University SIS home page (product, plans, demo requests, list of universities). |
| http://console.localhost/console | Platform Console (the company's tech-admin platform): `ops@sis.test` / `Platform@12345`. |

For the on-premise first run (install screen, then wizard), use `deploy/onprem` instead; see
[`docs/ON_PREMISE.md`](docs/ON_PREMISE.md). The free online demo is described in [`docs/DEPLOYMENT.md`](docs/DEPLOYMENT.md).

The Demo University has these accounts (all with password `Demo@12345`, university key `demo`):

| Person | Email | What to try |
| --- | --- | --- |
| Student | `student@demo.edu` | Courses, results, fees, profile |
| Lecturer | `lecturer@demo.edu` | Enter marks and submit them |
| Head of Department | `hod@demo.edu` | Approvals within the department |
| Registrar | `registrar@demo.edu` | Approve results, students |
| Finance | `finance@demo.edu` | Issue invoices, record payments |
| Administrator | `admin@demo.edu` | Structure, roles, rules, chains, automation |

**A good walk-through (5 minutes):** sign in as finance, issue invoices, record the student's payment;
sign in as the student and see the core courses already enrolled; as the lecturer enter and submit
marks; as the registrar approve them; as the student open the transcript. Then, as the administrator,
change the fee-clearance percentage or the approval chain and repeat.

## Run it on your computer

**With Docker (recommended):** `docker compose up --build` in the repository root starts PostgreSQL, the API
with auto-reload and the Vite dev server. Open http://localhost:5173 and use the key `niu`, `demo`, or
`platform` (Platform Console, `ops@sis.test` / `Platform@12345`).

**Without Docker:** you need Python 3.12+, Node 20+ and PostgreSQL 14+.

```bash
# 1. Backend
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt -r requirements-dev.txt
cp .env.example .env                     # then edit database settings
python manage.py migrate_schemas --shared
python manage.py bootstrap_platform --domain localhost
python manage.py seed_demo               # Demo University (key demo)
python manage.py seed_demo --example niu # NIU example (key niu)
python manage.py create_operator --email ops@sis.test --password Platform@12345
ALLOW_TENANT_HEADER=1 CORS_ALLOWED_ORIGINS=http://localhost:5173 python manage.py runserver

# 2. Frontend (new terminal)
cd frontend
cp .env.example .env
npm install
npm run dev                               # http://localhost:5173
```

## New in this version

* **Registrar-owned grading:** scale, degree classes and retake policy; **semester or trimester** calendar; **CGPA** and classification follow the rules.
* **Students pay with a PRN** they generate themselves (part or full amount); partners report payments; receipts and balances update at once.
* **Learning:** course resources, assignments, hand-in, marking and marks in one place.
* **Graduation without waiting in the dark:** clearance checklist that names what is outstanding, document requests with tracking and courier delivery, verifiable QR documents, and a help desk with reply deadlines.
* **Statement of results:** continuing students get an instantly issued, publicly verifiable statement of their approved results for employers.
* **Each role has its own home page:** students, lecturers, coordinators, registry, finance, admissions and administrators.
* **Programme Coordinator:** assigns the term's courses (students accept to join), or accepts and rejects registration and drop requests. The university chooses `self`, `request` or `assigned`.
* **Rolling intake (trimesters):** the coordinator submits a programme's modules once; progress and each student's next courses are worked out from what they have passed, whatever their intake date.
* **Modules:** adopt the system in parts (Admissions, Fees, Courses, Results, Learning, Documents, Help desk). An existing admission portal keeps working and reports applicants here with a key.
* **Leadership roles:** Chancellor, Vice Chancellor, Deputy Vice Chancellors and University Secretary, ready-made and editable.
* **Admission set by each university (modelled on a real provisional offer):** offer letter from the university's own text, a checklist of conditions, online acceptance, full admission when all are met.
* **Payment plans each university defines:** deposit percent, parts and days apart; students choose and see their schedule.
* **Teaching plan:** coordinators, heads of department and deans choose each course's lecturer and design the timetable; students see the lecturer and their own timetable.
* **Document templates:** the registrar designs the certificate, transcript and letter wording once; with automatic issue on, eligible and cleared students get documents at once.
* **Security tested:** 47 scripted attack checks, dependency audits and a deploy check ([`docs/SECURITY_TEST.md`](docs/SECURITY_TEST.md)); the test suite is plain **pytest** with coverage.

## Quality: tests and checks

```bash
cd backend  && ./scripts/check.sh         # lint, system check, migrations, all tests (pytest, with coverage)
cd frontend && npm run typecheck && npm test && npm run build
```

The same checks run on every push in GitHub Actions
([`.github/workflows/ci.yml`](.github/workflows/ci.yml)). Tests cover tenant isolation,
Google sign-in, hierarchy and scope, assistants and delegation, settings, approvals (including
segregation of duties), automation (including failures), registration rules and student self-service.

## Documentation

| Document | For |
| --- | --- |
| [`docs/PROJECT_PROPOSAL.md`](docs/PROJECT_PROPOSAL.md) | The academic proposal: problem, objectives, method, plan |
| [`docs/DISSERTATION.md`](docs/DISSERTATION.md) | Final year project report (BIT 3204) |
| [`docs/RESEARCH.md`](docs/RESEARCH.md) | Literature review and requirements analysis |
| [`docs/STUDENT_FEEDBACK_ANALYSIS.md`](docs/STUDENT_FEEDBACK_ANALYSIS.md) | Anonymised analysis of graduates' document problems and how the system answers them |
| [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) | Design, data model, security |
| [`docs/API.md`](docs/API.md) | Endpoints and permission codes |
| [`docs/USER_MANUAL.md`](docs/USER_MANUAL.md) | Full user manual with screenshots, by role |
| [`docs/USER_GUIDE.md`](docs/USER_GUIDE.md) | One-page summary of the same |
| [`docs/DEMO.md`](docs/DEMO.md) | Presenting the demonstration: every account and a step-by-step script |
| [`docs/GOOGLE_SIGNIN.md`](docs/GOOGLE_SIGNIN.md) | Registering staff and students, and turning on Google Workspace sign-in |
| [`docs/DEPLOYMENT_OPTIONS.md`](docs/DEPLOYMENT_OPTIONS.md) | Hosted or on-premise: how to choose, and how the setup wizard steers the setup |
| [`docs/HOSTED.md`](docs/HOSTED.md) | Running the hosted service and the Platform Console |
| [`docs/ON_PREMISE.md`](docs/ON_PREMISE.md) | Installing on a university's own server: HTTPS, backups, upgrades |
| [`docs/DEPLOYMENT.md`](docs/DEPLOYMENT.md) | Free online demo (Render, Neon, GitHub Pages), step by step |
| [`backend/README.md`](backend/README.md), [`frontend/README.md`](frontend/README.md) | Working on each part |

## Honest limits

This is a student project, built to learn and to be examined. Please read it as such.

* Creating Google Workspace accounts, syncing the Google directory and Classroom need the
  university's Google administrator and are **not implemented**. Sign-in with existing accounts is.
* Students generate **PRNs** and partner channels (bank, mobile money) can validate and report payments through the API, but **no live provider is connected**.
  The "simulate the bank payment" button exists for demonstration only and works only when `PAYMENTS_SANDBOX=1` (backend) and `VITE_PAYMENTS_SANDBOX=1` (frontend) are set. Keep both off in production.
* Resources and assignment submissions are **links**, not file uploads. QR codes point to a public verification page; they are not cryptographically signed.
* The demo runs on free hosting: the first request after a quiet period can take about a minute
  while the server wakes up.
* **Moving a university** between hosted and on-premise is a documented manual procedure (export and
  restore its schema), not a button.
* The Platform Console's **DNS check** compares IP addresses; it cannot see CNAME chains or certificates.
  Onboarding shows a one-time administrator password to pass on by hand: **no invitation emails** are sent.
* The NIU example uses **public information only**. Its people, codes, fees and grading scale are invented,
  and it does not claim that NIU uses or endorses the system.
* No formal security audit has been done. See `docs/ARCHITECTURE.md` for what was and was not considered.

## Licence

Released under the [MIT Licence](LICENSE).
