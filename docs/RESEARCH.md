# Research Document

## Student information systems, multi-tenancy and configurable authority in higher education

This document supports the [project proposal](PROJECT_PROPOSAL.md). It reviews the literature and the evidence available about
existing systems, derives requirements, and records the design decisions taken and why. Where a claim rests on a source, the source is cited;
where the project makes a judgement, it says so. Full references are in Section 13.

---

## 1. Purpose and method of the review

The review answers three questions:

1. What do we know about student information systems (SIS) in higher education, especially in Uganda?
2. What does software-engineering research say about serving many institutions from one system (multi-tenancy)?
3. What established models exist for controlling *who may do what* and for *approving changes* in a way that protects the integrity of records?

**Method.** Sources were found by searching for the topics above and by following references from relevant papers and reports.
Peer-reviewed papers and standards were preferred; news and institutional pages were used only for facts about particular systems.
Each source below was opened and checked for authors, venue and year. The review is a **focused** one, suitable for a final-year project,
not a systematic review.

**Limitation.** Public documentation of the internal design of university systems such as ACMIS is limited. Statements about them in this document
are restricted to what published sources report.

## 2. Student information systems in Uganda

### 2.1 What is reported

* Public universities in Uganda used the commercial system **AIMS** and have been moving to **ACMIS**, built by the universities' own IT department.
  ACMIS handles student information, fee collection and the maintenance of student records. Reporting on the move says the universities wanted control over
  their data, and that slowness and frequent shutdowns of the earlier system were linked to delayed uploads of marks, errors in recording tuition and registration
  mishaps (The Independent, n.d.).
* A qualitative case study at Uganda Christian University (52 participants: academic managers, registrars, ICT staff, quality assurance officers and academic staff)
  found that ICT improved storage, retrieval and verification of academic records and reduced paper-based work, with faster reporting, marks processing,
  communication and advising. These gains depended on accurate data, stable internet, system capacity, **proper user permissions**, system integration, training and technical support
  (Asiimire, Masagazi & Turyahabwe, 2026).
* A study of e-learning systems in Ugandan higher education (375 students, 51 lecturers, 15 key informants) found that user satisfaction correlated positively with ease of use,
  ease of access, reliability and stability, and prompt responses to queries, and recommended customised **mobile** applications and attention to connectivity
  (Atukunda, Khabusi & Othieno, 2024).

* A systematic review of digital student management systems (admissions, registration, records, communication) in East African higher education screened 47 records and included 15 studies published between 2010 and August 2024.
  It identifies six interconnected managerial practices associated with effective implementation: visionary leadership and policy, continuing staff capacity building, resources for ICT infrastructure,
  systematic use of student data, cybersecurity and risk management, and active support for users. Institutions with fragmented systems or limited expertise continued to struggle, and the authors call for context-sensitive research
  and cross-institutional collaboration (*Huria* review, 2026). The evidence is unevenly spread across countries.

### 2.2 What this means for the design

| Evidence | Design response in this project |
| --- | --- |
| Reliability and speed matter to users and to data quality | Business rules are tested; rows are locked where races could corrupt data (payments, seats) |
| Permissions are a success factor | Scoped roles with least privilege; a screen shows who holds what, where |
| Mobile access and connectivity are recurring concerns | Mobile-first interface; light pages; cold-start behaviour documented |
| Institutions want control over their data | Schema-per-university isolation; each university configures its own rules |
| Efficiency is socio-technical | A user guide per role; clear error messages that say what to do next |
| Fragmented systems cause difficulty (East African review) | One system for admissions, registration, results and fees, joined by automation |
| Cybersecurity and risk management are a managerial practice | Least privilege, tenant isolation, throttled login, documented threats (`ARCHITECTURE.md`, section 8) |

### 2.3 Gap

