# A Configurable Multi-Tenant Student Information Management System for Universities

**Final Year Project Report (BIT 3204: Final Year Project Implementation)**

| | |
| --- | --- |
| Author | Kalibbala Joseph |
| Registration number | NIU-2024-JAN-BSCS-004 |
| Programme | Bachelor of Science in Computer Science, Year III, Semester II |
| Supervisor | Immaculate Namukose |
| Institution | Nexus International University |
| Case context | Nexus International University, Kampala (public information only; see section 1.2) |
| Date | 17 December 2026 |
| Source code | https://github.com/josephkplp/university-sis |

---

## Declaration

I declare that this report is my own work and that it has not been submitted to any other institution for an award. Where I have used the work of others it is acknowledged in the text and in the references.

Signature: ______________________  Date: 17 December 2026

## Approval

This report has been submitted with the approval of the supervisor.

Supervisor: Immaculate Namukose  Signature: ______________  Date: ______________

## Acknowledgements

I thank my supervisor, Immaculate Namukose, for her guidance on this project. I also thank the lecturers of the Bachelor of Science in Computer Science programme at Nexus International University for the teaching on which this work builds.

I am grateful to my wife, Ritah Kasande, and my mother, Rose Nakyewa, for their support and patience while I worked on this project alongside my other commitments. I thank my fellow software developers, Edward Masembe, Frank Kalungi and Anthony Kibirige, for their encouragement and help.

## Abstract

A university's student information system (SIS) holds the records on which students depend: admission, registration, marks, fees and, at the end, the certificate. Universities differ in how they are organised and in the rules they apply, but many systems fix one structure in software, so each change in a rule becomes a request to a developer.
This project designed, built and tested a **multi-tenant web SIS in which each university configures its own hierarchy, roles, grading scale, calendar (semester or trimester), approval chains and automation rules**, while the system enforces isolation between universities, least privilege and separation of duty.
Later iterations added a registrar-owned grading and CGPA policy, student-generated Payment Reference Numbers (PRNs) with a partner payment interface, course resources and assignments, and a graduation module (clearance checklist, tracked document requests with courier delivery, a help desk with reply deadlines, and publicly verifiable documents) motivated by themes in an anonymised student community conversation.

The work followed design science research and an iterative, incremental development process. The artefact is a Django and PostgreSQL back end (schema per university) and a mobile-first React front end, about 8,400 lines of application code and 4,300 lines of front-end code, covered by **115 automated tests** (including tenant isolation, both deployment modes and the setup wizard) that pass together with lint, type and migration checks.
A live end-to-end run of the full student life cycle (invoice, PRN payment, enrolment, assignment, marks, approval, transcript, verification, certificate clearance, courier delivery, help ticket) completed without error.

The findings are limited. The usability study planned in the method has **not yet been carried out**, and response times were measured only on a local machine, not on a hosted free tier; no live bank or mobile-money provider was connected; and no legal or security audit was carried out. The contribution is a working, documented, open-source artefact and a design in which most differences between universities become data.

**Keywords:** student information system; multi-tenancy; role-based access control; approval workflow; payment reference number; verifiable documents; higher education; Uganda.

## Table of contents

