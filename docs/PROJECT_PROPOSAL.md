# Project Proposal

## A Configurable Multi-Tenant Student Information Management System for Universities

| | |
| --- | --- |
| **Student** | Joseph _[full name and registration number]_ |
| **Programme** | Bachelor of Science in Computer Science (final year) |
| **Institution** | _[university name]_ |
| **Supervisor** | _[supervisor name]_ |
| **Date** | _[submission date]_ |
| **Code** | <https://github.com/josephkplp/university-sis> |

---

## Abstract

Student information systems (SIS) hold the core records of a university: who was admitted, which courses a student
took, the marks they earned and the fees they paid. Universities differ in how they are organised and in the rules they
follow, yet many systems fix one structure and one set of rules in the software. This project proposes, builds and evaluates
a **multi-tenant, web-based SIS in which each university configures its own hierarchy, roles, rules and approval
chains**, and in which routine official steps are automated while personal student choices stay with the student. The work
follows a design science approach: a literature and requirements study, an iterative implementation (Django, PostgreSQL,
React), and an evaluation through automated tests, scenario walkthroughs and a usability survey. The expected contribution is a working
artefact, a documented design and an evidence-based discussion of how far configurability can replace customisation
for universities in the Ugandan context.

**Keywords:** student information system, multi-tenancy, role-based access control, workflow, higher education, Uganda.

## 1. Background

Universities depend on information systems to admit students, register them for courses, record marks and collect fees.
In Uganda, several public universities used a commercial system, AIMS, and are moving to ACMIS, a system developed by the universities'
own IT department. News reporting on the move says the universities wanted greater control over student data and cited slowness
and frequent outages in the earlier system, which were linked to delayed marks, errors in fee records and registration problems
(The Independent, n.d.). A recent case study of ICT in academic management at one Ugandan university found that
records and reporting improved, but that benefits depended on accurate data, stable infrastructure, correct user permissions,
integration between systems and training; efficiency was described as "a socio-technical outcome rather than a consequence of technology availability alone"
(Asiimire, Masagazi & Turyahabwe, 2026).

Universities also differ internally. One has colleges, schools and departments; another has faculties and departments;
a third has only departments. Titles, who approves what, how fees are cleared and how marks are split between coursework and examination all vary.
A system that hard-codes one arrangement forces institutions to change their rules or to rely on workarounds outside the system.

A second pressure is cost and operations. Running a separate copy of a system for every institution is expensive to maintain.
**Multi-tenant** software serves many customers (tenants) from one installation while keeping their data separate,
which lowers cost but raises design questions about isolation and customisation (Chong & Carraro, 2006; Bezemer & Zaidman, 2010).

## 2. Problem statement

Student information systems commonly (a) assume one organisational structure and one set of rules, (b) require developer effort to change them,
and (c) leave many routine steps, such as invoicing a newly admitted student or enrolling core courses after payment, to manual work.
This produces delays, inconsistency and dependence on the system's developers. There is little documented work on a SIS design for the Ugandan context
in which **the university itself configures its hierarchy, roles, rules and approvals** inside a shared multi-tenant system.

## 3. Aim and objectives

**Aim.** To design, implement and evaluate a multi-tenant student information management system that universities can configure
to their own structure and rules, and that automates routine official processes safely.

**Specific objectives.**

1. To review existing student information systems and the literature on multi-tenancy, access control and workflow, and to derive requirements.
2. To design a data and security model in which each university defines its own hierarchy, roles, rules and approval chains.
3. To implement the system: admissions, course registration, results and transcripts, fees, approvals, automation, and sign-in with Google Workspace.
4. To implement strong isolation between universities and to verify it by tests.
5. To evaluate correctness, security properties and usability, and to host a public demonstration.

## 4. Research questions

* **RQ1.** What organisational and rule differences between universities must a SIS accommodate, and which can be expressed as configuration?
* **RQ2.** Can a scoped role model (roles assigned at a unit of a configurable hierarchy) express the authority structures of a university, including assistants and temporary delegation?
* **RQ3.** Can a configurable approval chain with segregation of duties replace fixed approval logic for results and student record changes?
* **RQ4.** Which routine processes can be automated without removing decisions that belong to students or weakening the integrity of records?
* **RQ5.** Does a schema-per-tenant design give adequate isolation at an affordable operating cost on free-tier infrastructure?

## 5. Scope and limitations