The sources describe adoption, satisfaction and organisational factors. They do not describe a design in which a university **configures its own hierarchy, roles,
rules and approval chains** within a shared multi-tenant system. This project explores that design. It does not claim that ACMIS lacks such features; their public documentation is limited.

## 3. Multi-tenancy

**Definition.** A multi-tenant application serves several customers (tenants) from one running installation while keeping each tenant's data and configuration separate.
Chong and Carraro (2006) describe the architectural spectrum for such software, from each tenant having its own instance to all tenants sharing one instance and database,
and the trade-off between operating cost and isolation. Bezemer and Zaidman (2010) discuss the maintenance side: a single code base is easier to maintain than many customised copies,
but tenants' differing needs must be met without forking the code. Customisation through **configuration** is the mechanism that keeps one code base.

**Data isolation options.**

| Model | Isolation | Cost | Risk |
| --- | --- | --- | --- |
| Separate database per tenant | Highest | Highest | Many databases to migrate and back up |
| Shared database, **schema per tenant** | High | Moderate | Migrations run per schema |
| Shared tables with a tenant id column | Lowest | Lowest | One missing filter exposes another tenant's data |

**Decision.** Schema per tenant (via `django-tenants`). Reason: a university's student records are sensitive and a missing filter must not be able to leak them,
while one database keeps free-tier hosting possible. **Consequence:** migrations are applied to every schema; tests must prove isolation (they do; see `tests/test_isolation.py`).

**Configuration as the customisation mechanism.** Anything a university may reasonably vary is stored as data in its own schema: levels and units, roles and assignments, settings,
grading bands, fee categories, approval flows, automation rules. What cannot be configured is listed in the architecture document.

## 4. Authority: roles, scope and delegation

**Role-based access control (RBAC).** Sandhu et al. (1996) define a family of RBAC models in which permissions are attached to **roles**, and users acquire permissions by holding roles;
the approach was standardised as ANSI/INCITS 359-2004 (NIST). RBAC reduces administration compared with per-user permissions and supports least privilege.

**What RBAC alone does not give a university.** A "head of department" role is meaningful only *for a department*. A flat role would let the head of Mathematics change Computing.
This project therefore attaches a **scope** to each role assignment: the unit of the university's own hierarchy at which the role applies, including everything below it.
The unit tree stores a materialised path so that "within scope" is a prefix test. This is a design judgement of this project that follows the common hierarchical-organisation pattern;
it is evaluated by scenarios in the report.

**Assistants and acting cover.** Real offices have assistants with fewer powers than the head, and heads who are absent. The model gives assistants their own role (a different permission set)
and supports time-limited delegation that cannot exceed the original assignment or be passed on again.

**Protecting the administrator.** A configurable system can be configured into a lock-out. The `admin` role is protected and the last holder cannot be removed.

## 5. Integrity: approvals and separation of duty

Clark and Wilson (1987) argued that commercial systems need integrity controls that differ from military confidentiality models: well-formed transactions and **separation of duty**,
so that no single person can both initiate and certify a change.

In a SIS, marks, student status and programme changes are exactly such records. The project applies the principle as follows:

* Changes to these records go through an **approval request** with one or more steps defined by the university.
* The **requester cannot decide** and **one person cannot approve two steps** of the same request.
* The chain is **copied into the request** at start, so an administrator cannot weaken a request already in progress.
* **No flow, no approval:** if no chain is configured the action is refused rather than silently allowed.

**Automation and integrity.** Automation is limited to steps that are *official and routine* and cannot change meaning: invoicing an admitted student, enrolling the
core courses of their programme after fees are cleared, sending notices. Decisions that belong to the student (electives, retakes, contact details) remain theirs. Failures are logged, never hidden.
This answers the stakeholder requirement stated at the start of the project: automate what is official and routine, and leave personal work to students.

### 5.1 Legal context: personal data of students

