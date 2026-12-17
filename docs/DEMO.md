# Presenting the demonstration

A script for showing University SIS from start to finish in about 20 minutes, with every account you need.
The demonstration university is modelled on **public information** about Nexus International University
(niu.ac.ug): its five faculties, its programmes, three terms a year (trimesters: September, January, May)
and its published fee ranges. NIU does not publish its course units, so the course units, people, marks and
payments are invented. The demonstration does not claim that NIU uses or endorses the system.

## 1. Start it (once, before the presentation)

On the presentation laptop (Docker with the compose plugin; ports 80 and 443 free):

```bash
cd deploy/hosted
cp .env.example .env          # first time only
docker compose up -d --build
docker compose logs -f api    # wait for "Booting worker" (about 2 minutes the first time)
```

To start again from clean data before a rehearsal: `docker compose down -v && docker compose up -d`.

| Address | What it is |
| --- | --- |
| http://console.localhost | The **University SIS home page** (the company's product page: modules, plans, demo requests, the list of universities) |
| http://console.localhost/console | The **Platform Console**, the company's tech-admin platform (link "Platform team sign-in" in the footer) |
| http://niu.localhost | NIU's portal home page: programmes, **Student portal** (`/student`), **Staff portal** (`/staff`), verification |
| http://demo.localhost | A second, smaller university (Demo University), to show that universities are kept apart |

`*.localhost` reaches your own computer in Chrome, Edge and Firefox with no set-up. Use Chrome or Edge for
the presentation, and open each role in its own **window** (or a guest profile) so sign-ins do not mix.

## 2. Accounts

Every university account below uses the password **`Demo@12345`**.

| Who | Email | What to show |
| --- | --- | --- |
| Platform operator (University SIS team) | `ops@sis.test` / `Platform@12345` | Console: universities, onboarding, administrators, DNS, pause |
| University Administrator | `admin@niu.test` | People, roles, structure, setup wizard, university rules, approval chains |
| Academic Registrar | `registrar@niu.test` | Admissions, results waiting for the Registrar, document desk, help-desk tickets |
| Bursar (Finance) | `finance@niu.test` | Fees and payments, recording a payment |
| Dean, Computing and Technology | `dean.computing@niu.test` | Results waiting for the Dean |
| Dean, Business and Management | `dean.business@niu.test` | |
| Dean, Nursing, Midwifery and Health Sciences | `dean.health@niu.test` | |
| Dean, International Development | `dean.development@niu.test` | |
| Dean, Education and Social Sciences | `dean.education@niu.test` | |
| Lecturer, Computing | `lecturer@niu.test` | Teaches CSC2101 and STA2101 this term (marks already submitted) |
| Lecturers of the other faculties | `lecturer.business@niu.test`, `lecturer.health@niu.test`, `lecturer.development@niu.test`, `lecturer.education@niu.test` | |
| Student, BSc Computer Science, year 2 | `student@niu.test` (Sarah Nansubuga, `2025/BSC-CS/0001`) | Courses, results and CGPA, fees (60% paid), help desk, transcript request |
| Student who has not cleared fees | `brian.ssemakula@niu.test` (30% paid) | His coordinator assigned his courses, but the 50% fee rule stops him accepting them |
| Programme Coordinator, Computing | `coordinator.computing@niu.test` | Assigns the term's courses, decides drop requests, and teaches CSC2102 and CSC2103: marks (draft, submit), teaching materials, a submission to mark |
| Other students | `joan.atim@niu.test`, `isaac.kato@niu.test` (BSc IT), `peter.okot@niu.test`, `esther.nambi@niu.test` (BBA), `mercy.akello@niu.test` (BSc Public Health), `samuel.wasswa@niu.test` (BA Development Studies), `ivan.mukasa@niu.test`, `patricia.nalwoga@niu.test` (BSc Software Engineering), `agnes.namata@niu.test`, `ritah.auma@niu.test` (Diploma in Nursing), `moses.tumusiime@niu.test` (BEd), `hellen.kyomuhendo@niu.test` (MBA) | |
| Demo University administrator | `admin@demo.edu` | The second university |

NIU's Student portal lists the student accounts and its Staff portal the staff accounts, because NIU is
marked as a demonstration. Each person has one account, which works in either portal.

## 3. What is in the demonstration

* **Structure:** NIU's five faculties and 77 programmes from certificates to master's degrees, as listed on niu.ac.ug.
* **Calendar:** trimesters. 2025/2026 terms 1-3 are finished; **2026/2027 term 1** (from 28 September 2026)
  is the current term, with registration open; 2026/2027 term 2 (January 2027) is the next intake.
* **Fees:** per term, from NIU's published ranges (certificate UGX 600,000; diploma 750,000; bachelor's
  1,300,000; master's 1,200,000; PGD 1,500,000). Students must pay **50%** before they can register.
* **History:** eight continuing students have three finished terms of approved results, so transcripts and
  CGPAs are real calculations.
* **Work in progress, ready to demonstrate:** results waiting for the Dean, one waiting for the Registrar,
  draft marks, four applications waiting for admission, two help-desk tickets, a transcript request, an
  assignment submission, and a transcript whose code **NIUX-2026-DEMO** can be verified publicly.

## 4. The presentation, step by step