1. [Introduction](#chapter-1-introduction)
2. [Literature review](#chapter-2-literature-review)
3. [Methodology](#chapter-3-methodology)
4. [System analysis and design](#chapter-4-system-analysis-and-design)
5. [Implementation](#chapter-5-implementation)
6. [Testing, results and evaluation](#chapter-6-testing-results-and-evaluation)
7. [Discussion](#chapter-7-discussion)
8. [Conclusion and recommendations](#chapter-8-conclusion-and-recommendations)
9. [References](#references)
10. [Appendices](#appendices)

## Abbreviations

| Term | Meaning |
| --- | --- |
| API | Application programming interface |
| CGPA | Cumulative grade point average |
| CI | Continuous integration |
| DPPA | Data Protection and Privacy Act, 2019 (Uganda) |
| ERD | Entity-relationship diagram |
| JWT | JSON Web Token |
| PRN | Payment Reference Number |
| RBAC | Role-based access control |
| SIS | Student information system |
| SUS | System Usability Scale |

---

# Chapter 1: Introduction

## 1.1 Background

A student information system records who was admitted, what each student registered for, the marks they earned, the fees they paid and, finally, the documents they are entitled to receive. Universities in Uganda and the wider region use such systems, and public universities have moved between systems in search of reliability and control of their own data (The Independent, n.d.). Reviews of digital student systems in East African higher education describe both benefits and difficulties, including fragmented systems, infrastructure limits and the need for training and support (*Huria* review, 2026; Asiimire et al., 2026).

Universities are not alike. One has Faculties, Departments and Programme teams; another has Schools and Departments. Marks may be split 40/60 or 30/70. A degree may run on semesters or trimesters. Results may need one approval or two. When these facts are fixed in code, each change waits for a developer. The result is cost, delay and, for students, a system that cannot explain what is happening to their records.

## Case context: Nexus International University

The system is generic, but its design is aimed at a kind of university that Nexus International University (NIU), Kampala, the author's own institution, represents. According to its own website and public listings, NIU was founded in 2011 as the Virtual University of Uganda, is accredited by the National Council for Higher Education (NCHE) and licensed by the Government of Uganda, offers programmes online and on campus, and serves students in several countries.
It also reports regional links, for example a partnership with a Nigerian board for an HND-to-Bachelor's top-up, and recognition of its degrees by authorities abroad (NIU website, accreditation page; Wikipedia, "Nexus International University").
A university with graduates in many countries has particular needs: payments from abroad, delivery of documents across borders, and proof of authenticity for employers and other universities. Those needs shaped the PRN, courier-delivery and verification features.

**What this report does and does not say about NIU.** It uses only public information about NIU, as context and as the intended kind of adopter. It does not claim that NIU uses or has agreed to use this system, and it makes no statement about NIU's internal processes or performance.
The WhatsApp group-chat evidence is described separately and anonymously (section 3.2); it is not attributed to any named institution here.

**NIU as the worked example.** The demonstration includes an example university configured from NIU's public website: the five faculties named on its home page, some of the programmes on its study page, three terms a year (January, May and September, from its fee page), and a web address under the domain NIU already uses (`sis.niu.ac.ug`, next to its existing `apply.niu.ac.ug`). Its people, codes, fees and grading scale are invented for the demonstration and labelled as such (section 5.2). The two public pages disagree on the number of faculties (five on the home page, four on the study page); the example follows the home page.

If the supervisor and NIU agree, NIU staff and consenting graduates could be interviewed, and the case could then be reported with their permission.

## 1.2 Problem statement

1. **Rigid structure and rules.** Hierarchy, roles, grading, calendars and approvals are hard-coded in many systems, so a university cannot adapt the system to its own rules.
2. **Hidden status.** Students often cannot see which obligation is holding a document, whether a request is moving, or who is responsible. An anonymised **WhatsApp group chat** of graduates, analysed during this project (see `docs/STUDENT_FEEDBACK_ANALYSIS.md`) showed graduates who had attended a ceremony and paid every fee they knew of, still without certificates or transcripts, with no owner and no reply time for their complaints, and with needs (delivery abroad, verification for further study) that no process addressed. The source is one-sided, so it is used for requirements only.
3. **Manual payment matching.** Where payments are recorded by hand, students and finance staff spend time matching bank slips to invoices.
4. **Isolation and integrity.** A system serving many universities must keep their data apart, and records such as marks must not be changed by one person alone.

## 1.3 Aim and objectives

**Aim.** To design, implement and evaluate a multi-tenant student information management system that universities can configure to their own structure and rules, and that automates routine official processes safely.

| # | Specific objective | Measurable outcome | Status |
| --- | --- | --- | --- |
| O1 | Review the literature and derive requirements | Requirements F1 to F34, N1 to N9 | Done |
| O2 | Design a data and security model in which a university defines hierarchy, roles, rules and approval chains | Architecture document, data model | Done |
| O3 | Implement admissions, registration, results, fees, approvals, automation and Google Workspace sign-in | Working system; each requirement tested | Done (Google sign-in tested with mocked tokens only) |
| O4 | Implement and verify isolation between universities | Cross-tenant tests pass | Done |
| O5 | Evaluate correctness, security properties and usability; host a demonstration | Tests, SUS, public demo | Tests done; usability study not yet carried out; hosting configured, not deployed (section 6.6) |
| O6 | Registrar-owned grading, degree classes, retake policy; semester or trimester calendar with CGPA | Scenarios S9, S10 | Done |
| O7 | Student-generated PRN payments with a safe partner interface | Tests for amount, expiry, replay, revoked key | Done (sandbox only) |
| O8 | Transparent graduation documents: clearance, tracking, delivery options, help desk, verification | Scenarios S11 to S21 | Done |
| O9 | Students access resources, assignments and marks | Tests of access by registration | Done |

## 1.4 Research questions

* **RQ1.** Which organisational and rule differences between universities must an SIS accommodate, and which can be expressed as configuration?
* **RQ2.** Can a scoped role model express the authority structures of a university, including assistants and temporary delegation?
* **RQ3.** Can a configurable approval chain with separation of duty replace fixed approval logic for results and student record changes?
* **RQ4.** Which routine processes can be automated without taking away decisions that belong to students or weakening record integrity?
* **RQ5.** Does a schema-per-tenant design give adequate isolation at affordable cost on free-tier infrastructure?
* **RQ6.** Is the system usable on a phone, judged against the SUS benchmark?
* **RQ7.** Can grading, CGPA and calendar rules be owned by the registrar and administrator as data?
* **RQ8.** Does a student-generated, amount-specific PRN with an idempotent partner interface let payments post automatically without double counting?
* **RQ9.** Do a visible clearance checklist, request tracking, delivery options, a help desk and verifiable documents remove the information gaps that leave graduates waiting?

## 1.5 Scope and limitations

**In scope:** hosted and on-premise deployment with a Platform Console, an install screen and a setup wizard; configurable hierarchy; roles, scope, assistants and delegation; settings and grading; admissions; courses, registration and timetable; marks, approval and transcripts; fees, PRNs, partner channels and manual payments; resources and assignments; clearance, document requests, verification and a help desk; Google Workspace sign-in; a mobile-first web interface; automated tests; documentation.

**Out of scope:** creation of Google accounts and directory synchronisation; live contracts with banks or mobile-money providers; native mobile app; file uploads; timetable optimisation; digitally signed QR codes; integration with national regulators.

**Limitations.** No real student records were used (the only real material is the anonymised WhatsApp group-chat themes described in section 3.2). The usability study and free-tier performance measurements are not complete at the time of writing. The student chat evidence is informal.

## 1.6 Significance

Universities gain less dependence on developers and consistent enforcement of their own rules. Students and staff get clearer information on a phone. For research and practice, the project documents a tested combination of multi-tenancy, scoped access control, configurable workflow and graduate-document transparency. For the author it exercises the whole engineering cycle.

## 1.7 Organisation of the report

Chapter 2 reviews the literature, Chapter 3 gives the method, Chapter 4 the analysis and design, Chapter 5 the implementation, Chapter 6 the tests and results, Chapter 7 discusses them, and Chapter 8 concludes.

---

# Chapter 2: Literature review

The full review with sources is in `docs/RESEARCH.md`; this chapter gives its argument.

## 2.1 Student information systems in Uganda and East Africa

Public universities in Uganda moved from one academic management system to another, seeking control over data and better reliability (The Independent, n.d.). A study of ICT-supported academic management at Uganda Christian University identifies accurate data, infrastructure, permissions, integration, training and support as success factors (Asiimire et al., 2026). A systematic review of digital student management systems in East African higher education reports six managerial practices associated with effective systems and notes fragmented systems and uneven evidence across countries (*Huria* review, 2026). A study of e-learning satisfaction in Uganda relates satisfaction to ease of use, access, reliability and prompt support, with mobile access and connectivity recurring as concerns (Atukunda et al., 2024).

**Implications used in the design:** tested business rules and locking for reliability; scoped permissions; mobile-first screens; one system joining admissions, registration, results and fees; clear messages that say what to do next.

## 2.2 Multi-tenancy

A multi-tenant application serves several customers from one installation while keeping their data and configuration separate. Chong and Carraro (2006) describe the spectrum from separate instances to a fully shared instance and its cost and isolation trade-off. Bezemer and Zaidman (2010) argue that one code base is easier to maintain than customised copies but that tenants' differing needs must be met without forking, which points to **configuration** as the customisation mechanism.

| Model | Isolation | Cost | Risk |
| --- | --- | --- | --- |
| Database per tenant | Highest | Highest | Many databases to migrate |
| **Schema per tenant** | High | Moderate | Migrations per schema |
| Tenant id column | Lowest | Lowest | One missing filter exposes data |

## 2.3 Access control

Sandhu et al. (1996) define role-based access control, standardised as ANSI/INCITS 359-2004. A role such as "head of department" has meaning only for a department, so this project attaches a **scope** (a unit of the university's own hierarchy and everything below it) to each role assignment. This is a design judgement of the project, evaluated by scenarios rather than taken from the cited sources.

## 2.4 Integrity and approvals

Clark and Wilson (1987) argue that commercial integrity depends on well-formed transactions and separation of duty. Marks, student status and programme changes are such records, so the project requires configured approval chains in which the requester cannot decide and no one approves two steps of one request.

## 2.5 Law

The Data Protection and Privacy Act, 2019 (Uganda, 2019) sets principles of data protection and rights of data subjects, including rights in relation to automated decision-taking. The design keeps decisions about marks and status with people and limits automation to routine steps. The Act is used as a design driver only; no legal review was done.

## 2.6 Payments and verifiable documents

Payment reference numbers that a payer quotes at a bank are common in public-sector collection in the region; the design here uses a check digit (Luhn algorithm) to catch typing errors, a fixed amount and expiry, and an idempotent partner interface. Verifiable digital credentials (for example the W3C Verifiable Credentials data model and Open Badges) are a relevant direction. **These last two points are described from general knowledge and are not supported by sources in the reference list; they must be verified and cited before submission.**

## 2.7 Evaluation lenses

Design science (Hevner et al., 2004; Peffers et al., 2007) guides the method. The DeLone and McLean (2003) success model and Davis (1989) technology acceptance model inform what to measure; Brooke (1996) and Lewis and Sauro (2018) give the SUS and its benchmark of 68.

## 2.8 Gap

The sources describe adoption, satisfaction and organisational factors. They do not describe a design in which a university configures its own hierarchy, roles, rules and approval chains inside a shared multi-tenant system, nor graduate-document transparency as a design goal. The project does not claim that existing systems lack such features, because their documentation is limited.

---

# Chapter 3: Methodology

## 3.1 Research design

**Design science research** (Hevner et al., 2004; Peffers et al., 2007): problem identification, objectives, design and development, demonstration, evaluation, communication. The artefact is the system; the knowledge is the design and the evidence about it.

## 3.2 Requirements discovery

* Review of literature and public information on university systems (Chapter 2).
* A stakeholder brief from the client-side perspective of the project owner: universities must define their own hierarchy, assistants and rules; routine official steps may be automated but personal student work must stay with students; the interface must be modern and usable on phones.
* Thematic analysis of a **WhatsApp group chat** of graduates about delayed certificates and transcripts (themes only; anonymised; see below and `docs/STUDENT_FEEDBACK_ANALYSIS.md`).

**Data source disclosed.** One secondary source is a **WhatsApp group-chat export** of graduates of a university (institution withheld), covering about three days and about 100 messages in December 2026, which was made available to the author. It was read as a **thematic, informal source of requirements evidence**. It is anonymised here (no names, numbers, institution or quotations), it is one-sided, and the consent of the group members to use it was not obtained individually; the use is therefore limited to unattributed themes, and it should be replaced or confirmed by interviews with consenting participants.
* Interviews with university staff and students were **planned** (guide in the proposal, Appendix A) but **not carried out** at the time of writing.

## 3.3 Development process

Iterative and incremental, with this order of cycles: (1) tenancy, sign-in, admissions; (2) courses, registration; (3) results, fees; (4) hierarchy, scoped roles, settings; (5) approvals, automation, self-service; (6) front end, documentation; (7) grading policy, terms, PRN payments, learning, documents and help desk.
A feature was done when its rule was in a service function with a docstring, at least one test covered it, local checks passed before pushing, and the documentation was updated.

## 3.4 Tools

| Area | Tool |
| --- | --- |
| Back end | Python 3.12, Django 5.2, Django REST Framework, django-tenants, PostgreSQL |
| Front end | React 18, TypeScript, MUI 6, Redux Toolkit Query, Zod, Vite, Vitest, qrcode.react |
| Quality | ruff (lint, docstring rules), Django checks, migration check, pytest (pytest-django, pytest-xdist, pytest-cov), TypeScript compiler |
| Delivery | Git and GitHub, GitHub Actions (written; not running for lack of credits), Render, Neon, GitHub Pages (configured; not deployed) |
| Documentation | Markdown, Mermaid diagrams, pandoc for Word copies |

## 3.5 Evaluation method

| Evidence | Method | Status |
| --- | --- | --- |
| Correctness and isolation | Automated tests and a scripted live end-to-end run | Done |
| Configurability | Scenarios S1 to S24 | Covered by tests and the run (6.3) |
| Usability | Task-based test and SUS on phones | Not yet carried out (6.6) |
| Performance | Response times; cold start on the free tier | Response times measured locally (6.6); free-tier cold start not measured |

## 3.6 Ethical considerations

Invented data in the system; no real student records. A real **WhatsApp group-chat export** was used only as anonymised themes, without names, numbers, institution or quotations. Payments: no card or account numbers are stored; partner keys are hashed. The public verification page returns minimal data and is rate limited. Participants in any future study need informed consent, voluntary participation and anonymity.

---

# Chapter 4: System analysis and design

## 4.1 Requirements

### Functional

| ID | Requirement |
| --- | --- |
| F1 | A university defines its own hierarchy levels and units |
| F2 | A university defines roles from permissions and assigns them at a unit |
| F3 | Authority applies within the unit and below only |
| F4 | Assistants have a different permission set; heads can delegate for a limited time |
| F5 | Settings: marks limits, clearance percentage, registration kinds, number format |
| F6 | Admission creates the login, student record and student number |
| F7 | Registration checks capacity, prerequisites, credit limit, clashes and fee clearance |
| F8 | Lecturers enter marks; publication needs the approval chain |
| F9 | Students see approved results, GPA and invoices |
| F10 | Finance records payments with unique references and no over-payment |
| F11 | Routine steps are automated; failures are logged |
| F12 | Students edit only personal fields; sensitive changes need approval |
| F13 | Google Workspace sign-in, invite-only |
| F14 | Registrar defines the grading scale and degree classes |
| F15 | Administrator chooses semesters or trimesters |
| F16 | CGPA and classification follow the retake policy |
| F17 | Students generate PRNs (check digit, exact amount, expiry) |
| F18 | Partner channels validate and report payments idempotently |
| F19 | Students see resources and assignments only for registered courses; lecturers mark |
| F20 | Graduation clearance with named items; certificate refused until cleared |
| F21 | Document requests with delivery options, timeline and courier tracking |
| F22 | Issued documents have a code and QR; public verification; help desk with deadlines |
| F27 | Rolling intake: the coordinator submits a programme's modules once (stage, core or elective, the terms each runs in); each student's progress is worked out from approved results and their next courses are proposed from what they have not passed, whatever their intake date |
| F28 | The university switches parts (modules) on or off: Admissions, Fees, Courses, Results, Learning, Documents, Help desk; a switched-off part disappears from the menus and its API refuses; needs between parts are enforced; the setup wizard asks first |
| F29 | A university's own admission portal reports applicants to this system with a key, safely repeatable, and can read back the status and student number |
| F31 | Each university defines its own admission: a provisional offer with a letter written from its own text, a checklist of conditions, online acceptance, and full admission once all are met (modelled on a real provisional admission letter and acceptance form) |
| F32 | Each university defines its own payment plans (deposit percent, number of parts, days apart); the student chooses one before paying and sees the schedule |
| F33 | The registrar designs the wording of the certificate, transcript, letter and statement of results (with the student's facts filled in), the signatory and the footer; a university can switch on automatic issue, so an eligible, cleared request is issued at once; the wording is frozen into each document when issued |
| F34 | Coordinators, heads of department and deans choose each course's lecturer and design the weekly timetable within their own unit, with venue and lecturer clash checks; students see the lecturer and their own timetable |
| F30 | Leadership roles exist ready-made: Chancellor, Vice Chancellor, two Deputy Vice Chancellors and the University Secretary, usable in approval chains |
| F24 | Each role has its own home page (student, lecturer, coordinator, registry, finance, admissions, administrator) showing its own figures and shortcuts |
| F25 | The university decides whether students register and drop themselves, and each switch hides the button and is enforced by the server |
| F26 | A Programme Coordinator, a lecturer within a unit, assigns the term's courses to a programme's students who accept to join, or accepts or rejects student requests to register or drop; the way is a university rule (`self`, `request`, `assigned`) |
| F23 | Continuing students generate, at once and without approval, a statement of their approved results to date that employers can verify online; the university can switch it off |

### Non-functional

N1 isolation between universities; N2 usability on phones; N3 maintainability; N4 affordability; N5 security; N6 traceability; N7 transparency to the student; N8 data minimisation on public pages; N9 payment safety.

## 4.2 Actors and use cases

```mermaid
flowchart LR
    Stu((Student)) --> UC1[Register for courses]
    Stu --> UC2[View results, CGPA and fees]
    Stu --> UC14[Generate a PRN and pay]
    Stu --> UC15[Resources and assignments]
    Stu --> UC16[Request and track documents]
    Stu --> UC17[Open a help-desk ticket]
    Lec((Lecturer)) --> UC5[Enter marks, mark assignments]
    Head((Head / Dean)) --> UC6[Approve or reject requests]
    Reg((Registrar)) --> UC18[Define grading scale]
    Reg --> UC19[Clear students, handle document requests]
    Fin((Finance)) --> UC8[Issue invoices, manage channels]
    Adm((Administrator)) --> UC9[Structure, roles, settings, chains]
    Bank((Bank or mobile money)) --> UC20[Validate PRN, report payment]
    Anyone((Anyone)) --> UC21[Verify a document]
    Sys((System)) --> UC12[Invoice on admission, enrol core courses]
```

## 4.3 Architecture

```mermaid
flowchart TB
    Browser[React app on phone or computer] -->|HTTPS, JWT, X-University| API[Django REST API]
    Bank[Partner bank or mobile money] -->|Channel key| API
    Public[Anyone with a code] -->|Public verify| API
    API --> Pub[(Public schema: universities, domains)]
    API --> T1[(Schema: University A)]
    API --> T2[(Schema: University B)]
```

Each university is a PostgreSQL schema. The API finds the university from the domain or, on single-address free hosting, from the `X-University` header. Tokens carry a tenant claim and are rejected by any other university.

**Two deployment modes.** The same two container images run either **hosted** (the University SIS team runs one installation for many universities, each at its own domain) or **on-premise** (one university on its own server). A university chooses at the start. Hosted universities are created by the platform team in a **Platform Console**; an on-premise installation shows a one-time **install screen** protected by a code printed in the server log. In both cases the university's administrator then answers a **setup wizard** whose answers configure the system and decide later questions.

```mermaid
flowchart LR
    U[sis.niu.ac.ug] --> C[Caddy: HTTPS]
    C -->|/api| A[sis-api: Django]
    C -->|other paths| W[sis-web: React on nginx]
    A --> D[(PostgreSQL: one schema per university)]
```

Django apps: `universities`, `accounts`, `core`, `access`, `academics`, `courses`, `results`, `fees`, `approvals`, `automation`, `learning`, `credentials`, `support`, `onboarding`. Each has models, services (rules), serializers, views and urls. Views stay thin; services raise `DomainError` with a code which the API turns into a clear response.

## 4.4 Data design

```mermaid
erDiagram
    OrgLevel ||--o{ OrgUnit : has
    OrgUnit ||--o{ OrgUnit : parent
    OrgUnit ||--o{ Programme : owns
    Role ||--o{ RoleAssignment : given
    User ||--o{ RoleAssignment : holds
    Programme ||--o{ Student : enrols
    Student ||--o{ Registration : makes
    Offering ||--o{ Registration : receives
    Registration ||--o| Result : gets
    Student ||--o{ Invoice : owes
    Invoice ||--o{ PaymentReference : "PRN for"
    PaymentReference ||--o| Payment : settles
    PaymentChannel ||--o{ Payment : reports
    Offering ||--o{ Assignment : sets
    Assignment ||--o{ Submission : receives
    Student ||--o{ DocumentRequest : makes
    DocumentRequest ||--o{ DocumentEvent : logs
    DocumentRequest ||--o| IssuedDocument : yields
    ClearanceItem ||--o{ ClearanceStatus : tracks
    Student ||--o{ Ticket : opens
    Ticket ||--o{ TicketMessage : holds
    ApprovalFlow ||--o{ ApprovalStep : has
    ApprovalRequest ||--o{ ApprovalDecision : records
```

## 4.5 Key design decisions

| Decision | Alternative | Reason | Cost |
| --- | --- | --- | --- |
| Schema per tenant | Tenant id column | A missing filter cannot leak data | Migrations run per schema |
| Hierarchy as data with materialised path | Fixed Faculty and Department | Universities differ | Paths to maintain |
| Roles as university data, with scope | Fixed roles | University owns authority structure | Protected admin role needed |
| Approval chains copied into requests | Live reference | Editing a chain cannot weaken a request in progress | Duplication |
| Grading and calendar as settings and tables | Constants | RQ7 | Validation needed to stop incoherent scales |
| Student-generated PRN with exact amount and expiry | One fixed PRN per invoice | Student chooses part or full payment; exact amount makes matching safe | A new PRN replaces the old |
| Idempotent partner notice on the partner's reference | Trust one call | Retries are normal; no double counting | Extra lookup |
| Public verification with minimal fields | Full record | Data minimisation (N8) | Less detail for the checker |
| Links instead of uploads | File storage | Free-tier hosting has no durable disk | Less convenient |

## 4.6 Process models

**PRN payment.**

```mermaid
sequenceDiagram
    participant S as Student
    participant SIS as SIS
    participant B as Bank or mobile money
    S->>SIS: Generate PRN (amount optional)
    SIS-->>S: PRN, exact amount, expiry
    S->>B: Pay exactly that amount quoting the PRN
    B->>SIS: Validate PRN
    SIS-->>B: Payer, amount, expiry
    B->>SIS: Report payment (PRN, amount, reference)
    SIS->>SIS: Record payment, mark PRN paid, notify, automate
    SIS-->>B: Receipt (same reference returns same receipt)
```

**Graduation documents.**

```mermaid
flowchart TD
    A[Request document] --> B{Certificate?}
    B -- yes --> C{Credits and CGPA meet rules?}
    C -- no --> X1[Refused: shows what is needed]
    C -- yes --> D{All clearance items cleared?}
    D -- no --> X2[Refused: names items and offices]
    D -- yes --> E[Approval chain]
    B -- no --> E
    E -- rejected --> X3[Rejected with reason]
    E -- approved --> F[Issued with code and QR]
    F --> G{Delivery}
    G -- digital --> H[Ready now]
    G -- collect --> I[Ready, then handed over]
    G -- courier --> J[Dispatched with tracking, then delivered]
```

## 4.7 Security design

| Threat | Control |
| --- | --- |
| Reading another university's data | Schema per tenant; tenant-bound tokens |
| Privilege creep | Least-privilege roles; scope; protected admin role |
| Self-approval, collusion | Requester cannot decide; one person cannot approve two steps |
| Account takeover by guessing | Throttled login; password rules |
| Fake Google sign-in | Server-side ID-token verification, domain, verified email, invite-only |
| Double payment, double booking | Unique references; row locks; idempotent partner notices |
| Wrong or replayed payment | Exact amount, expiry, check digit, replaced PRN refused |
| Partner key theft | Hash only stored, shown once, revocable |
| Forged or withdrawn document | Code and frozen snapshot; revocation shown on verification |
| Scraping verification codes | 12-character codes, throttle 30 per minute |
| Student tampering | Students edit only their phone |

## 4.8 Interface design

Mobile first (bottom navigation on phones, side menu on larger screens), navigation built from the user's permissions, plain language, one main action per screen, error messages that say what to do next, a navy and gold academic palette, and print styles for documents. Screenshots are in the user manual.

---

# Chapter 5: Implementation

## 5.1 Code organisation and size

| Part | Size (approx.) |
| --- | --- |
| Back-end application code (14 apps, excluding migrations and tests) | 9,300 lines |
| Back-end tests | about 2,400 lines, 193 tests |
| Front-end code (TypeScript) | 5,500 lines |
| Containers and deployment | 2 Dockerfiles, 3 compose files, 1 Caddyfile, backup and restore scripts |
| Documentation | proposal, research, architecture, API, deployment, manual, demonstration script, working paper, this report |

## 5.2 Selected implementation details

**Tenant isolation.** `django-tenants` creates a schema per university. Tokens carry the tenant and `accounts/authentication.py` rejects them elsewhere.

**Scope.** Each unit stores a path such as `/1/4/`; "within scope" is a prefix test, so one indexed query filters a list.

**Grading.** `replace_grade_scale` validates the whole scale before replacing it, so the system cannot be left with a scale that has a gap. Existing grades are not rewritten. `build_transcript` groups results by term, applies the retake policy, calculates term GPA, CGPA, credits and classification.

**Calendar.** `academics.term_system` names terms "Semester" or "Trimester". A validator refuses to return to semesters while a third term exists.

**PRN.** A 13-digit number with a Luhn check digit (`fees/prn.py`). `generate_reference` cancels the earlier pending PRN for the invoice. `record_payment_by_prn` runs in one transaction with the invoice locked, checks status, expiry and exact amount, and returns the earlier receipt when the partner repeats a reference.

**Partner channels.** `Authorization: Channel <key>`; only the SHA-256 hash is stored; the key is shown once and can be revoked.

**Learning.** Resources and assignments belong to course offerings; a student sees only offerings they are registered in; marked submissions are locked.

**Documents.** Issuing freezes a data snapshot and a 12-character code (`XXXX-XXXX-XXXX`). The certificate rule checks credits, CGPA and every clearance item and returns a message naming what is missing. Revocation changes the public result to "withdrawn".

**Help desk.** The due time is set from `support.response_hours`; "overdue" is computed.

**Deployment modes and routing.** `config/middleware.py` chooses the tenant by header (shared demo address only), then by domain, then, on-premise only, falls back to the installation's single university or to the install screen. Unknown addresses get a JSON 404 rather than another university's data; a paused university answers 403. `DEPLOYMENT_MODE` is the only difference between the modes.

**Module map for rolling intake.** A semester university can say "year 2, semester 1" because everyone starts together. A trimester university admits all year, so students who joined months apart sit in the same classes and nobody can keep track by calendar position. The design replaces position with completion. `Curriculum` gained `stage` (an order, not a date) and `offered_terms` (the trimesters a module runs in); prerequisites already existed on `Course`. `courses/progress.py` builds a student's progress from approved results: each module is passed, failed, in progress, offered, or remaining, with the reason when it is not available (a prerequisite is missing, it does not run this term, it is not on offer yet, or the credit limit would be exceeded). The next term's proposal is the core modules still owed whose prerequisites are passed and that run now, retakes first and then the lowest stage, up to the programme's credit limit. The coordinator submits all modules in one upload and presses one button to offer every student their own next courses, and each student accepts. Two students who joined in different terms therefore receive different offers from the same map, and graduation is judged on the map being complete. A semester university is the special case where everyone shares a start.

**Modules.** Universities rarely replace everything at once and some already run a part well, such as an admission portal. `core/modules.py` is a registry like the settings and approval registries: each module declares its name, what it needs and the API paths it owns. A setting `modules.enabled` holds the parts a university uses (everything is on by default, and the wizard asks first). One middleware answers `module_disabled` for a switched-off part, so the rule cannot be forgotten in an individual view; the profile lists the enabled parts so the screens hide the menus, home shortcuts and pages. Nothing is deleted when a part is switched off. The admission portal integration reuses the payment-channel key mechanism with a new kind: the key may only call the applications endpoint, a bank key may not, and the portal's own reference makes a repeated call update the same application. An admitted applicant is created through the same service as an applicant admitted here, so the student number, login and automation rules are identical.

**Setup wizard.** `onboarding/steps.py` is a registry like the settings and approval registries. Each step declares questions (optionally shown only when an earlier answer matches), whether it applies, defaults read from the current configuration, and an `apply` function that calls the ordinary services. Answers are stored as `"step.question"`, so later steps read earlier ones: choosing "faculties only" in the structure step makes the Dean, not a Head of Department, the first approver in the approvals step; choosing Google sign-in asks for the Workspace domain; a university that already has a structure skips that step with the reason shown. The NIU example is created by calling the same steps with NIU's answers (`universities/examples.py`), so the demonstration exercises the real path.

**Platform Console and install.** Operators are staff accounts of the public schema; their tokens are bound to it like any other tenant's. Onboarding creates the schema, seeds defaults, creates the first administrator with a one-time password (the web app forces a change at first sign-in) and returns the DNS record to add. The on-premise setup code is stored only as a hash and destroyed after use. Caddy issues certificates on demand only for domains the API confirms (`/internal/tls-allowed/`).

**Containers.** `backend/Dockerfile` and `frontend/Dockerfile` build independent images; the web image writes `config.js` from environment variables at start-up, so one build serves every university and mode. `deploy/hosted` and `deploy/onprem` add PostgreSQL, Caddy and, on-premise, a nightly backup container with a restore script.

**Docstrings and documentation.** Lint enforces docstrings on application code; every document in the repository is linked from the README.

## 5.3 Screens

Figures are in `docs/images/` and `docs/images/manual/` (student home, fees with PRN, results with CGPA, learning, documents and clearance, printable document with QR, public verification, help; and, on desktop, structure, roles, approvals, grading, settings, channels, desk, tickets). 

**Student screens (phone).**

![Figure 5.1: Student home on a phone](images/manual/m-home.png){width=35%}

![Figure 5.2: Fees: invoice, receipts and PRN payment](images/manual/m-fees.png){width=35%}

![Figure 5.3: Results with terms, CGPA and degree class](images/manual/m-results.png){width=35%}

![Figure 5.4: Documents: graduation clearance, requests and tracking](images/manual/m-documents.png){width=35%}

**Office and administrator screens (desktop).**

![Figure 5.5: University structure](images/desktop-structure.png){width=90%}

![Figure 5.6: Registrar grading scale and degree classes](images/manual/d-grading.png){width=90%}

![Figure 5.7: Registrar desk for document requests](images/manual/d-desk.png){width=90%}

![Figure 5.8: Public verification page](images/manual/d-verify.png){width=70%}

## 5.4 Challenges and how they were handled

| Challenge | Handling |
| --- | --- |
| Per-invoice automatic PRN did not let students choose an amount | Redesigned as student-generated PRNs with expiry; migrations regenerated; tests rewritten |
| A model field named `check` clashed with Django's `Model.check` | Renamed to `rule` |
| A migration created a step-less approval flow in new universities | Migration skips when no registrar role exists; seeding adds the step |
| Reverse-name clash between payment and PRN | Explicit `related_name` |
| Login throttle broke scripted runs | Server restarted between runs in the end-to-end script |
| No GitHub Actions credits | Checks run locally before every push (`backend/scripts/check.sh`) |
| Tests that created a university could not drop its schema inside the test transaction ("pending trigger events") | Rely on the transaction rollback to remove the schema; reset the connection to the public schema between tests |
| After finishing the wizard the app returned to the wizard, because the cached profile still said "not complete" | Update the cached profile before navigating |
| One-time passwords were stored with "must change" but the web app never asked | A change-password screen now appears before anything else |

---

# Chapter 6: Testing, results and evaluation

## 6.1 Test strategy

| Level | What | Tool |
| --- | --- | --- |
| Service and API tests | Registration, fees, marks, approvals, automation, scope, grading, PRNs, learning, documents, support | pytest |
| Isolation tests | Two real tenant schemas side by side | pytest fixtures that create the schemas |
| Security tests | Forged tokens, other tenants, other students, wrong roles, hostile input, headers, dependencies | `scripts/security_scan.py`, pip-audit, npm audit, bandit |
| Deployment and wizard tests | Routing by address and mode, install code, Platform Console, every wizard step and its conditions, the NIU example | pytest |
| Front-end tests | Validation schemas and helpers | Vitest |
| Static checks | Lint, type check, migration check | ruff, tsc, Django |
| End-to-end run | Whole student life cycle against a live server | Script |

## 6.2 Results of automated checks

| Check | Result (16 December 2026) |
| --- | --- |
| Back-end tests | 193 run, 193 passed with pytest (about 2 minutes, in parallel); 89% of back-end code covered |
| Lint (ruff, docstring rules) | No findings |
| Django system check and `makemigrations --check` | Clean |
| Front-end type check | No errors |
| Front-end tests | 10 passed |
| Front-end production build | Succeeded |
| Security scan | 47 of 47 attack checks passed; dependency audits clean (see `docs/SECURITY_TEST.md`) |

## 6.3 Requirements and scenario results

| Requirement | Evidence |
| --- | --- |
| F1 to F4 | `HierarchyTests`, `ScopedWriteTests`, `DelegationTests` |
| F5, F7, F10 | `SettingsTests`, `RegistrationRuleTests` |
| F6, F11 | `AutomationTests` |
| F8 | `ResultApprovalTests` |
| F12 | `StudentSelfServiceTests` |
| F13 | `GoogleLoginTests` (mocked tokens) |
| F14 to F16 | `GradingConfigTests`, `TermSystemTests`, `CgpaTests` |
| F17, F18 | `PrnPaymentTests` |
| F19 | `LearningTests` |
| F20 to F23 | `DocumentTests`, `ResultsStatementTests`, `SupportTests` |
| F24 | Checked on screen for student, lecturer and registrar (`frontend/src/pages/home`) |
| F25, F26 | `RegistrationRuleTests`, `CoordinationTests` |
| F27 | `ModuleMapTests` (and checked on screen: My progress, Coordination) |
| F28 | `ModuleTests`; Modules page checked on screen |
| F29 | `ExternalAdmissionPortalTests` |
| F30 | `AdministrationRoleTests` |
| F31 | `ConfigurableAdmissionTests` |
| F32 | `PaymentPlanTests` |
| F33 | `DocumentTemplateTests` |
| F34 | `TeachingPlanTests` |
| N1 | `TenantIsolationTests` |

| Scenario | Outcome |
| --- | --- |
| S1 Two different hierarchies | Passed (hierarchy tests; no code change) |
| S2, S3 Head and assistant; acting cover | Passed |
| S4, S5 One or two approval steps | Passed |
| S6 Clearance percentage | Passed |
| S7 Marks split | Passed |
| S8 Failing automation rule | Passed: admission succeeds, failure logged |
| S9 Replace grading scale | Passed; scale with a gap refused |
| S10 Semesters to trimesters | Passed |
| S11 Part payment by PRN then the rest | Passed in tests and in the live run |
| S12 Certificate blocked by one clearance item | Passed: message named "Department, Library" until cleared |
| S13 Courier delivery | Passed: tracking reference shown to the student |
| S14 Overdue ticket | Passed |
| S19 Rolling intake: students who joined at different times get different next courses; retakes first; credit limit kept; one upload of all modules | Passed in tests (`ModuleMapTests`) |
| S20 A module is switched off and back on | Passed: API answers `module_disabled`, other parts unaffected, restored when on; needs enforced; only the administrator changes it |
| S23 The registrar designs a certificate and issuing becomes automatic | Passed: fields filled from the student's record, unknown fields refused, later edits do not alter issued documents, only the registrar can edit, automatic issue needs no approval and the default keeps the approval chain |
| S24 A head of department chooses a lecturer and sets the timetable | Passed: scope respected (another department refused), clashes refused, lecturer told, student sees name and timetable |
| S22 A university defines a 50/50 plan and a student pays by plan | Passed: parts add up to the invoice, payments cover parts in order, plan locked after first payment, other students cannot change it, a plan the university does not offer is refused |
| S21 An existing admission portal reports applicants | Passed: 201 then 200 on repeat, an admitted applicant gets a traceable student number, keys not interchangeable, bad programme refused |
| S16 Assigned courses: coordinator assigns, student accepts, a full course is refused on acceptance, declined offers end | Passed in tests |
| S17 Request mode: coordinator accepts or rejects with a reason; drop needs the coordinator | Passed in tests |
| S18 Only a coordinator in scope can decide or assign | Passed: lecturer, student and other units refused |
| S15 Continuing student gets a verifiable statement of results | Passed in tests: issued at once, public check shows results to date, same-day repeat reuses it, none without approved results |

## 6.4b Security testing

The author ran 47 scripted attack checks against a production-mode copy of the system, plus dependency and code scanners. All checks passed; two front-end libraries with open advisories were upgraded and production transport settings were added. The scope, every check, the accepted items and what was not done (notably, no professional penetration test) are in `docs/SECURITY_TEST.md`.

## 6.4a Deployment end-to-end runs

**Hosted bundle** (`deploy/hosted`, local, 16 December 2026). `docker compose up` created the platform, an operator and both example universities. A script then checked 31 behaviours over HTTP through Caddy, and all passed: the console signs in an operator and lists universities; onboarding *Example Institute of Technology* returns a one-time password; its administrator must change it; the seven wizard steps apply (Google domain recorded, *Faculties with departments*, semesters, 4-point scale, 60 % clearance, strict approvals giving Head of Department, then Dean, then Registrar); finishing marks setup complete in the profile and in the console; pausing makes the address answer "paused" and resuming restores it; university tokens are refused by the console and console endpoints do not exist at university addresses; the NIU example runs on trimesters with 50 % clearance; an unknown address gets a 404. The same flow was clicked through in Chrome with no page errors.

**On-premise bundle** (`deploy/onprem`). The server printed a setup code; the install screen refused a wrong code, accepted the right one and created the university; the wizard then asked for the address and showed the DNS A record. A backup was taken and restored with `restore.sh`, after which the administrator could still sign in at an arbitrary address of the server.

## 6.4 Live end-to-end run

Against a live local server and database the script completed: finance issued invoices; the student generated a PRN for 500,000 and paid in the sandbox; a PRN for the remainder was paid; core courses were enrolled automatically; an assignment was handed in and marked; the registrar set a new grading scale; marks were entered, submitted and approved; the transcript showed CGPA 5.00, "First Class", 8 credits and the term "2026/2027 Semester 1"; a digital transcript was approved and verified publicly; a certificate was refused with "Clearance is outstanding: Department, Library"; once cleared, a courier letter was requested, approved and dispatched with a tracking reference; a ticket was opened and answered. These figures come from demonstration data.

## 6.5 Answers to the research questions

| RQ | Answer supported by the evidence | Limit |
| --- | --- | --- |
| RQ1 | Hierarchy, roles, settings, grading, calendar, approvals and automation can all be data; marks structure beyond the configured limits, and wholly different academic models, cannot | Tested on invented configurations, not on real universities |
| RQ2 | Scoped roles with assistants and expiring delegation passed the scope tests | Not tested against a real university's statutes |
| RQ3 | Chains with separation of duty passed; self-approval and double approval were refused | |
| RQ4 | Automation limited to invoicing and core enrolment, with failures logged, never changed a student's own choice | |
| RQ5 | Isolation tests passed; local response times are low (6.6) | Cost and cold start on a free tier not measured |
| RQ6 | **Left open**: the usability study has not yet been carried out | See 6.6 |
| RQ7 | Registrar-owned scale, classes, retake policy and calendar worked without code change | |
| RQ8 | PRN rules and idempotent partner API passed tests | Sandbox only; no live provider |
| RQ9 | The system gives the information that the chat themes lacked (named holds, timeline, deadlines, verification) | Not tested with graduates; effect on waiting time unknown |

## 6.6 Performance measurements and the usability study

**Response times (measured).** The measurement below was run against the system on the development machine (2 CPU cores, local PostgreSQL, Django development server, demonstration university, 16 December 2026). Each request was repeated 100 times after one warm-up request; sign-in was repeated 5 times because login is throttled to 10 per minute.

| Request | Median (ms) | 95th percentile (ms) | Runs |
| --- | --- | --- | --- |
| Sign-in | 178 | 209 | 5 |
| Profile | 42 | 52 | 100 |
| Course offerings | 18 | 26 | 100 |
| Student list | 21 | 31 | 100 |
| University structure tree | 18 | 26 | 100 |
| Settings | 18 | 23 | 100 |
| Roles | 12 | 15 | 100 |

These figures describe the server on a local machine with no network delay and a small data set. They show that the rules and queries are cheap at demonstration scale. They do **not** describe hosting on a free tier, where network latency, idle start-up time and a larger data set would add to them, and they are not a load test.

**Usability study (not yet carried out).** The usability evaluation described in section 3.5, with tasks on a phone and the System Usability Scale, has not yet been carried out with participants, so no usability score is reported and research question RQ6 is left open. The study will be run with volunteers under the supervisor's guidance. The tasks are: sign in; generate a PRN and read the amount; find a result and the CGPA; open an assignment and hand in; request a transcript and find its status; open a help ticket. For each task the study will record whether it was completed unaided, the time taken and errors, and then the SUS score will be compared with the benchmark of 68 (Lewis & Sauro, 2018). The usability of the screens has so far been checked only by the author while building and photographing them, which is not an independent evaluation.

**Interviews.** The interviews planned in the proposal were not carried out.

---

# Chapter 7: Discussion

**What worked.** Treating differences between universities as data kept one code base. The service layer made rules readable and testable. Scope plus approval chains gave a credible answer to "who may do what" without per-university code. Changing the payment design after the project owner asked for students to generate their own PRNs improved the product: the exact amount and expiry made automatic matching safe.

**What the WhatsApp group chat taught.** The problems were failures of information, not of storage. Features that expose status, holders, deadlines and verification address that, but they do not make a university answer on time. A system can show an overdue ticket; people must still act. Recognition of a degree by another institution is decided by that institution, so the system can supply proof of authenticity, not acceptance.

**Threats to validity.** The evaluation used invented configurations designed by the author, which risks confirming the design. The chat evidence is one-sided. The tests show that rules behave as intended, not that the rules are the right ones for any real university. Several references were cited from memory or lack complete author details and need checking.

**Comparison with existing systems.** The report makes no claim that systems such as ACMIS lack these features; their internal documentation is not public.

**Ethics and law.** Invented data only; DPPA used as a design driver, not as a compliance finding. A real deployment needs legal review, a data-protection assessment and agreed retention rules.

---

# Chapter 8: Conclusion and recommendations

## 8.1 Conclusion

The project produced a working, tested and documented multi-tenant SIS in which each university configures its structure, roles, grading, calendar, approvals and automation, and in which students pay by self-generated PRN, reach their learning materials and marks, and can follow and verify the documents they need at graduation. All nine objectives were met in the artefact; the usability and performance parts of objective O5 remain to be completed and reported.

## 8.2 Recommendations

1. Carry out the usability study (section 6.6) with volunteers under the supervisor's guidance and measure the system on the chosen hosting.
2. Before any real use: legal and data-protection review, a security test, and agreement with a bank or mobile-money partner for live PRN integration.
3. For universities: publish a graduation timeline, name an owner for graduate documents, release a digital verifiable transcript when a graduate is cleared, and answer tickets within a stated time (see `STUDENT_FEEDBACK_ANALYSIS.md`).

## 8.3 Future work

A professional penetration test; referral discounts and deferral requests in admissions; invitation emails for onboarded administrators; a one-step move of a university between hosted and on-premise (today a manual schema export and restore); published, versioned container images; live payment partners; digitally signed QR codes and open credential formats; cohort status board and announcements; escalation of overdue tickets; email and SMS notices; file uploads; Google directory synchronisation; audit exports and reports; an offline-first mobile app.

---

## References

Asiimire, A., Masagazi, J. Y., & Turyahabwe, R. (2026). ICT-supported academic management efficiency at Uganda Christian University, Uganda: Experiences of academic management actors. *East African Journal of Education Studies, 9*(4), 359-377. https://doi.org/10.37284/eajes.9.4.6159

Atukunda, P., Khabusi, S. P., & Othieno, J. (2024). Analysis of user satisfaction of e-learning systems in Uganda using DeLone and McLean model. *Discover Education, 3*, Article 194. https://doi.org/10.1007/s44217-024-00304-6

Bezemer, C.-P., & Zaidman, A. (2010). Multi-tenant SaaS applications: Maintenance dream or nightmare? In *Proceedings of the 4th International Joint ERCIM/IWPSE Symposium on Software Evolution* (pp. 88-92). ACM.

Brooke, J. (1996). SUS: A "quick and dirty" usability scale. In P. W. Jordan et al. (Eds.), *Usability Evaluation in Industry* (pp. 189-194). Taylor & Francis.

Chong, F., & Carraro, G. (2006). *Architecture strategies for catching the long tail*. Microsoft Corporation (MSDN).

Clark, D. D., & Wilson, D. R. (1987). A comparison of commercial and military computer security policies. In *Proceedings of the 1987 IEEE Symposium on Security and Privacy* (pp. 184-194). IEEE.

Davis, F. D. (1989). Perceived usefulness, perceived ease of use, and user acceptance of information technology. *MIS Quarterly, 13*(3), 319-340.

DeLone, W. H., & McLean, E. R. (2003). The DeLone and McLean model of information systems success: A ten-year update. *Journal of Management Information Systems, 19*(4), 9-30.

Hevner, A. R., March, S. T., Park, J., & Ram, S. (2004). Design science in information systems research. *MIS Quarterly, 28*(1), 75-105.

*Huria* review. (2026). Digital student management systems in East African higher education: A systematic review of managerial practices. *Huria, 33*(2). https://doi.org/10.61538/huria.v33i2.2118 (authors not shown on the page consulted; complete the citation from the journal's PDF before submission.)

International Committee for Information Technology Standards. (2004). *ANSI/INCITS 359-2004: Role Based Access Control*. https://csrc.nist.gov/projects/role-based-access-control

Lewis, J. R., & Sauro, J. (2018). Item benchmarks for the System Usability Scale. *Journal of Usability Studies, 13*(3), 158-167.

Peffers, K., Tuunanen, T., Rothenberger, M. A., & Chatterjee, S. (2007). A design science research methodology for information systems research. *Journal of Management Information Systems, 24*(3), 45-77.

Sandhu, R. S., Coyne, E. J., Feinstein, H. L., & Youman, C. E. (1996). Role-based access control models. *IEEE Computer, 29*(2), 38-47.

The Independent (Uganda). (n.d.). *Public universities develop new students registration system*. https://www.independent.co.ug/public-universities-develop-new-students-registration-system/

Uganda. (2019). *Data Protection and Privacy Act, 2019* (Act 9 of 2019). https://www.ulii.org/akn/ug/act/2019/9


_Note on references._ The *Huria* review lacks author names; complete from the PDF. Statements in section 2.6 on payment reference numbers, W3C Verifiable Credentials and Open Badges are not yet supported by listed sources.

---

# Appendices

## Appendix A: Requirement and test traceability

See `docs/RESEARCH.md`, section 6.1, and section 6.3 above.

## Appendix B: Usability materials

Interview guide, SUS items, consent template and task list are in the proposal (Appendices A to D).

## Appendix C: Repository layout

| Path | Content |
| --- | --- |
| `backend/` | Django applications, tests, `scripts/check.sh` |
| `frontend/` | React application |
| `docs/` | Proposal, research, architecture, API, deployment, manual, working paper, this report |
| `deploy/hosted`, `deploy/onprem` | Docker Compose bundles for the two deployment modes, shared Caddyfile, backup and restore scripts |
| `compose.yml` | Development environment (database, API with reload, Vite) |
| `render.yaml` | Free demo hosting blueprint |

## Appendix D: Sources for the case context

Nexus International University. (n.d.). *Accreditation*. https://niu.ac.ug/?p=3981 · *About NIU*. https://niu.ac.ug/about-niu/ · *Home page* (five faculties, intakes). https://niu.ac.ug/ · *Study at NIU* (schools and programmes). https://niu.ac.ug/study/ · *Fee structure* (three terms a year). https://niu.ac.ug/fee-structure/ (all accessed 16 December 2026) · Wikipedia. *Nexus International University*. https://en.wikipedia.org/wiki/Nexus_International_University. These are the university's own claims and a general encyclopedia; replace Wikipedia with a primary source (for example the NCHE register) before submission.

## Appendix D2: Where to run it

* **Hosted** (many universities, run by the platform team): `docs/HOSTED.md`, bundle `deploy/hosted`.
* **On-premise** (one university, its own server): `docs/ON_PREMISE.md`, bundle `deploy/onprem`.
* How to choose, and how the setup wizard steers the configuration: `docs/DEPLOYMENT_OPTIONS.md`.
* Development and the free online demo: README section "Run it on your computer" and `docs/DEPLOYMENT.md`. Demonstration login details are on each example university's sign-in screen and in the manual.

## Appendix E: Course alignment (BIT 3204)

| Course objective or outcome | Evidence |
| --- | --- |
| a. Concept and plan for a feasible project | Proposal chapters 1, 6 |
| b. Requirements and design specifications | Chapter 4; `RESEARCH.md` |
| c. Process, tools, methods | Chapter 3 |
| d. Construction, QA, testing, documentation, deployment | Chapters 5, 6; `DEPLOYMENT.md` (deployment configured, not yet performed) |
| e. Working with a team (supervisor, peers) | The project was carried out under the guidance of the supervisor, Immaculate Namukose; the author worked alone on design and code |
| i. Proposal, report, manuals | Proposal; this report; `USER_MANUAL.md` |
| ii. Best practices | Services layer, docstrings, tests, lint, version control |
| iii. Teamwork | Individual project under supervision; collaboration was with the supervisor, and the repository history records the work |