Student records are personal data. Uganda's Data Protection and Privacy Act, 2019 (Act 9 of 2019, commenced 3 May 2019) sets out principles of data protection (section 3) and rights of data subjects, including
the right to access personal information (section 24), to prevent processing (section 25), **rights in relation to automated decision-taking** (section 27), and to rectification, blocking, erasure and destruction (section 28).
This project is not legal advice and has not had a legal review. It uses the Act as a design driver:

| Concern | Design response |
| --- | --- |
| Automated decision-taking (s. 27) | Decisions on marks, status and programme are taken by people through approval chains; automation is limited to routine steps that apply stated rules and that a university can switch off |
| Access limited to those who need it | Scoped roles; students see only their own records |
| Rectification | Students confirm or query their details; staff correct through the system |
| Security | Isolation per university; protected credentials; throttled login |
| Accountability | Approval decisions and automation outcomes are recorded |

The statute on university governance, the Universities and Other Tertiary Institutions Act, 2001 (as amended), is the legal frame within which Ugandan universities are established and governed;
this project does not rely on any specific provision of it. A real deployment should check each university's own statutes and charter when configuring its hierarchy and approvals.

## 6. Requirements

Requirements come from the sources above, from the typical lifecycle of a student, and from the project's aim. "Evidence" shows which tests verify each.

### 6.1 Functional requirements

| ID | Requirement | Verified by |
| --- | --- | --- |
| F1 | A university defines its own hierarchy levels and units | `test_access.HierarchyTests` |
| F2 | A university defines roles from permissions and assigns them at a unit | `test_access.ScopedWriteTests` |
| F3 | Authority applies within the unit and below only | `HierarchyTests`, `ScopedWriteTests` |
| F4 | Assistants have a different permission set; heads can delegate for a limited time | `ScopedWriteTests`, `DelegationTests` |
| F5 | A university sets its marks limits, clearance percentage, registration kinds and number format | `SettingsTests`, `ResultApprovalTests`, `RegistrationRuleTests` |
| F6 | Admission creates the student's login and record and a student number in the university's format | `AutomationTests` |
| F7 | Students register for courses subject to capacity, prerequisites, credit limit, timetable clashes and fee clearance | `RegistrationRuleTests` |
| F8 | Lecturers enter marks; results are published only after the university's approval chain | `ResultApprovalTests` |
| F9 | Students see approved results, GPA and invoices | API and screen tests (walk-through) |
| F10 | Finance records payments with unique references and no over-payment | `RegistrationRuleTests` |
| F11 | Routine steps are automated; failures are logged | `AutomationTests` |
| F12 | Students edit only personal fields; sensitive changes go through approval | `StudentSelfServiceTests` |
| F13 | Sign-in with the university's Google Workspace accounts, invite-only | `test_auth.GoogleLoginTests` |
| F14 | The registrar defines the grading scale and degree classes; incoherent scales are refused | `test_grading_terms_prn.GradingConfigTests` |
| F15 | The administrator chooses semesters or trimesters; switching back is refused while a third term exists | `TermSystemTests` |
| F16 | CGPA and classification follow the registrar's retake policy (latest, best, all) | `CgpaTests` |
| F17 | Students generate a PRN (Luhn check digit, exact amount, expiry); a new PRN replaces the old | `PrnPaymentTests` |
| F18 | Partner channels validate and report payments idempotently; wrong amount, expired PRN and revoked key are refused | `PrnPaymentTests` |
| F19 | Students see resources and assignments only for registered courses; lecturers mark work | `test_learning_documents_support` |
| F20 | Graduation clearance: configurable items, automatic fees item, certificate refused until cleared, with the missing items named | `test_learning_documents_support` |
| F21 | Document requests with delivery options, status timeline and courier tracking; issue through the approval chain | `test_learning_documents_support` |
| F30 | Ready-made leadership roles (Chancellor, Vice Chancellor, two Deputy Vice Chancellors, University Secretary) | `AdministrationRoleTests` |
| F29 | The university's own admission portal reports applicants with a key; safe to repeat; status and student number can be read back | `ExternalAdmissionPortalTests` |
| F28 | Parts of the system (modules) can be switched on or off; disabled parts are hidden and refused; the wizard asks first | `ModuleTests` |
| F27 | Rolling intake: a module map (stage, core or elective, terms) submitted once; progress and next courses worked out from results, not from intake date | `ModuleMapTests` |
| F26 | A Programme Coordinator (a lecturer holding the permission `registration.coordinate` within a unit) assigns the term's courses to a programme's students, who accept to join; or accepts or rejects requests to register or drop. Chosen per university: `self`, `request` or `assigned` | `test_workflows` (`CoordinationTests`) |
| F25 | The university can stop students registering or dropping themselves; the server refuses and the interface hides the button | `test_workflows` |
| F24 | Every kind of user lands on a home page made for their work (student, lecturer, coordinator, registry, finance, admissions, administrator) | Checked on screen |
| F23 | Continuing students can generate an instantly issued, publicly verifiable statement of approved results to date (no approval; employers need proof before graduation); the university can switch it off | `test_learning_documents_support` |
| F22 | Issued documents carry a code and QR and can be verified publicly; revoked documents are shown as withdrawn; help-desk tickets have a reply deadline and overdue flag | `test_learning_documents_support` |