### Part A: the company, its product and its tech-admin platform (4 minutes)

University SIS is presented as a product sold by a company that manages universities' information for them
(like Odoo for businesses).

1. Open **http://console.localhost**: the product's home page: modules, how a university gets started,
   hosted or on-premise, plans, and the **universities already on the service** (each one appears there
   automatically when it is onboarded, with a link to its portal). **Sign in** leads to that list: students
   and staff always sign in at their own university's portal.
2. Play a university: **Request a quote** on a plan and send the form (e.g. *Kampala Example University*).
3. Footer › **Platform team sign-in**, sign in as `ops@sis.test`. The overview shows new enquiries and
   renewals due. **Enquiries** shows the request; click **Onboard**: the form is filled from the enquiry.
   Add the address `keu.localhost` and create it. The console shows the administrator's **one-time
   password** and the DNS record their ICT team adds. Say: *only the platform team creates a university and
   its first administrator; nobody can sign up on their own.*
4. Open NIU in the console: **Subscription** (plan, paid until, listed on the home page), **University
   administrators** (add another, or a new one-time password), web addresses with **Check DNS**, the Google
   Workspace domain, and **Pause university** (for example when a university stops paying).

### Part B: the university's own setup (3 minutes)

1. In a new window open **http://keu.localhost**: the new university's portal home page. Click **Staff
   portal**, use `admin@keu.test` and the one-time password. The system asks for a new password, then opens the **setup
   wizard**.
2. Walk through it and show that answers steer the next steps: choose *Faculties only* and the approvals
   step makes the **Dean** the first approver; choose *Departments* and it becomes the **Head of
   Department**. Choose *Sign in with Google* and it asks for the Workspace domain.

### Part C: a university in use, NIU (12 minutes)

1. **http://niu.localhost**: NIU's portal home page with its faculties and programmes (filter by level,
   search) and the two portals. NIU's own website (niu.ac.ug/login) would simply link to them.
2. **Student portal** (`student@niu.test`): home page, *Courses* (registered this term, timetable), *Results*
   (three terms approved, CGPA, Software Engineering marks still hidden because they are not approved),
   *Fees* (60% paid, statement, generate a payment reference, *Simulate the bank payment*), *Help desk*
   (the answered ticket), *Documents* (transcript request in progress).
3. **Student who has not paid enough** (`brian.ssemakula@niu.test`): at NIU the programme coordinator
   assigns each term's courses and the student accepts them. *Courses* shows the four courses the Computing
   coordinator assigned to Brian; click **Accept** on one: the system refuses and says why (the 50% fee
   rule the university chose in the wizard). Only this term's courses are listed; earlier terms are on
   *Results*.
4. **Lecturer** (`coordinator.computing@niu.test`: the Computing coordinator also teaches CSC2102):
   *Marks*, choose CSC2102: a table with a row per student (number, name, coursework /40, exam /60, total,
   grade, status). The marks are drafts: change one, **Save**, then **Submit**. Show *Teaching*: materials and
   Joan's submitted project proposal.
5. **Dean** (`dean.computing@niu.test`): *Approvals* lists the Algorithms results; approve one. It moves to
   the Registrar.
6. **Registrar** (`registrar@niu.test`): approve it; the student now sees the grade. Then *Admissions*:
   four applications for January 2027. **Admit** one: the student number and a temporary password appear,
   and the first invoice is issued automatically. Show the *Document desk* and *Student tickets*.
7. **Bursar** (`finance@niu.test`): *Fees & payments*: record a payment for Brian that takes him past 50%
   (UGX 300,000 or more). The automation rule *Enrol core courses once cleared* registers him for his four
   courses at once: refresh Brian's *Courses* and *Timetable*.
8. **Anyone** (no sign-in): http://niu.localhost/verify and enter **NIUX-2026-DEMO**: a genuine transcript.
9. **Administrator** (`admin@niu.test`): *Students* and *Staff* are organised by faculty (a tab for each).
   On *Staff*, **Enrol staff**: e.g. a new Lecturer in Computing with a temporary password (or Google
   Workspace); the staff number and one-time password appear, and the new lecturer can sign in at once on
   the Staff portal. Then *Roles*, *Structure*, *University rules*, *Approval chains*.
10. Show **http://demo.localhost**: another university on the same installation, with its own data. NIU's
    accounts do not exist there.

### Part D: on-premise (1 minute, or show the documentation)

The same images run on the university's own server (`deploy/onprem`): first visit asks for the one-time setup
code from the server log, then the university's name and administrator, then the same wizard. See
[ON_PREMISE.md](ON_PREMISE.md).

## 5. If something goes wrong

| Problem | Fix |
| --- | --- |
| `niu.localhost` does not open | Use Chrome or Edge, or add `127.0.0.1 niu.localhost console.localhost demo.localhost keu.localhost` to the hosts file |
| Port 80 is busy | Set `HTTP_PORT=8080` in `.env`, `docker compose up -d`, and use `http://niu.localhost:8080` |
| Signed in as the wrong person | Sign out (top right) or use another browser window |
| Want the data as it was | `docker compose down -v && docker compose up -d` (about 2 minutes) |
| The free online demo (Render) | Uses one shared address: type the university key **niu** on the sign-in page |