**In scope:** configurable hierarchy; roles, scope, assistants and delegation; per-university settings and grading scale; admissions;
course catalogue, curriculum, offerings, timetable and registration; marks, approval and transcripts; fee categories, invoices and manually recorded payments;
approval chains; automation rules; Google Workspace sign-in; a mobile-first web interface; automated tests; hosted demonstration.

**Out of scope:** automatic creation of Google accounts and directory synchronisation (needs the university's Google administrator);
payment gateways (mobile money, banks); a native mobile app; timetable optimisation; examination scheduling; integration with national regulators.

**Limitations.** The evaluation uses a demonstration university and a small group of volunteer users, not a production deployment.
Findings about usability will therefore be indicative, not conclusive.

## 6. Significance

* For universities: less dependence on developers when rules change; consistent enforcement of their own rules.
* For students: faster, clearer registration, results and fee information, on a phone.
* For the field: a documented, tested design that connects multi-tenancy, scoped access control and configurable workflow in an education setting.
* For the student: practice of the full engineering cycle: requirements, design, implementation, testing, deployment and evaluation.

## 7. Related work (summary)

The full review is in [`RESEARCH.md`](RESEARCH.md). In brief:

* **Existing systems.** ACMIS and similar systems cover registration, records and fees for public universities in Uganda (The Independent, n.d.). Public documentation of their configuration options is limited, so this project treats
  them as a source of functional requirements, not as a benchmark of internal design.
* **Multi-tenancy.** Tenants can be isolated by separate databases, separate schemas or shared tables with a tenant column; each trades cost against isolation
  and ease of customisation (Chong & Carraro, 2006; Bezemer & Zaidman, 2010).
* **Access control.** Role-based access control (Sandhu et al., 1996; ANSI/INCITS 359-2004) assigns permissions to roles instead of individuals. Universities also need *where* a role applies, which this project models through a hierarchy.
* **Integrity.** Separation of duty is a classic integrity principle for commercial systems (Clark & Wilson, 1987) and is applied here to approvals.
* **Evaluation.** The DeLone and McLean (2003) information systems success model and the Technology Acceptance Model (Davis, 1989) guide the choice of quality and usability measures.

## 8. Methodology

### 8.1 Approach

The project follows **design science research** (Hevner et al., 2004; Peffers et al., 2007): problem identification, definition of objectives,
design and development of an artefact, demonstration, evaluation and communication. Development is iterative, with a working increment at the end of each cycle.

### 8.2 Requirements elicitation

1. Review of published material on existing systems and the literature (Section 7, `RESEARCH.md`).
2. Review of the rules a university must be able to configure (hierarchy, roles, grading, fee clearance, registration types, approvals).
3. **Planned:** short interviews with a registrar's office or academic registrar, a lecturer and students, to confirm and correct the requirements
   (subject to permission; see Section 12).

### 8.3 Design and implementation

| Layer | Choice | Reason |
| --- | --- | --- |
| Backend | Python, Django, Django REST Framework | Mature, well-documented, strong security defaults |
| Multi-tenancy | `django-tenants`, PostgreSQL schema per university | Strong isolation at moderate cost |
| Authentication | JSON Web Tokens bound to the university; Google ID-token verification | Stateless API; fits Workspace universities |
| Frontend | React, TypeScript, MUI, Redux Toolkit Query, Zod | Typed, mobile-first, maintainable |
| Quality | Automated tests, linting, continuous integration | Repeatable verification |
| Hosting | Neon (database), Render (API), GitHub Pages (web app) | Free tiers suitable for a demonstration |

Design principles: configuration over code; explicit business rules in service functions; least privilege; safe defaults; documentation inside the code.

### 8.4 Evaluation plan

| Question | Method | Measure |
| --- | --- | --- |
| Is the system correct? | Automated unit and integration tests | Tests pass; rules covered (registration, fees, marks, approvals, automation) |
| Is isolation adequate? (RQ5) | Cross-tenant tests | A token or record of one university is never usable at another |
| Can authority structures be expressed? (RQ2, RQ3) | Scenario walkthroughs: a department head, an assistant, acting cover, a two-step approval | Scenarios completed without code changes |
| Which processes can be automated? (RQ4) | Walkthrough: admit, invoice, pay, enrol; failure injection | Steps complete; failures logged, never lost |
| Is it usable? | Task-based test with volunteers; System Usability Scale (Brooke, 1996) | SUS score; task success and time |
| Is it affordable and available? (RQ5) | Hosting on free tiers; response times | Cold-start time, typical response time |

## 9. Expected deliverables

1. Working system (source code, repository, hosted demo).
2. Documentation: architecture, API, user guide, deployment guide.
3. Test suite and continuous-integration pipeline.
4. This proposal, the literature review, and the final project report with evaluation results.

## 10. Work plan

| Weeks | Activity | Output |
| --- | --- | --- |
| 1-2 | Problem definition, literature review, requirements | Proposal, `RESEARCH.md` |
| 3-4 | Design: hierarchy, roles and scope, tenant model | Architecture document |
| 5-7 | Core: tenancy, authentication, admissions, courses, registration | Tested backend core |
| 8-9 | Results, fees, approvals, automation | Complete business rules |
| 10-11 | Frontend: student, staff and administrator screens | Mobile-first web app |
| 12 | Hosting, continuous integration, demonstration | Public demo |
| 13-14 | Evaluation: tests, scenarios, usability survey | Evaluation data |
| 15-16 | Analysis, final report, presentation | Final report |

## 11. Resources and budget

All software used is free or open source. Hosting uses free tiers (database, API, static site). The only cost is the student's time and an internet connection.
There is no external funding.

## 12. Ethical considerations

* **Data.** The system and demonstration use **invented data only**. No real student records are collected.
* **Law.** Any real deployment would hold personal data and must follow Uganda's Data Protection and Privacy Act, 2019: purpose limitation, security, access by need, retention and data-subject rights.
  The design supports this through scoped roles, tenant isolation and recorded decisions.
* **Participants.** Volunteer testers give informed consent, may withdraw at any time, and are not identified in the report. Interviews with university staff require permission from the department and supervisor.
* **Honesty about limits.** Claims in the report are limited to what was tested.

## 13. Risks and mitigation

| Risk | Likelihood | Mitigation |
| --- | --- | --- |
| Rules vary more than the design allows | Medium | Treat rules as data; add settings; document what is not configurable |
| Free hosting is slow after idle periods | High | State it; keep a local run option; measure cold start |
| Difficulty obtaining real users | Medium | Scenario-based evaluation plus volunteer students |
| Security flaw | Medium | Tests, least privilege, review checklist; no real data |
| Time | Medium | Fixed scope; features beyond scope listed as future work |

## References

Asiimire, A., Masagazi, J. Y., & Turyahabwe, R. (2026). ICT-supported academic management efficiency at Uganda Christian University, Uganda: Experiences of academic management actors. *East African Journal of Education Studies, 9*(4), 359-377. https://doi.org/10.37284/eajes.9.4.6159

Bezemer, C.-P., & Zaidman, A. (2010). Multi-tenant SaaS applications: Maintenance dream or nightmare? In *Proceedings of the 4th International Joint ERCIM/IWPSE Symposium on Software Evolution (IWPSE-EVOL 2010)* (pp. 88-92). ACM.

Brooke, J. (1996). SUS: A "quick and dirty" usability scale. In P. W. Jordan et al. (Eds.), *Usability Evaluation in Industry* (pp. 189-194). Taylor & Francis.

Chong, F., & Carraro, G. (2006). *Architecture strategies for catching the long tail*. Microsoft Corporation (MSDN).

Clark, D. D., & Wilson, D. R. (1987). A comparison of commercial and military computer security policies. In *Proceedings of the 1987 IEEE Symposium on Security and Privacy* (pp. 184-194). IEEE.

Davis, F. D. (1989). Perceived usefulness, perceived ease of use, and user acceptance of information technology. *MIS Quarterly, 13*(3), 319-340.

DeLone, W. H., & McLean, E. R. (2003). The DeLone and McLean model of information systems success: A ten-year update. *Journal of Management Information Systems, 19*(4), 9-30.

Hevner, A. R., March, S. T., Park, J., & Ram, S. (2004). Design science in information systems research. *MIS Quarterly, 28*(1), 75-105.

International Committee for Information Technology Standards. (2004). *ANSI/INCITS 359-2004: Role Based Access Control*. (Revised as INCITS 359-2012.) See NIST RBAC project: https://csrc.nist.gov/projects/role-based-access-control

Peffers, K., Tuunanen, T., Rothenberger, M. A., & Chatterjee, S. (2007). A design science research methodology for information systems research. *Journal of Management Information Systems, 24*(3), 45-77.

Sandhu, R. S., Coyne, E. J., Feinstein, H. L., & Youman, C. E. (1996). Role-based access control models. *IEEE Computer, 29*(2), 38-47.

The Independent (Uganda). (n.d.). *Public universities develop new students registration system*. https://www.independent.co.ug/public-universities-develop-new-students-registration-system/

Uganda. (2019). *Data Protection and Privacy Act, 2019*.