### 6.2 Non-functional requirements

| ID | Requirement | How addressed |
| --- | --- | --- |
| N1 | Isolation between universities | Schema per tenant; tenant-bound tokens; `test_isolation` |
| N2 | Usability on phones | Mobile-first layout; measured by SUS in the evaluation |
| N3 | Maintainability | Services layer; docstrings enforced by lint; CI |
| N4 | Affordability | Free-tier hosting; one codebase |
| N5 | Security | Least privilege; throttled login; verified Google tokens; no secrets in code |
| N6 | Traceability | Approval decisions and automation log retained |
| N7 | Transparency to the student | Status, clearance holds, receipts and deadlines visible on the student's phone |
| N8 | Data minimisation on public pages | Verification returns only name, programme, classification, date and validity; throttled |
| N9 | Payment safety | No card or account numbers stored; partner keys hashed and shown once; idempotent notices |

## 7. Design decisions and alternatives considered

| Decision | Alternatives | Why this choice | Cost of the choice |
| --- | --- | --- | --- |
| Configurable hierarchy | Fixed Faculty > Department | Universities differ (RQ1) | More general code; unit paths to maintain |
| Roles are university data | Fixed roles in code | University controls its authority structure (RQ2) | Needs a protected admin role |
| Approval chain per action | One fixed approver | Universities differ in who approves (RQ3) | More configuration screens |
| Automation as rules with a log | Hidden signals | Visible, switchable, auditable (RQ4) | Rules limited to a catalogue of actions |
| Schema per tenant | Shared tables | Stronger isolation (RQ5) | Per-schema migrations |
| Services layer | Logic in views or signals | Readable, testable rules | More files |
| Header-based tenant selection on free hosting | Subdomain per university | Free hosting offers one hostname | Production should use domains; token binding keeps it safe |

## 8. Threats to validity

* **Requirements** are drawn from published material and the project's own analysis; the planned interviews may change them.
* **Evaluation** uses invented data and a small number of volunteers; results about usability are indicative.
* **Generalisation:** a design that works for the configurations tried may not cover every university's practice. Unsupported rules are recorded as future work.

## 9. Theoretical lenses for evaluation

### 9.1 Design science (Hevner et al., 2004; Peffers et al., 2007)

The project's product is an artefact; design science supplies the rules for showing that it is relevant, rigorous and evaluated. The mapping to the project is in `PROJECT_PROPOSAL.md`, section 3.1.

### 9.2 Information systems success (DeLone & McLean, 2003)

