# Research Document

## Student information systems, multi-tenancy and configurable authority in higher education

This document supports the [project proposal](PROJECT_PROPOSAL.md). It reviews the literature and the evidence available about
existing systems, derives requirements, and records the design decisions taken and why. Where a claim rests on a source, the source is cited;
where the project makes a judgement, it says so. Full references are in Section 9.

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

### 2.2 What this means for the design

| Evidence | Design response in this project |
| --- | --- |
| Reliability and speed matter to users and to data quality | Business rules are tested; rows are locked where races could corrupt data (payments, seats) |
| Permissions are a success factor | Scoped roles with least privilege; a screen shows who holds what, where |
| Mobile access and connectivity are recurring concerns | Mobile-first interface; light pages; cold-start behaviour documented |
| Institutions want control over their data | Schema-per-university isolation; each university configures its own rules |
| Efficiency is socio-technical | A user guide per role; clear error messages that say what to do next |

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

### 6.2 Non-functional requirements

| ID | Requirement | How addressed |
| --- | --- | --- |
| N1 | Isolation between universities | Schema per tenant; tenant-bound tokens; `test_isolation` |
| N2 | Usability on phones | Mobile-first layout; measured by SUS in the evaluation |
| N3 | Maintainability | Services layer; docstrings enforced by lint; CI |
| N4 | Affordability | Free-tier hosting; one codebase |
| N5 | Security | Least privilege; throttled login; verified Google tokens; no secrets in code |
| N6 | Traceability | Approval decisions and automation log retained |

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

## 9. References

Asiimire, A., Masagazi, J. Y., & Turyahabwe, R. (2026). ICT-supported academic management efficiency at Uganda Christian University, Uganda: Experiences of academic management actors. *East African Journal of Education Studies, 9*(4), 359-377. https://doi.org/10.37284/eajes.9.4.6159

Atukunda, P., Khabusi, S. P., & Othieno, J. (2024). Analysis of user satisfaction of e-learning systems in Uganda using DeLone and McLean model. *Discover Education, 3*, Article 194. https://doi.org/10.1007/s44217-024-00304-6

Bezemer, C.-P., & Zaidman, A. (2010). Multi-tenant SaaS applications: Maintenance dream or nightmare? In *Proceedings of the 4th International Joint ERCIM/IWPSE Symposium on Software Evolution* (pp. 88-92). ACM.

Chong, F., & Carraro, G. (2006). *Architecture strategies for catching the long tail*. Microsoft Corporation (MSDN).

Clark, D. D., & Wilson, D. R. (1987). A comparison of commercial and military computer security policies. In *Proceedings of the 1987 IEEE Symposium on Security and Privacy* (pp. 184-194). IEEE.

International Committee for Information Technology Standards. (2004). *ANSI/INCITS 359-2004: Role Based Access Control*. https://csrc.nist.gov/projects/role-based-access-control

Sandhu, R. S., Coyne, E. J., Feinstein, H. L., & Youman, C. E. (1996). Role-based access control models. *IEEE Computer, 29*(2), 38-47.

The Independent (Uganda). (n.d.). *Public universities develop new students registration system*. https://www.independent.co.ug/public-universities-develop-new-students-registration-system/

Uganda. (2019). *Data Protection and Privacy Act, 2019*.
