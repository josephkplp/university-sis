# Project Proposal

## A Configurable Multi-Tenant Student Information Management System for Universities

| | |
| --- | --- |
| **Student** | Kalibbala Joseph (NIU-2024-JAN-BSCS-004) |
| **Programme** | Bachelor of Science in Computer Science (final year) |
| **Institution** | Nexus International University |
| **Supervisor** | Immaculate Namukose |
| **Date** | December 2026 |
| **Source code** | <https://github.com/josephkplp/university-sis> |

**Declaration.** _I declare that this proposal is my own work, that sources are acknowledged, and that any assistance (including tools) is disclosed as required by the institution. Signed: ________ Date: _________

---

## Table of contents

1. [Abstract](#abstract)
2. [Abbreviations and key terms](#abbreviations-and-key-terms)
3. [Chapter 1: Introduction](#chapter-1-introduction)
4. [Chapter 2: Literature review (summary)](#chapter-2-literature-review-summary)
5. [Chapter 3: Research methodology](#chapter-3-research-methodology)
6. [Chapter 4: System analysis and design](#chapter-4-system-analysis-and-design)
7. [Chapter 5: Testing and evaluation plan](#chapter-5-testing-and-evaluation-plan)
8. [Chapter 6: Project management](#chapter-6-project-management)
9. [Chapter 7: Ethical, legal and social considerations](#chapter-7-ethical-legal-and-social-considerations)
10. [Chapter 8: Expected outcomes and contribution](#chapter-8-expected-outcomes-and-contribution)
11. [References](#references)
12. [Appendices A to E](#appendix-a-interview-guide)

---

## Abstract

Student information systems (SIS) hold the core records of a university: who was admitted, which courses a student took,
the marks they earned and the fees they paid. Universities differ in how they are organised and in the rules they follow, yet many
systems fix one structure and one set of rules in the software. This project proposes, builds and evaluates a **multi-tenant,
web-based SIS in which each university configures its own hierarchy, roles, rules and approval chains**, and in which routine
official steps are automated while personal student choices stay with the student. The system also treats **graduates' access to their own records** as a design problem: payments
by student-generated Payment Reference Numbers (PRNs) that post automatically, a registrar-owned grading and CGPA policy, semester or trimester calendars, course resources and assignments, and
certificate and transcript requests with a visible clearance checklist, tracking and public verification of issued documents.

The work follows design science research. It combines a focused literature review and requirements study, an iterative implementation
(Django, PostgreSQL, React), and a mixed evaluation: automated tests for correctness and tenant isolation, scenario walkthroughs for
configurability, and a task-based usability test with the System Usability Scale. The expected contribution is a working artefact, a documented
design, and an evidence-based discussion of how far configuration can replace customisation for universities in the Ugandan setting.

**Keywords:** student information system; multi-tenancy; role-based access control; approval workflow; higher education; Uganda; design science.

## Abbreviations and key terms

| Term | Meaning |
| --- | --- |
| **SIS** | Student information system: software holding admissions, registration, results and fee records |
| **Tenant** | One customer of a multi-tenant system; here, one university |
| **Multi-tenancy** | One installation serving many tenants with their data kept separate |
| **Schema** | A named namespace of tables inside a PostgreSQL database; here, one per university |
| **RBAC** | Role-based access control |
| **Scope** | The part of the university hierarchy where a role applies (a unit and everything below it) |
| **Approval chain** | The ordered steps, each held by a role, that must approve an action |
| **Separation of duty** | No single person may both start and approve the same change |
| **DSR** | Design science research |
| **SUS** | System Usability Scale |
| **ACMIS / AIMS** | Student systems used by public universities in Uganda |
| **JWT** | JSON Web Token used to prove a signed-in identity |
| **CI** | Continuous integration: automatic checks on every code change |

---

# Chapter 1: Introduction

## 1.1 Background

Universities depend on information systems to admit students, register them for courses, record marks and collect fees.
In Uganda, several public universities used a commercial system, AIMS, and are moving to ACMIS, built by the universities' own IT department.
News reporting on the move says the universities wanted greater control over student data and cited slowness and frequent outages in the earlier system,
which were linked to delayed marks, errors in fee records and registration problems (The Independent, n.d.). A qualitative case study at one Ugandan university found that
ICT improved records and reporting, but that benefits depended on accurate data, stable infrastructure, correct user permissions, integration and training; efficiency was
described as "a socio-technical outcome rather than a consequence of technology availability alone" (Asiimire, Masagazi & Turyahabwe, 2026). A systematic review of digital student management systems in East
African higher education reports that effective implementation is associated with leadership and policy, staff capacity, infrastructure, use of student data, cybersecurity and user support, and that institutions with fragmented systems or limited expertise continue to struggle (Huria review, 2026).

Universities also differ internally. One has colleges, schools and departments; another has faculties and departments; a third only departments. Titles, who approves what,
how fees are cleared and how marks are split between coursework and examination all vary. Software that hard-codes one arrangement forces institutions to change their rules or work around the system.

Finally, cost and operations matter. Running a separate copy of a system for every institution is expensive to maintain. **Multi-tenant** software serves many customers from one installation while keeping data separate,
which lowers cost but raises design questions on isolation and customisation (Chong & Carraro, 2006; Bezemer & Zaidman, 2010).

## Case context: Nexus International University

The system is generic, but its design is aimed at a kind of university that Nexus International University (NIU), Kampala, the author's own institution, represents. According to its own website and public listings, NIU was founded in 2011 as the Virtual University of Uganda, is accredited by the National Council for Higher Education (NCHE) and licensed by the Government of Uganda, offers programmes online and on campus, and serves students in several countries.
It also reports regional links, for example a partnership with a Nigerian board for an HND-to-Bachelor's top-up, and recognition of its degrees by authorities abroad (NIU website, accreditation page; Wikipedia, "Nexus International University").
A university with graduates in many countries has particular needs: payments from abroad, delivery of documents across borders, and proof of authenticity for employers and other universities. Those needs shaped the PRN, courier-delivery and verification features.

**What this proposal does and does not say about NIU.** It uses only public information about NIU, as context and as the intended kind of adopter. It does not claim that NIU uses or has agreed to use this system, and it makes no statement about NIU's internal processes or performance.
The WhatsApp group-chat evidence is described separately and anonymously (the data collection section); it is not attributed to any named institution here. If the supervisor and NIU agree, NIU staff and consenting graduates could be interviewed, and the case could then be reported with their permission.

## 1.2 Problem statement

Student information systems commonly (a) assume one organisational structure and one set of rules, (b) need developer effort to change them, and
(c) leave routine steps, such as invoicing a newly admitted student or enrolling core courses after payment, to manual work. This leads to delay, inconsistency and dependence on developers.
There is little documented work on an SIS design for the Ugandan context in which **the university itself configures its hierarchy, roles, rules and approvals** inside one shared multi-tenant system.

### Problem analysis

```mermaid
flowchart TB
    P[Core problem:<br/>systems do not fit each university's own organisation and rules]
    C1[Fixed structure and roles] --> P
    C2[Rule changes need developers] --> P
    C3[Manual routine steps] --> P
    C4[Separate copies are costly to run] --> P
    P --> E1[Delays in registration, marks, fees]
    P --> E2[Workarounds outside the system]
    P --> E3[Inconsistent records and weak accountability]
    P --> E4[Dependence on vendors or a few developers]
```

## 1.3 Aim and objectives

**Aim.** To design, implement and evaluate a multi-tenant student information management system that universities can configure to their own structure
and rules, and that automates routine official processes safely.

| # | Specific objective | Measurable outcome |
| --- | --- | --- |
| O1 | Review existing SIS and the literature on multi-tenancy, access control and workflow; derive requirements | Requirements list with sources (`RESEARCH.md`, section 6) |
| O2 | Design a data and security model in which a university defines hierarchy, roles, rules and approval chains | Architecture document; data model |
| O3 | Implement admissions, registration, results, fees, approvals, automation and Google Workspace sign-in | Working system; every functional requirement covered by a test |
| O4 | Implement and verify isolation between universities | Cross-tenant tests all pass |
| O5 | Evaluate correctness, security properties and usability; host a demonstration | Test results; SUS score; public demo |
| O6 | Let the registrar define the grading scale, degree classes and CGPA rules, and the administrator choose a semester or trimester calendar | Scenarios S9 and S10 run without code change |
| O7 | Let students generate PRNs and pay through bank or mobile-money channels so that payments post automatically and safely | Idempotent channel API; tests for amount, expiry, replay and revoked keys |
| O8 | Make graduation documents transparent: clearance checklist, tracked requests, delivery options, a help desk and public verification | Scenarios S11 to S13; analysis in `STUDENT_FEEDBACK_ANALYSIS.md` |
| O9 | Give students access to their course resources, assignments and marks | Students see only courses they are registered in; lecturers mark and students are notified |

## 1.4 Research questions

* **RQ1.** Which organisational and rule differences between universities must an SIS accommodate, and which can be expressed as configuration?
* **RQ2.** Can a scoped role model (roles assigned at a unit of a configurable hierarchy) express the authority structures of a university, including assistants and temporary delegation?
* **RQ3.** Can a configurable approval chain with separation of duty replace fixed approval logic for results and student record changes?
* **RQ4.** Which routine processes can be automated without taking away decisions that belong to students or weakening record integrity?
* **RQ5.** Does a schema-per-tenant design give adequate isolation at an affordable running cost on free-tier infrastructure?
* **RQ6.** Is the resulting system usable on a phone by students and staff, judged against the SUS benchmark?
* **RQ7.** Can grading, CGPA and academic-calendar rules (scale, degree classes, retake policy, semesters or trimesters) be owned by the registrar and administrator as data?
* **RQ8.** Does a student-generated, amount-specific PRN with an idempotent partner API allow payments to post automatically without double counting?
* **RQ9.** Do a visible clearance checklist, request tracking, delivery options, a help desk and verifiable documents remove the information gaps that leave graduates waiting without answers?

## 1.5 Working propositions

The project does not test statistical hypotheses; it examines propositions through evidence:

| Proposition | Evidence that would support it | Evidence that would refute it |
| --- | --- | --- |
| P1. Hierarchy, roles and rules can be data | Scenarios for at least three different university structures run without code change | A scenario needs a code change |
| P2. Scope removes the need for per-department role copies | A head acts only in their unit in tests | Cross-unit access found |
| P3. Chains with separation of duty are enough for results and record changes | Requester and double approval refused in tests | A path to self-approval found |
| P4. Automation limited to official steps is safe | Failures logged; no personal choice automated | An automated step changes a student's own choice |
| P5. Schema per tenant isolates data | No cross-tenant read in tests | Any cross-tenant read |
| P6. The system is usable on phones | Mean SUS at or above 68 | Mean SUS below 68 |
| P7. Grading and calendar policy can be data owned by the registrar | Scale, classes, retake policy and trimesters changed with no code change; CGPA follows | A rule change needs a code change |
| P8. PRN payments can post automatically and safely | Replays, wrong amounts, expired and revoked keys all handled in tests | A payment counted twice or accepted for the wrong amount |
| P9. Transparency features remove avoidable waiting | A held graduate can see which item holds them and every status change | A hold or status that the student cannot see |

## 1.6 Scope and limitations

**In scope:** configurable hierarchy; roles, scope, assistants and delegation; per-university settings and grading scale; admissions; course catalogue, curriculum, offerings, timetable and registration;
marks, approval and transcripts; a registrar-owned grading scale, degree classes and retake policy; a semester or trimester calendar with CGPA; fee categories, invoices, student-generated PRNs, partner payment channels and manually recorded payments; course resources and assignments; graduation clearance, document requests with tracking and public verification; a help desk; approval chains; automation rules; Google Workspace sign-in; a mobile-first web interface; automated tests; a hosted demonstration.

**Out of scope:** automatic creation of Google accounts and directory synchronisation (needs the university's Google administrator); live contracts with banks or mobile-money providers (the partner API is built and tested against a sandbox, not against a live provider); digital signatures on QR codes; file uploads (resources and submissions are links); a native mobile app; timetable optimisation;
exam scheduling; integration with national regulators.

**Limitations.** The evaluation uses a demonstration university and a small group of volunteer users, not a production deployment. Usability findings will be indicative, not conclusive.

## 1.7 Significance

* **Universities:** less dependence on developers when rules change; consistent enforcement of their own rules.
* **Students and staff:** clearer, faster registration, results and fee information, on a phone.
* **Research and practice:** a documented, tested design connecting multi-tenancy, scoped access control and configurable workflow in an education setting, a combination that the sources reviewed here do not describe.
* **The student:** practice of the whole engineering cycle: requirements, design, implementation, testing, deployment and evaluation.

---

# Chapter 2: Literature review (summary)

The full review is in [`RESEARCH.md`](RESEARCH.md). Its main findings are:

| Theme | Finding | Source |
| --- | --- | --- |
| SIS in Uganda | Public universities moved from AIMS to ACMIS seeking control over data and better reliability | The Independent (n.d.) |
| Success factors | Accurate data, infrastructure, permissions, integration, training and support | Asiimire et al. (2026) |
| East Africa | Six managerial practices associated with effective digital student systems | Huria review (2026) |
| Users | Satisfaction relates to ease of use, access, reliability and prompt support; mobile and connectivity matter | Atukunda et al. (2024) |
| Multi-tenancy | Isolation models trade cost against separation; configuration keeps one code base | Chong & Carraro (2006); Bezemer & Zaidman (2010) |
| Access control | Permissions belong to roles; scope in the organisation is needed on top | Sandhu et al. (1996); ANSI/INCITS 359-2004 |
| Integrity | Separation of duty and well-formed transactions | Clark & Wilson (1987) |
| Law | Personal data of students is protected, including rights concerning automated decisions | Data Protection and Privacy Act, 2019 |

## 2.1 Conceptual framework

```mermaid
flowchart LR
    subgraph Inputs[University decisions - configuration]
      H[Hierarchy]:::c --- R[Roles and scope]:::c --- S[Settings and grading]:::c --- A[Approval chains]:::c --- U[Automation rules]:::c
    end
    subgraph System[System enforces]
      I[Tenant isolation]:::s --- L[Least privilege]:::s --- D[Separation of duty]:::s --- T[Traceable decisions]:::s
    end
    subgraph Outcomes[Outcomes measured]
      O1[Correctness]:::o --- O2[Isolation]:::o --- O3[Fit to rules]:::o --- O4[Usability]:::o --- O5[Cost]:::o
    end
    Inputs --> System --> Outcomes
    classDef c fill:#f6f3ec,stroke:#9a7421
    classDef s fill:#e8ecf5,stroke:#1b2a4a
    classDef o fill:#eef6ee,stroke:#3a7d44
```

The framework states the project's logic: the **university decides** (inputs), the **system enforces** (properties), and the project **measures** the outcomes.

---

# Chapter 3: Research methodology

## 3.1 Research design

The project follows **design science research** (Hevner et al., 2004; Peffers et al., 2007), which fits work whose main product is a purposeful artefact that must be shown to solve a problem.

| DSR activity (Peffers et al., 2007) | What happens in this project | Output |
| --- | --- | --- |
| 1. Problem identification and motivation | Sections 1.1-1.2; literature | Problem statement |
| 2. Objectives of a solution | Section 1.3; requirements | Requirements list |
| 3. Design and development | Iterative build (Chapter 4) | Working system |
| 4. Demonstration | Hosted demo university; walkthrough | Public demo |
| 5. Evaluation | Chapter 5 | Results |
| 6. Communication | Final report, repository, presentation | Report |

Hevner et al. (2004) give seven guidelines. The table shows how each is addressed.

| Guideline | Addressed by |
| --- | --- |
| Design as an artefact | The working system |
| Problem relevance | Evidence in 1.1 and the literature |
| Design evaluation | Tests, scenarios, SUS (Chapter 5) |
| Research contributions | Chapter 8 |
| Research rigour | Documented methods; tests; traceability |
| Design as a search process | Alternatives considered in `RESEARCH.md`, section 7 |
| Communication | Report, repository, documentation |

## 3.2 Stakeholders and participants

| Group | Interest | Involvement |
| --- | --- | --- |
| Students | Register, see results and fees | Usability test; short survey |
| Lecturers | Enter and submit marks | Usability test; interview |
| Academic registrar's office | Admissions, records, approvals | Requirements interview (if permitted) |
| Heads of department and deans | Approve within their unit | Scenario review |
| Finance office | Invoices and payments | Scenario review |
| University IT / administrator | Configuration, accounts | Interview; configuration scenarios |
| Supervisor | Academic guidance | Reviews |

**Sampling.** Purposive sampling: participants are chosen because they hold the role studied. Target: 8 to 12 students, 2 to 3 lecturers, and 2 to 4 office-holders
(registrar's office, finance, IT). With about five participants per user group, usability tests typically reveal most major problems; the sample is intended to find problems, not to
generalise statistically.

## 3.3 Data collection

**Data source disclosed.** One secondary source is a **WhatsApp group-chat export** of graduates of a university (institution withheld), covering about three days and about 100 messages in December 2026, which was made available to the author. It was read as a **thematic, informal source of requirements evidence**. It is anonymised here (no names, numbers, institution or quotations), it is one-sided, and the consent of the group members to use it was not obtained individually; the use is therefore limited to unattributed themes, and it should be replaced or confirmed by interviews with consenting participants.


| Method | Purpose | Instrument | Timing |
| --- | --- | --- | --- |
| Document and literature review | Requirements, context | Review matrix (`RESEARCH.md`) | Weeks 1-2 |
| Semi-structured interviews | Confirm rules and approval practice | Interview guide (Appendix A) | Weeks 3-4 |
| Scenario walkthroughs | Test configurability (RQ1-RQ4) | Scenario list (Chapter 5) | Weeks 12-13 |
| Task-based usability test | Usability (RQ6) | Task list (Appendix D) | Week 13 |
| System Usability Scale | Perceived usability | SUS (Appendix B) | After tasks |
| Automated tests | Correctness, isolation (RQ5) | Test suite in repository | Continuous |
| Performance measurements | Availability and speed on free tier | Timed requests | Week 13 |

## 3.4 Data analysis

* **Interviews:** notes coded under themes (hierarchy, roles, rules, approvals, automation, pain points); each theme compared to the design.
* **Scenarios:** pass or fail, with notes on any code change needed (a needed code change counts against P1).
* **Usability:** task success, time on task and errors per task; SUS scored by the standard method (odd items score minus one, even items five minus score, sum times 2.5) and compared with the benchmark of 68 as the average SUS score (Lewis & Sauro, 2018).
* **Tests and performance:** counts of tests passed; median and 95th percentile response time; cold-start time.
* **Triangulation:** conclusions are accepted when at least two sources of evidence agree.

## 3.5 System development method

An **iterative, incremental** approach with short cycles, each ending in a tested increment:

| Cycle | Focus |
| --- | --- |
| 1 | Tenancy, sign-in, admissions, students |
| 2 | Courses, registration, timetable |
| 3 | Results, grading, transcripts; fees |
| 4 | Configurable hierarchy, scoped roles, settings |
| 5 | Approval chains, automation, student self-service |
| 6 | Frontend, hosting, documentation, evaluation |

**Definition of done** for each feature: the rule is implemented in a service function with a docstring; at least one test covers it; the check script passes locally before pushing;
the change is documented.

## 3.6 Tools and technologies

| Layer | Choice | Reason |
| --- | --- | --- |
| Backend | Python, Django, Django REST Framework | Mature, well documented, strong security defaults |
| Multi-tenancy | `django-tenants`, PostgreSQL schema per university | Strong isolation at moderate cost |
| Authentication | JWT bound to the university; Google ID-token verification | Stateless API; fits Workspace universities |
| Frontend | React, TypeScript, MUI, Redux Toolkit Query, Zod | Typed, mobile first, maintainable |
| Quality | Automated tests, `ruff`, GitHub Actions | Repeatable verification |
| Hosting | Neon (database), Render (API), GitHub Pages (web app) | Free tiers suitable for a demonstration |
| Version control | Git; work on `dev`, merge to `main` after review | Safe history |

---

# Chapter 4: System analysis and design

## 4.1 Actors and use cases

```mermaid
flowchart LR
    Stu((Student)) --> UC1[Register for courses]
    Stu --> UC2[View results and fees]
    Stu --> UC3[Update phone, confirm details]
    Stu --> UC4[Request programme change]
    Lec((Lecturer)) --> UC5[Enter and submit marks]
    Head((Head / Dean / Registrar)) --> UC6[Approve or reject requests]
    Head --> UC7[View students in scope]
    Fin((Finance)) --> UC8[Issue invoices, record payments]
    Adm((Administrator)) --> UC9[Define structure, roles, rules]
    Adm --> UC10[Configure approval chains]
    Adm --> UC11[Manage automation rules]
    Stu --> UC14[Generate a PRN and pay]
    Stu --> UC15[Follow resources and assignments]
    Stu --> UC16[Request transcript or certificate and track it]
    Stu --> UC17[Open a help-desk ticket]
    Reg((Registrar)) --> UC18[Define grading scale and degree classes]
    Reg --> UC19[Clear students and move document requests along]
    Bank((Bank or mobile-money partner)) --> UC20[Validate PRN and report payment]
    Anyone((Anyone)) --> UC21[Verify a document by code]
    Sys((System)) --> UC12[Invoice on admission]
    Sys --> UC13[Enrol core courses once cleared]
```

## 4.2 Key user stories and acceptance criteria

| ID | As a ... | I want ... | Acceptance criteria |
| --- | --- | --- | --- |
| US1 | Administrator | to name my own levels and build my tree | A university with three levels and another with two can both be set up |
| US2 | Administrator | to define a role from permissions | Changing a role changes what holders can do at once |
| US3 | Head of department | to act only on my department | An action on another department is refused with 403 |
| US4 | Head of department | to let my assistant cover for me for a week | Cover ends automatically and cannot be passed on |
| US5 | Registrar | to approve results | Result becomes official only after the configured chain approves |
| US6 | Lecturer | to submit marks within my university's limits | Marks above the limit are refused |
| US7 | Student | to register for a course | Capacity, prerequisites, credit limit, clashes and fee clearance are checked |
| US8 | Student | to see only approved results | Draft and submitted marks are hidden |
| US9 | Finance | to record a payment once | Duplicate reference and over-payment are refused |
| US10 | Registrar | newly admitted students to be invoiced automatically | Invoice appears; failure appears in the log |
| US11 | Student | to keep control of personal choices | Electives and retakes are never auto-chosen |
| US12 | Administrator | to know who may approve what | Chains are visible and editable |
| US13 | Registrar | to define the grading scale and degree classes | An incoherent scale is refused; recorded grades do not change |
| US14 | Administrator | to choose semesters or trimesters | Term numbers follow the choice; switching back is refused while a third term exists |
| US15 | Registrar | to decide which attempt of a repeated course counts for the CGPA | Latest, best and all give different CGPAs |
| US16 | Student | to generate a PRN for part or all of my invoice | The PRN has an exact amount and an expiry; a new PRN replaces the old |
| US17 | Bank partner | to validate a PRN and report payment safely | Wrong amounts, expired PRNs and revoked keys are refused; a repeated notice returns the first receipt |
| US18 | Student | to see resources and hand in assignments for my courses only | Unregistered students see nothing; marked work is locked |
| US19 | Graduate | to see what is holding my certificate | The message names each outstanding clearance item and the office responsible |
| US20 | Graduate | to follow my request and receive the document where I live | Timeline, courier tracking reference and delivery options |
| US21 | Employer or school | to check a document is genuine | A public code check returns name, programme and validity, and says if withdrawn |
| US22 | Student | to get an answer within a known time | Ticket deadline shown; overdue tickets flagged for the office |
| US23 | Continuing student | to get my results to date as a document an employer can verify | Issued at once with a code and QR; the public check shows results to date |
| US24 | Programme Coordinator | to assign each student's courses for the term | Students accept to join; each acceptance rechecks seats, prerequisites, credits, clashes and fees |
| US25 | Programme Coordinator | to accept or reject requests to register or drop | The student is told, with a reason when rejected |
| US26 | Administrator | to choose how students get courses and whether they may register or drop themselves | Self, request or assigned; buttons hidden and the server refuses |
| US28 | Programme Coordinator | to submit all modules of a programme once | Each student's next courses are then worked out from what they have passed, whatever term they joined |
| US29 | Student on a trimester programme | to see what I have done and what remains | Modules passed, retakes, what is available now and why the others are not |
| US30 | Administrator | to switch parts of the system on or off | A part that is off is hidden and refused; it comes back intact when switched on; the wizard asks first |
| US31 | University with its own admission portal | to keep it and still track applicants here | Applicants reported with a key become traceable students; repeating a call is safe |
| US32 | Vice Chancellor or Chancellor | a role of my own that can be an approval step | Ready-made leadership roles that the university can edit |
| US27 | Any user | a home page made for my own work | Different figures and shortcuts for student, lecturer, coordinator, registry, finance, admissions and administrator |

## 4.3 Architecture

```mermaid
flowchart LR
    subgraph Client
      A[React app]
    end
    subgraph Server[Django API]
      M[Tenant selection] --> X[Authentication and permissions]
      X --> V[Views] --> SV[Services: business rules]
      SV --> AP[Approvals]
      SV --> AU[Automation]
    end
    DB[(PostgreSQL: one schema per university)]
    A -- HTTPS, token, university key --> M
    SV --> DB
    AP --> DB
    AU --> DB
    G[Google sign-in] -. ID token .-> X
```

## 4.3a Process model: PRN payment

```mermaid
sequenceDiagram
    participant S as Student
    participant SIS as SIS
    participant B as Bank or mobile-money partner
    S->>SIS: Generate PRN (amount, optional)
    SIS-->>S: PRN, exact amount, expiry
    S->>B: Pay exactly that amount, quoting the PRN
    B->>SIS: GET channel/prn (validate)
    SIS-->>B: Payer name, amount, expiry
    B->>SIS: POST channel/payments (PRN, amount, reference)
    SIS->>SIS: Record payment, mark PRN paid, notify, run automation
    SIS-->>B: Receipt (repeat of the same notice returns the same receipt)
    SIS-->>S: Receipt and updated balance
```

Design choices: the PRN carries a Luhn check digit so a typing error is rejected before money moves; each PRN is for one amount and expires; a new PRN cancels the previous unpaid one;
partner keys are stored only as hashes and can be revoked; the partner API is idempotent on the partner's own reference.

## 4.3b Process model: graduation documents

```mermaid
flowchart TD
    A[Graduate requests document] --> B{Certificate?}
    B -- yes --> C{Credits and CGPA meet the rules?}
    C -- no --> X1[Refused: shows credits and CGPA needed]
    C -- yes --> D{All clearance items cleared?}
    D -- no --> X2[Refused: names each outstanding item and office]
    D -- yes --> E[Approval chain]
    B -- no --> E
    E -- rejected --> X3[Rejected with reason, student notified]
    E -- approved --> F[Document issued with code and QR]
    F --> G{Delivery}
    G -- digital --> H[Ready now]
    G -- collect --> I[Ready, then handed over]
    G -- courier --> J[Dispatched with tracking reference, then delivered]
```

## 4.4 Process model: from admission to enrolled student

```mermaid
sequenceDiagram
    participant R as Registrar
    participant S as System
    participant A as Automation
    participant F as Finance
    participant St as Student
    R->>S: Admit applicant
    S->>S: Create login and student number
    S->>A: student.admitted
    A->>S: Issue invoice, send welcome notice
    F->>S: Record payment
    S->>A: payment.recorded
    A->>S: Enrol core courses if fees cleared (else wait)
    St->>S: Choose electives (personal choice)
```

## 4.5 Process model: publishing results

```mermaid
sequenceDiagram
    participant L as Lecturer
    participant S as System
    participant H as Step 1 approver
    participant R as Step 2 approver
    L->>S: Enter marks (draft)
    L->>S: Submit
    S->>S: Start approval request (chain copied)
    H->>S: Approve step 1
    R->>S: Approve step 2
    S->>S: Result becomes official
    Note over S: Rejection at any step returns the draft with a note
```

## 4.6 Data design

The data model (hierarchy, roles, courses, results, fees, approvals, automation) is in [`ARCHITECTURE.md`](ARCHITECTURE.md), section 10.
Principles: one schema per university; configuration stored as rows; materialised path for the hierarchy; unique constraints for business rules (one invoice per student per semester,
one registration per student per offering, unique payment reference).

## 4.7 Security design

| Threat | Control |
| --- | --- |
| Reading another university's data | Schema per tenant; tokens bound to a tenant |
| Privilege creep | Least-privilege roles; scope by unit; protected admin role |
| Self-approval and collusion by one person | Requester cannot decide; one person cannot approve two steps |
| Account takeover by guessing | Throttled login; password rules |
| Fake Google sign-in | Server-side ID-token verification, Workspace domain, verified email, invite-only |
| Double payment and double booking | Unique references; row locks |
| Tampering by students | Students edit only their phone; other changes need approval |

## 4.8 Interface design

Mobile first; navigation by permission; plain language; one primary action per screen; errors that say what to do next; navy and gold academic palette with high contrast; large touch targets.

---

# Chapter 5: Testing and evaluation plan

## 5.1 Test strategy

| Level | What is tested | Tooling |
| --- | --- | --- |
| Unit and service tests | Rules: registration, fees, marks, approvals, automation, scope | pytest, pytest-django |
| API tests | Permission and scope on endpoints | pytest with the Django test client |
| Security tests | Forged tokens, other tenants, wrong roles, hostile input, dependency audits | Scripted attack checks, pip-audit, npm audit, bandit |
| Isolation tests | Two real tenant schemas side by side | pytest fixtures |
| Frontend tests | Validation schemas and helpers | Vitest |
| Static checks | Lint, type check, migration check | `ruff`, TypeScript, Django |
| Continuous integration | All of the above on every push | GitHub Actions |

## 5.2 Traceability

Each functional requirement is linked to its tests in [`RESEARCH.md`](RESEARCH.md), section 6.1.

## 5.3 Evaluation scenarios (configurability)

| ID | Scenario | Expected result |
| --- | --- | --- |
| S1 | University A: School > Department. University B: Faculty > Department > Programme team | Both set up with no code change |
| S2 | Department head and assistant with different permissions | Head approves; assistant only views |
| S3 | Head on leave; assistant acts for 7 days | Assistant acts, then loses access automatically |
| S4 | Results need two approvals (head, then registrar) | Official only after both |
| S5 | Results need one approval | Official after one |
| S6 | Fee clearance 50% versus 100% | Registration opens at the university's percentage |
| S7 | Marks split 30/70 instead of 40/60 | Limits follow the university's setting |
| S8 | Automation rule fails (no fee structure) | Admission still succeeds; failure appears in the log |
| S9 | Registrar replaces a 5-point scale with a 4-point scale | New marks use it; recorded grades unchanged; a scale with a gap is refused |
| S10 | University switches from semesters to trimesters | Term 3 accepted; transcript names terms "Trimester"; CGPA unchanged in method |
| S11 | Student pays part by PRN, then the rest | Two receipts; balance falls; core courses enrol once the clearance percentage is met |
| S12 | Graduate has paid but the library has not cleared them | Certificate request refused with the item named; once cleared the request proceeds |
| S13 | Courier delivery of a letter | Request needs an address; dispatch needs a tracking reference; student sees both |
| S14 | A ticket goes unanswered past the deadline | Flagged overdue in the office queue |
| S15 | A continuing student needs proof of results for an employer | Statement issued at once; the public check shows it is genuine and marked results to date |
| S16 | The coordinator assigns the term's courses | Students accept to join; a course that became full is refused on acceptance |
| S18 | Students who joined in different trimesters | Each is offered their own next courses from one module map |
| S19 | A university switches off Fees and keeps its own system | Fee screens vanish and the API refuses; everything else runs |
| S20 | A university's admission portal reports an applicant | One reference, one record; admitted means a student number here |
| S17 | A student asks to drop and the coordinator rejects | The course stays and the student sees the reason |

## 5.4 Usability evaluation

Participants complete tasks on their own phone, then answer the SUS. Success criteria:

| Measure | Target |
| --- | --- |
| Task success (student tasks) | At least 80% of participants complete each task unaided |
| SUS mean | At least 68 (average benchmark) |
| Severe usability problems | None left open at submission |

## 5.5 Performance and availability

Measure on the free tier: cold-start time, median and 95th-percentile response time for sign-in, course list and registration. Record the limits honestly in the report.

## 5.6 Validity and reliability

* **Internal validity:** each claim is tied to a test or an observation; failing cases are reported.
* **Reliability:** tests are repeatable by anyone with the repository (`./scripts/check.sh`); scenarios are written down.
* **External validity:** limited; the report states which university structures were tried.

---

# Chapter 6: Project management

## 6.1 Work plan

_Dates in the chart are illustrative; adjust them to the real calendar._

```mermaid
gantt
    title Project plan (16 weeks)
    dateFormat  YYYY-MM-DD
    axisFormat  %d %b
    section Foundation
    Problem, literature, requirements      :a1, 2026-01-05, 14d
    Design: hierarchy, roles, tenancy       :a2, after a1, 14d
    section Build
    Tenancy, sign-in, admissions, courses   :b1, after a2, 21d
    Results, fees, approvals, automation    :b2, after b1, 14d
    Frontend                                :b3, after b2, 14d
    section Release
    Hosting, CI, demonstration              :c1, after b3, 7d
    section Evaluation
    Tests, scenarios, usability study       :d1, after c1, 14d
    Analysis, final report, presentation    :d2, after d1, 14d
```

| Milestone | Week | Evidence |
| --- | --- | --- |
| M1 Proposal approved | 2 | Signed proposal |
| M2 Design reviewed | 4 | Architecture document |
| M3 Backend complete | 9 | Test suite green |
| M4 Frontend complete | 11 | Demo on phone |
| M5 Public demo | 12 | Hosted link |
| M6 Evaluation complete | 14 | Data and analysis |
| M7 Final report | 16 | Report and presentation |

## 6.2 Resources and budget

| Item | Cost | Note |
| --- | --- | --- |
| Software and libraries | 0 | Open source |
| Database hosting | 0 | Free tier |
| API hosting | 0 | Free tier; sleeps when idle |
| Web hosting | 0 | GitHub Pages |
| Internet and device | Student's own | Already available |
| Participant incentives | None | Volunteers |

Free tiers have limits (storage, idle sleep, monthly hours). The report states them and does not claim production readiness.

## 6.3 Risk register

| # | Risk | Likelihood | Impact | Mitigation | Owner |
| --- | --- | --- | --- | --- | --- |
| R1 | Rules vary more than the design allows | Medium | High | Rules as data; list what is not configurable | Student |
| R2 | Free hosting is slow after idle time | High | Low | Disclose; local run instructions; measure cold start | Student |
| R3 | Few volunteers available | Medium | Medium | Scenario evaluation as a second source | Student |
| R4 | Security flaw found late | Medium | High | Tests; least privilege; review checklist; no real data | Student |
| R5 | Time pressure from coursework | High | Medium | Fixed scope; defer extras | Student |
| R6 | Permission to interview not granted | Medium | Low | Rely on literature and scenarios; state limitation | Supervisor |
| R7 | Loss of work | Low | High | Git remote; branches; CI | Student |

## 6.4 Quality assurance

Branch workflow (`dev` for work, `main` for reviewed releases); local checks before every push; CI on every push; docstrings enforced by lint; documentation updated with each change.

## 6.5 Deliverables

1. Working system and hosted demo. 2. Source code with documentation. 3. Test suite and CI. 4. This proposal and the research document.
5. Final report with evaluation. 6. Presentation.

---

# Chapter 7: Ethical, legal and social considerations

* **Data.** The system and the demonstration use **invented data only**. No real student records are collected or stored.
* **Law.** A real deployment would hold personal data and must follow Uganda's Data Protection and Privacy Act, 2019 (Act 9 of 2019, in force from 3 May 2019). The Act contains principles of data protection (section 3)
  and gives data subjects rights, including access, prevention of processing, **rights in relation to automated decision-taking** (section 27), and rectification or erasure (section 28).
  The design responds by: limiting access by role and unit; recording approval decisions; and keeping **decisions about marks and student status with people**, using automation only for routine steps that follow stated rules.
  Legal review would be required before a real deployment.
* **Third-party material.** A real **WhatsApp group-chat export** of graduates, made available to the author, was used only as informal requirements evidence; individual consent of its members was not obtained, so only unattributed themes are used. It is anonymised: no names, numbers, institution or quotations appear in the repository (`STUDENT_FEEDBACK_ANALYSIS.md`). It is one-sided and is not used to make claims about any institution.
* **Payments.** The system never stores card or account numbers. Partner keys are hashed. The sandbox payment button exists for demonstration only and is off unless the server is configured for it.
* **Public verification.** The public check returns only name, programme, classification, issue date and validity (data minimisation); it is rate limited.
* **Participants.** Informed consent (Appendix C); voluntary participation; right to withdraw; anonymous reporting; no collection of unnecessary personal data.
* **Permission.** Interviews with university staff need permission from the department and supervisor before they start.
* **Fairness and inclusion.** Mobile-first design, plain language and low-bandwidth consideration so that students without a computer can use the system.
* **Honesty.** Claims in the report are limited to what was tested. Assistance from software tools is disclosed as the institution requires.

---

# Chapter 8: Expected outcomes and contribution

| Type | Contribution |
| --- | --- |
| Artefact | A working configurable multi-tenant SIS, open source |
| Design knowledge | A documented model that combines a configurable hierarchy, scoped roles, approval chains with separation of duty and limited automation |
| Evidence | Test results, scenario outcomes and a usability score, with limits stated |
| Practice | Guidance on what a university can and cannot configure; a deployment recipe using free tiers |
| Design knowledge (extended) | Registrar-owned grading and calendar policy; a PRN model with an idempotent partner API; a transparency model (clearance, tracking, help desk, verification) for graduate documents |
| Future work | Live payment partners, signed QR codes and open credential formats, cohort status board and announcements, Google directory sync, audit exports, reports, offline-first mobile app |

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

---

## Appendix A: Interview guide

_Introduction: purpose, voluntary, anonymous, can stop at any time, no real student data will be requested._

1. What is your role and which unit of the university do you work in?
2. How is your university organised (colleges, schools, faculties, departments)? Who heads each, and who assists?
3. Which actions need approval (for example publishing results, changing a student's programme, withdrawing a student)? Who approves, in what order?
4. When a head is away, how does someone act for them? For how long?
5. How are marks structured (coursework and exam shares)? Are there rules for retakes, supplementary or missed exams?
6. How is fee clearance decided before registration? Is a part-payment allowed?
7. Which routine steps take most staff time today (admission, invoicing, registration, results)?
8. Which steps should always stay with the student or a person, even if a system could do them?
9. What problems do you meet with the current system (speed, errors, access)?
10. What would make you trust a new system with these records?

## Appendix B: System Usability Scale (Brooke, 1996)

Respondents rate each statement from 1 (strongly disagree) to 5 (strongly agree).

1. I think that I would like to use this system frequently.
2. I found the system unnecessarily complex.
3. I thought the system was easy to use.
4. I think that I would need the support of a technical person to be able to use this system.
5. I found the various functions in this system were well integrated.
6. I thought there was too much inconsistency in this system.
7. I would imagine that most people would learn to use this system very quickly.
8. I found the system very cumbersome to use.
9. I felt very confident using the system.
10. I needed to learn a lot of things before I could get going with this system.

**Scoring:** odd items: score minus 1; even items: 5 minus score; add the ten values and multiply by 2.5 (range 0 to 100).

## Appendix C: Participant information and consent (template)

_Project:_ A configurable multi-tenant student information system. _Researcher:_ Kalibbala Joseph, final-year student. _Supervisor:_ Immaculate Namukose.
You are invited to try a demonstration system with invented data and answer a short questionnaire (about 30 minutes).
Taking part is voluntary; you may stop at any time without giving a reason. No real student or personal records are used. Your answers are anonymous and used only for this project.
I understand the above and agree to take part. Name (optional): ________ Signature: ________ Date: ________

## Appendix D: Usability test tasks

| # | Role | Task |
| --- | --- | --- |
| T1 | Student | Sign in and find the courses offered this semester |
| T2 | Student | Register for a course; explain why a registration may be refused |
| T3 | Student | Find your fee balance and your results |
| T4 | Student | Update your phone number |
| T5 | Lecturer | Enter marks for a student and submit them |
| T6 | Registrar | Find a waiting request and approve it |
| T7 | Finance | Record a payment |
| T8 | Administrator | Add a unit to the hierarchy and change the approval chain for results |

## Appendix E: Documents in the repository

| File | Content |
| --- | --- |
| `README.md` | Overview, screens, how to run |
| `docs/RESEARCH.md` | Literature review, requirements, design decisions |
| `docs/ARCHITECTURE.md` | Design and security |
| `docs/API.md` | Endpoints and permissions |
| `docs/USER_GUIDE.md` | Use by role |
| `docs/DEPLOYMENT.md` | Free hosting |