The model relates **system quality, information quality and service quality** to **use and user satisfaction**, and these to **net benefits**. Atukunda et al. (2024) used it for Ugandan e-learning systems.
Here it organises evaluation measures:

| Dimension | Measure in this project |
| --- | --- |
| System quality | Tests passed; isolation; response times; cold-start time |
| Information quality | Accuracy of GPA, balances and seat counts verified by tests |
| Service quality | Clarity of error messages; documentation; response to reported problems |
| Use / intention to use | Task completion in the usability test |
| User satisfaction | SUS score |
| Net benefits | Steps automated; configuration done without code change |

### 9.3 Technology acceptance (Davis, 1989)

**Perceived usefulness** and **perceived ease of use** predict acceptance. The usability test adds two short questions per role ("This system would help me do my work faster", "Learning to use this system was easy for me")
rated 1 to 5, reported beside the SUS.

### 9.4 Usability benchmark (Brooke, 1996; Lewis & Sauro, 2018)

SUS gives a score from 0 to 100. Lewis and Sauro (2018) treat 68 as the average SUS score, at the centre of a C grade on their curved grading scale. The project's target is a mean of at least 68, with the sample size stated beside the result.

## 10. Comparative framework

To avoid unsupported claims, the project compares *design approaches* by criteria, and marks what public sources do not document.

| Criterion | Fixed-structure SIS (typical) | Customised per university | **This project** | Public evidence on ACMIS |
| --- | --- | --- | --- | --- |
| Hierarchy | Fixed levels | Changed by developers | Defined by the university | Not documented in sources reviewed |
| Roles | Fixed roles | Changed by developers | University-defined, scoped by unit | Not documented |
| Rules (marks, fees) | In code | Edited in code | Settings per university | Not documented |
| Approvals | Fixed chain | Coded per client | Configurable chain, separation of duty | Not documented |
| Automation | Little | Some | Rules, with a visible log | Not documented |
| Isolation | One institution | Copy per client | Schema per university | Built by universities' IT; on-campus servers expected (The Independent, n.d.) |
| Core functions | Yes | Yes | Yes | Student information, fee collection, records (The Independent, n.d.) |

"Not documented" means that the sources consulted do not say; it does not mean the feature is absent.

## 11. Research gaps and how the project responds

| Gap in the sources reviewed | Response |
| --- | --- |
| Adoption and satisfaction are studied; configurable design is not | Build and evaluate a configurable design (RQ1-RQ4) |
| Multi-tenancy is described generally, not for universities' authority structures | Scoped roles over a configurable hierarchy (RQ2) |
| Approval logic is usually fixed | Configurable chains with separation of duty (RQ3) |
| Automation is rarely discussed together with data-protection duties | Limit automation to routine steps; keep decisions with people (RQ4) |
| Little evidence on low-cost hosting for such systems | Run on free tiers and report limits (RQ5) |
| Grading, calendar and CGPA rules are fixed in code | Registrar-owned scale, classes, retake policy and semester or trimester calendar (RQ7) |
| Payment reconciliation by hand | Student-generated PRN with idempotent partner API (RQ8) |
| Graduates cannot see what holds their documents | Clearance checklist, tracked requests, help desk, public verification (RQ9) |

## 11a. Evidence from practice: graduate documents

Informal evidence for F20 to F22 comes from an anonymised **WhatsApp group chat** of graduates (themes only; one-sided; members' individual consent not obtained; see [`STUDENT_FEEDBACK_ANALYSIS.md`](STUDENT_FEEDBACK_ANALYSIS.md)).
Graduates who had completed a ceremony still had no certificate or transcript, did not know which obligations remained, had no channel with an owner and deadline for complaints, needed delivery abroad,
and worried whether the degree would be accepted for further study. The source is one-sided and small; it is used to shape requirements, not to draw conclusions about causes.
Related practice to review in the next iteration: verifiable credentials (W3C Verifiable Credentials Data Model; Open Badges) and national or regional qualification-recognition frameworks. These are named from memory and **must be checked against the primary sources before citation**.

## 12. Glossary

| Term | Meaning |
| --- | --- |
| **Approval request** | A pending action waiting for the steps of a chain |
| **Assignment** | A person holding a role at a unit, with a position and optional dates |
| **Clearance** | Meeting the university's fee rule so registration is allowed |
| **Delegation** | Time-limited hand-over of a role to a colleague |
| **Materialised path** | A stored text path (such as `/1/4/`) that makes "everything below" a prefix search |
| **Offering** | A course taught in a given semester |
| **Registration kind** | Normal, retake, supplementary, missed or another kind the university defines |
| **Tenant key** | The identifier sent by the browser to choose a university on single-address hosting |

## 13. References

Asiimire, A., Masagazi, J. Y., & Turyahabwe, R. (2026). ICT-supported academic management efficiency at Uganda Christian University, Uganda: Experiences of academic management actors. *East African Journal of Education Studies, 9*(4), 359-377. https://doi.org/10.37284/eajes.9.4.6159

Atukunda, P., Khabusi, S. P., & Othieno, J. (2024). Analysis of user satisfaction of e-learning systems in Uganda using DeLone and McLean model. *Discover Education, 3*, Article 194. https://doi.org/10.1007/s44217-024-00304-6

Bezemer, C.-P., & Zaidman, A. (2010). Multi-tenant SaaS applications: Maintenance dream or nightmare? In *Proceedings of the 4th International Joint ERCIM/IWPSE Symposium on Software Evolution* (pp. 88-92). ACM.

Chong, F., & Carraro, G. (2006). *Architecture strategies for catching the long tail*. Microsoft Corporation (MSDN).

Clark, D. D., & Wilson, D. R. (1987). A comparison of commercial and military computer security policies. In *Proceedings of the 1987 IEEE Symposium on Security and Privacy* (pp. 184-194). IEEE.

International Committee for Information Technology Standards. (2004). *ANSI/INCITS 359-2004: Role Based Access Control*. https://csrc.nist.gov/projects/role-based-access-control

*Huria* review. (2026). Digital student management systems in East African higher education: A systematic review of managerial practices. *Huria, 33*(2). https://doi.org/10.61538/huria.v33i2.2118 (authors not shown on the page consulted; complete from the journal's PDF before submission.)

Brooke, J. (1996). SUS: A "quick and dirty" usability scale. In P. W. Jordan et al. (Eds.), *Usability Evaluation in Industry* (pp. 189-194). Taylor & Francis.

Davis, F. D. (1989). Perceived usefulness, perceived ease of use, and user acceptance of information technology. *MIS Quarterly, 13*(3), 319-340.

DeLone, W. H., & McLean, E. R. (2003). The DeLone and McLean model of information systems success: A ten-year update. *Journal of Management Information Systems, 19*(4), 9-30.

Hevner, A. R., March, S. T., Park, J., & Ram, S. (2004). Design science in information systems research. *MIS Quarterly, 28*(1), 75-105.

Lewis, J. R., & Sauro, J. (2018). Item benchmarks for the System Usability Scale. *Journal of Usability Studies, 13*(3), 158-167.

Peffers, K., Tuunanen, T., Rothenberger, M. A., & Chatterjee, S. (2007). A design science research methodology for information systems research. *Journal of Management Information Systems, 24*(3), 45-77.

Sandhu, R. S., Coyne, E. J., Feinstein, H. L., & Youman, C. E. (1996). Role-based access control models. *IEEE Computer, 29*(2), 38-47.

The Independent (Uganda). (n.d.). *Public universities develop new students registration system*. https://www.independent.co.ug/public-universities-develop-new-students-registration-system/

Uganda. (2019). *Data Protection and Privacy Act, 2019* (Act 9 of 2019). https://www.ulii.org/akn/ug/act/2019/9
