# University SIS: User Manual

**Version 1.0 · Written for the system as it stands today · Final-year project by Kalibbala Joseph, Nexus International University**

This manual explains how to use the University Student Information System. It is organised by **who you are**.
Go straight to your chapter; you do not need to read the others.

| I am a ... | Read |
| --- | --- |
| Student | [Chapter 3](#3-student-guide) |
| Lecturer | [Chapter 4](#4-lecturer-guide) |
| Head of department, dean, registrar or assistant | [Chapter 5](#5-approvers-and-office-holders) |
| Finance officer | [Chapter 6](#6-finance-officer-guide) |
| University administrator | [Chapter 7](#7-administrator-guide) |
| Technical staff who must add data not yet in the screens | [Appendix A](#appendix-a-tasks-done-through-the-api) |

---

## Contents

1. [Getting started](#1-getting-started)
2. [Finding your way around](#2-finding-your-way-around)
3. [Student guide](#3-student-guide)
4. [Lecturer guide](#4-lecturer-guide)
5. [Approvers and office holders](#5-approvers-and-office-holders)
6. [Finance officer guide](#6-finance-officer-guide)
7. [Administrator guide](#7-administrator-guide)
8. [Ideas you will meet](#8-ideas-you-will-meet)
9. [Worked example: a student from admission to transcript](#9-worked-example-a-student-from-admission-to-transcript)
10. [Messages you may see and what to do](#10-messages-you-may-see-and-what-to-do)
11. [Frequently asked questions](#11-frequently-asked-questions)
12. [Keeping your account and data safe](#12-keeping-your-account-and-data-safe)
13. [What this version does not do yet](#13-what-this-version-does-not-do-yet)
14. [Quick reference](#14-quick-reference)
15. [New features: payments by PRN, grading, learning, graduation documents, help desk](#15-new-features)
- [Appendix A: Tasks done through the API](#appendix-a-tasks-done-through-the-api)
- [Appendix B: Glossary](#appendix-b-glossary)

---

## 1. Getting started

### 1.1 What you need

* A phone, tablet or computer with a web browser (Chrome, Edge, Firefox or Safari, recent version).
* An internet connection. The pages are light, so a mobile data connection is enough.
* Your **university key**, **email** and **password**, given to you by your university.

### 1.2 Signing in

<img src="images/manual/m-login.png" width="260" alt="Sign-in screen on a phone">

1. Open the web address your university gave you (for example `sis.niu.ac.ug`). The sign-in screen shows your university's name.
2. On the free online demonstration only, you also see a **University key**. It is filled in for you; change it only if you were told a different one.
3. Type your **email** and **password**.
4. Press **Sign in**.

If your university has switched on Google, you will also see **Sign in with Google**. Use the account that ends with your university's address.

If you were given a **one-time password**, you are asked to choose your own before anything else.

> **The first time the server is used after a quiet period it can take up to a minute to answer.** This is normal on free hosting. Wait, then try again once.

### 1.3 Trying the demonstration

Two demonstration universities have ready-made people: the **NIU example** (key `niu`, or the address `niu.localhost` on a local installation) and the **Demo University** (key `demo`). The password for all of them is `Demo@12345`, and the NIU example lists its accounts on its sign-in screen (`student@niu.test`, `lecturer@niu.test`, `dean.computing@niu.test`, `registrar@niu.test`, `finance@niu.test`, `admin@niu.test`). The Demo University's accounts are:

| Person | Email | Use it to learn |
| --- | --- | --- |
| Student | `student@demo.edu` | Chapter 3 |
| Lecturer | `lecturer@demo.edu` | Chapter 4 |
| Registrar | `registrar@demo.edu` | Chapter 5 |
| Programme Coordinator | create one: give a lecturer the role *Programme Coordinator* | Section 15.3a |
| Head of department | `hod@demo.edu` | Chapter 5 |
| Assistant | `assistant@demo.edu` | Chapter 5 (fewer powers) |
| Finance | `finance@demo.edu` | Chapter 6 |
| Administrator | `admin@demo.edu` | Chapter 7 |

### 1.4 Signing out

Press the **sign-out icon** (arrow leaving a box) at the top right. Always sign out on a shared or public computer.

---

## 2. Finding your way around

### 2.1 On a phone

<img src="images/manual/m-home.png" width="240" alt="Home on a phone"> <img src="images/manual/m-menu.png" width="240" alt="Menu on a phone">

* The **bottom bar** gives the four main screens for your role.
* The **menu icon** (three lines, top left) opens the full list.
* The **bell** at the top right shows how many things need your attention.

### 2.2 On a computer

The **menu is always on the left**. Screens are grouped as **Main**, **Student**, **Work** and **Set-up**.

### 2.3 You only see what you may use

Each person sees only the menu items their role allows. A student never sees *Approvals*; a lecturer never sees *Set-up*.
If a screen you expect is missing, you do not have the permission for it. Ask your administrator (see [Chapter 7.3](#73-roles-and-people)).

### 2.4 Home

Home shows your name, your **roles and where you hold them** (for example "Head of Department · Department of Computer Science"),
a few numbers (courses, fees owing, approvals waiting) and your **notifications**.

---

## 3. Student guide

You can do five things yourself: register for courses, see results, see fees, update your phone and confirm your details.
Anything that changes your academic record (like changing programme) is sent to staff for approval.

### 3.1 Registering for courses

<img src="images/manual/m-courses.png" width="260" alt="Courses screen">

1. Open **Courses**. The top shows the semester and whether registration is open.
2. Under **Registering as**, choose how you are registering. The usual choice is **normal**. Your university may also offer **retake**, **supplementary** or **missed**.
3. In **Available courses**, press **Register** beside a course.
4. The course moves up to **My registrations**.

Behind the scenes the system checks, in this order: you are an active student; registration is open; you are not already registered;
seats are left; you have passed the prerequisites; you will not exceed your credit limit; there is no timetable clash; and **your fees are cleared**.
If a check fails you get a plain message (see [Chapter 10](#10-messages-you-may-see-and-what-to-do)).

**Core courses** of your programme are added **for you** once your fees are cleared. **Electives, retakes and similar choices are yours to make.**

To leave a course, press **Drop** beside it. You can drop only while registration is open and before marks exist. You can register again for a course you dropped. A university may switch off self-registration or self-dropping (see University rules); you are then told to go through the registry.

### 3.2 Seeing your results

<img src="images/manual/m-results.png" width="260" alt="Results screen">

Open **Results**. You will see your **cumulative GPA**, **credits earned**, and each semester with its courses, marks and grades.
Only results **approved by your university** appear. Marks still being checked are hidden until they are approved.

### 3.3 Seeing your fees

<img src="images/manual/m-fees.png" width="260" alt="Fees screen">

Open **Fees**. For each invoice you see the amount, what you have paid, the balance and the due date.
Payments are recorded by the finance office, so a payment may take a short time to show after you pay. Keep your receipt or transaction reference.

### 3.4 Your profile (menu: My profile)

<img src="images/manual/m-profile.png" width="260" alt="Profile screen">

* **Contact:** change your **phone** and press **Save**.
* **Confirm my details:** press **My details are correct** when your name, number and programme are right. If something is wrong, tell the registrar's office.
* **Ask to change programme:** choose the new programme, give a reason and press **Send request**. It goes through the approval steps your university chose.
  You will get a notification when it is approved or rejected, with the reason.

You **cannot** change your student number, programme, year or status yourself. This protects the integrity of your record.

### 3.5 Notifications

On **Home**, **Notifications** lists updates such as "Invoice issued", "Welcome" and "Request approved/rejected".

---

## 4. Lecturer guide

### 4.1 Entering marks

<img src="images/manual/d-marks-course.png" width="520" alt="Marks entry">

1. Open **Marks**.
2. Choose your **course**. The subtitle shows the limits set by your university, for example *coursework out of 40, exam out of 60*.
3. For each student type the **coursework** and **exam** marks.
4. Press **Save**. The total and grade appear. The row is a **draft**; you can change it.
5. When the marks are correct, press **Submit**. The status becomes **submitted** and the boxes lock.

### 4.2 What happens after you submit

Your marks become a **request** that goes through your university's **approval chain** (for example: head of department, then registrar).
You cannot approve your own submission. If an approver **rejects** it, the marks return to **draft** with a **note** so you can correct and submit again.
When the chain finishes, the result becomes **official** and students can see it.

### 4.3 Good practice

* Check marks before submitting; submitted marks are locked.
* Marks outside your university's limits are refused.
* You can enter marks for your own courses. Someone with extra authority (such as a registrar) may enter or correct marks within their unit.

---

## 5. Approvers and office holders

This chapter covers **head of department, dean, registrar and assistant**. What you may do depends on the role your university gave you
and **where** you hold it. A head of Computer Science acts for Computer Science, not for Mathematics. A dean acts for all departments below them.

### 5.1 Approvals

<img src="images/manual/d-approvals.png" width="560" alt="Approvals screen">

**Waiting for you** lists requests whose current step is yours. For each you see what it is, who asked, when, and the **steps** (the one in dark is current).

1. Read the summary.
2. Press **Approve** or **Reject**.
3. In the box add a note. **When rejecting, give a reason**; the requester will see it.
4. Press **Confirm**.

**Requests I made** shows requests you started and what became of them.

**Rules the system enforces for you**

* You **cannot approve a request you made yourself**.
* One person **cannot approve two steps** of the same request, even if they hold both roles.
* You can act only on requests inside **your part of the university**.

### 5.2 Students

<img src="images/manual/d-students.png" width="560" alt="Students list">

**Students** lists students in your part of the university. Use the search box (name, number or programme).
If you may start requests, **De-enrol** appears beside active students. It does **not** happen at once: it is sent through the approval chain.

### 5.3 What assistants can do

An **assistant** has their own role, normally with fewer permissions: for example viewing staff, students and results but **not** approving.
Your administrator can change this. If the head is away, the head can **delegate** their role to someone for a set period; the cover ends by itself and cannot be passed on.

---

## 6. Finance officer guide

<img src="images/manual/d-payments.png" width="560" alt="Fees and payments screen">

### 6.1 Issuing invoices

On **Fees & payments**, press **Issue invoices for [semester]** (needs the fee-management permission). The system invoices every active student whose programme, semester and fee category has a fee set up, and who has no invoice yet. It reports how many were created.

### 6.2 Recording a payment

1. Find the student with the search box (student number).
2. Press **Record payment**.
3. Enter the **amount**, choose the **method** (cash, bank or mobile money) and type the **receipt or transaction reference**.
4. Press **Save**.

The reference must be **unique**. This stops the same payment being entered twice. A payment cannot be more than the balance.

### 6.3 What happens next

When a payment brings the student up to your university's clearance percentage, the student's core courses are enrolled automatically (if that rule is switched on). The student also receives updated figures on **Fees**.

---

## 7. Administrator guide

The administrator configures the university. **Nothing here is decided by the system:** you decide, and the system enforces.

### 7.0 The setup wizard (first sign-in)

The first time an administrator of a new university signs in, the **setup wizard** opens. It asks a few
questions, one step at a time, and configures the system with each answer:

1. **Where people will find you**: how the system is run (hosted or on your own server) and your web address, with the DNS record your ICT team adds and a **Check the address now** button.
2. **How people sign in**: email and password, Google Workspace, or both. Choosing Google asks for your Workspace domain (e.g. `niu.ac.ug`).
3. **Your structure**: for example *Faculties only* plus the names of your faculties. Skipped, with the reason, if your structure already exists.
4. **Your teaching year**: semesters or trimesters, and (optionally) the first day of the current term.
5. **Marks and grades**: the coursework/exam split and the grading scale.
6. **Fees and registration**: whether students must pay before registering, and what percentage.
7. **Who approves what**: light, standard or strict. The chain follows your structure: with departments the Head of Department approves first, with faculties only the Dean.

**Do this later** leaves the wizard; a reminder stays on the Home screen and the menu shows **Setup wizard (to finish)**.
Everything can be changed afterwards on the screens below, and **Go through it again** reopens the wizard.

### 7.1 Suggested set-up order

After the wizard (or instead of it):

1. **Structure**: levels, then units.
2. **Programmes** (and semesters, courses and fees; see Appendix A for the parts not yet in a screen).
3. **Roles**: what each kind of office-holder may do.
4. **People**: who holds which role, where.
5. **University rules**: marks limits, clearance, registration kinds, student-number format.
6. **Approval chains**: who approves what.
7. **Automation**: which routine steps run by themselves.

### 7.2 Structure

<img src="images/manual/d-structure.png" width="560" alt="Structure screen">

* **1 · Levels.** Name your own levels and give each a **rank** (1 is the top). Example: School (1), Department (2). Another university might use College (1), School (2), Department (3).
* **2 · Units.** Add each unit with a name, a short code, its level and where it **sits under**. A unit must sit under a unit on a **higher** level (lower rank number), so the tree stays a proper hierarchy.
* **3 · Programmes.** Add a programme (name, code) and the unit that **owns** it.

The **tree** on the left shows your structure as you build it.

### 7.3 Roles and people

<img src="images/manual/d-roles.png" width="560" alt="Roles and people screen">

**Roles.** A role is a named set of permissions. Press **Edit permissions** to tick what the role may do. To create a role, type a name and press **Create**, then choose its permissions.
The **administrator** role is protected: it cannot be edited or removed, so the university can never lock itself out.

**Who holds what, where.** Choose a **person**, a **role**, a **unit** (or "whole university") and a **position** (head, assistant, acting, member), then press **Assign**.
The power applies **at that unit and below it**. Use **Remove** to end an assignment.

**Permissions you can give**

| Permission | Lets the holder ... |
| --- | --- |
| structure.manage | Change the structure, programmes and courses in their unit |
| staff.view / students.view | See staff / students in their unit |
| students.manage | Change student records in their unit |
| admissions.manage | Review applications |
| marks.enter / marks.override | Enter marks for own courses / enter or correct marks in their unit |
| results.view | See results and transcripts in their unit |
| fees.view / fees.manage / payments.record | See, set up and record fees |
| requests.create | Start requests such as de-enrolment |
| approvals.act | Approve or reject steps |
| users.manage / roles.manage / settings.manage | Administer accounts, roles, rules |

### 7.4 University rules

<img src="images/manual/d-settings.png" width="560" alt="University rules screen">

| Rule | What it does | Default |
| --- | --- | --- |
| Maximum coursework mark | The most a lecturer may enter for coursework | 40 |
| Maximum exam mark | The most a lecturer may enter for the exam | 60 |
| Percent of invoice to be cleared | How much must be paid before course registration opens | 100 |
| Block registration until fees cleared | Turn the fee check on or off | On |
| Students may register themselves | When off, only the registry registers students and the Register button is hidden | On |
| Students may drop themselves | When off, students cannot drop; the registry still can | On |
| Kinds of registration | The choices a student sees when registering (comma separated) | normal, retake, supplementary, missed |
| Student number template | How new numbers look | `{year}/{programme}/{seq:04d}` |

Press **Save rules**. A value outside its allowed range is refused with a message. Example number: `2026/BSC-CS/0001`.

### 7.5 Approval chains

<img src="images/manual/d-flows.png" width="560" alt="Approval chains screen">

Each kind of action has a chain: **Publish results**, **De-enrol a student**, **Change a student's programme**.

* **Add step** adds an approver. Choose the **role** that must approve at that step.
* The bin icon removes a step. Steps run in the order shown.
* **Active** switches the chain on or off.
* Press **Save**.

For each step, the approver is the **holder of that role at the unit concerned or above it**. Changing a chain affects **new** requests only; requests already in progress keep the chain they started with.
If a chain has **no steps**, the action is **refused**, never approved by default.

### 7.6 Automation

<img src="images/manual/d-automation.png" width="560" alt="Automation screen">

Rules do **official, routine** steps when something happens. The starting rules are:

| When | The system does |
| --- | --- |
| A student is admitted | Issues the semester invoice; sends a welcome notice |
| A payment is recorded | Enrols the student in their core courses once fees are cleared |

Use the switch to turn a rule on or off. **Recent activity** lists what ran. A red mark means a rule failed (for example, no fee has been set for the programme).
A failure **never blocks** the main action; staff read the log and fix the cause.
The system **does not** choose electives, retakes or contact details for students.

### 7.7 Delegation (acting cover)

A head of unit can hand their role to a colleague for a period. Through the API (Appendix A.7) an administrator or the head creates the cover with an end date. It ends by itself, cannot outlast the original assignment, and cannot be passed on again.

### 7.8 A checklist for going live

- [ ] Levels and units match the university's real structure.
- [ ] Every head, assistant and office-holder has a role at the right unit.
- [ ] Roles have only the permissions they need (least privilege).
- [ ] Marks limits and clearance percentage are correct.
- [ ] Approval chains reflect real practice and each step has at least one person who holds the role.
- [ ] Fee structures exist for each programme, semester and fee category.
- [ ] At least two people hold the administrator role.
- [ ] Test accounts and demo data are removed.

---

## 8. Ideas you will meet

**Hierarchy.** Your university is a tree of units (for example School > Department). You name the levels.

**Scope.** A role is given **at a unit**. It works there and in everything below. This is why a head of one department cannot change another.

**Approval chain.** A list of steps. Each step names a role. The request moves forward as each step approves; one rejection stops it and returns it with a reason.

**Separation of duty.** The person who starts something cannot approve it, and one person cannot approve twice.

**Fee clearance.** Paying enough of the invoice (your university's percentage) so you may register.

**Automation.** The system performs routine steps by itself, writes down what it did, and never hides a failure.

**Draft, submitted, approved.** Marks start as a draft (editable), become submitted (locked, waiting), then approved (official, visible to students).

---

## 9. Worked example: a student from admission to transcript

This follows one student through the system. Try it with the demo accounts.

| Step | Who | Does | What happens |
| --- | --- | --- | --- |
| 1 | Registrar | Admits an applicant (Appendix A.5) | Login and student number created; invoice issued; welcome notice sent |
| 2 | Finance | **Fees & payments** > Record payment | Balance falls; if cleared, core courses are enrolled |
| 3 | Student | **Courses** | Core courses already listed; chooses electives |
| 4 | Lecturer | **Marks** > enter, Save, Submit | A request is created |
| 5 | Head of department / Registrar | **Approvals** > Approve | Result becomes official |
| 6 | Student | **Results** | Marks, grade, GPA and credits appear |
| 7 | Administrator | **University rules** | Lower the clearance to 50%, then repeat step 2 with half the fee to see registration open sooner |
| 8 | Administrator | **Approval chains** | Add a second step; submit new marks; see both approvals required |

---

## 10. Messages you may see and what to do

| Message (shortened) | Meaning | What to do |
| --- | --- | --- |
| Your semester invoice has not been issued yet | Finance has not invoiced you | Contact the finance office |
| Fees not cleared: N% of the invoice must be paid | You have paid less than your university requires | Pay more, then ask finance to record it; try again |
| Registration is closed for this semester | The registration period has ended | Ask the registrar's office |
| This course is full | No seats left | Choose another offering |
| Missing prerequisites | You have not passed a required course | Register for the prerequisite first |
| This would exceed the N-credit limit | Too many credits in the semester | Drop a course first |
| Timetable clash with COURSE | Two courses meet at the same time | Choose one |
| Already registered for this course | You are already in it | Nothing to do |
| Unknown registration kind | The kind you chose is not offered | Choose one from the list |
| Coursework / Exam must be between 0 and N | A mark is outside your university's limit | Correct the mark |
| Submitted or approved results are locked | Marks cannot change now | Ask an approver to reject (to return it) |
| Payment is more than the outstanding balance | Over-payment | Check the amount |
| A payment with this reference already exists | Duplicate reference | Check whether it was already recorded |
| You cannot decide this request | You started it, you already approved an earlier step, or it is not your step or unit | Ask the right person |
| No approval flow is configured for this action | The administrator has not set a chain | Administrator: Chapter 7.5 |
| You do not have permission to do this here | Your role does not cover this unit or action | Ask your administrator |
| Cannot reach the server | Connection or server waking up | Wait a minute and try again |
| Invalid credentials / 401 | Wrong email or password | Check and retry; after many tries sign-in is briefly blocked |

---

## 11. Frequently asked questions

**I submitted marks by mistake. Can I change them?** Not yourself. Ask an approver to **reject** the request; the marks return to draft with a note.

**Why can't I see my latest marks?** They are not official until the approval chain finishes.

**I paid but my courses are not open.** Finance must record the payment, and the total must reach your university's clearance percentage.

**Why were some courses added without my asking?** They are your programme's core courses. The system adds them after your fees are cleared. Electives are your choice.

**Can I change my name or student number?** No. Tell the registrar's office; they change records through the proper process.

**The page is blank or slow in the morning.** The server may be waking up. Wait about a minute and refresh once.

**I forgot my password.** Contact your university administrator. (A self-service reset is not in this version.)

**Why can't the head of Mathematics see Computing students?** Roles apply at a unit and below. This is deliberate.

**Does the system decide anything about my marks or status?** No. People decide through approvals. The system only does routine, rule-based steps and records what it did.

**Who can see my data?** You see your own. Staff see only what their role allows, in their own part of the university.

---

## 12. Keeping your account and data safe

* Use a strong password that you use nowhere else. Do not share it.
* Sign out on shared computers.
* Be careful with screenshots: they can show names and marks.
* Staff: use only the permissions your job needs and report any access you should not have.
* If you think your account was used by someone else, tell your administrator at once.
* Administrators: keep at least two administrators; remove access for people who leave; review roles each semester.

---

## 13. What this version does not do yet

This manual describes the system **as it is today**. Some parts exist in the server but not yet as screens; some are not built.

| Item | Status |
| --- | --- |
| Create users, staff, courses, offerings, curriculum, fee structures, semesters, applications | Available through the API (Appendix A); screens planned |
| Admit applicants | Through the API; screen planned |
| Change your own password; reset a forgotten password | Not in the screens yet; ask the administrator |
| Names instead of numbers in the marks list | The list shows student numbers by id; improvement planned |
| Delegation (acting cover) | API only; screen planned |
| Attendance, exam timetable, PDF transcripts, reports and exports | Not built |
| Live bank or mobile-money connection | PRN and partner API built and tested with a sandbox; **no live provider connected** |
| File uploads for resources and assignments | Not built; links are used |
| Creating Google Workspace accounts, directory sync, Classroom | Not built; sign-in with existing accounts works |
| Email and SMS | Not built; notices appear inside the system |

---

## 14. Quick reference

### 14.1 What each starting role can do

The university can change all of these.

| Role | Main powers |
| --- | --- |
| Administrator (protected) | Everything, university-wide |
| Registrar | Structure, staff and students, admissions, marks override, results, fees view, start requests, approve |
| Dean | Structure, staff, students, results, start requests, approve (in their unit and below) |
| Head of department | The same, in their department |
| Assistant | View staff, students, results |
| Lecturer | Enter marks for own courses; view students |
| Finance | View and set up fees; record payments; view students |
| Student | Own courses, results, fees, profile |

### 14.2 Where to find things

| I want to ... | Menu |
| --- | --- |
| Register for a course | Courses |
| See marks and GPA | Results |
| See what I owe | Fees |
| Enter marks | Marks |
| Approve or reject | Approvals |
| See students | Students |
| Record a payment | Fees & payments |
| Build the structure | Structure |
| Create roles, assign people | Roles & people |
| Change marks limits, clearance | University rules |
| Decide who approves | Approval chains |
| Switch routine steps on or off | Automation |

---

## 15. New features

**Your own home page.** (Coordinators see requests waiting for them.) After sign-in, everyone lands on a home page made for their work: students see CGPA, credits, fees owed, work to hand in and clearance; lecturers see their courses and marks; the registry, finance, admissions and administrators each see their own counts and shortcuts. Only shortcuts you have permission for appear.

### 15.1 Paying with a PRN (student)

1. Open **Fees**. Choose an invoice and press **Generate PRN**. Leave the amount empty to pay the whole balance, or type a smaller amount to pay part.
2. You get a 13-digit PRN, the exact amount and an expiry date. Pay **exactly that amount** at your bank or by mobile money and quote the PRN.
3. When the bank reports the payment, your receipt and balance update by themselves. Nobody needs to type anything.
4. To pay a different amount, press **Replace with a new PRN**; the old one stops working. An expired PRN is simply replaced.

![Fees on a phone](images/manual/m-fees.png)

In a demonstration setup a **Simulate the bank payment** button appears. It is for demonstration only and is off in real use.

### 15.2 Results, terms and CGPA (student)

**Results** is grouped by term (semester or trimester, as your university decides). It shows the term GPA, your **CGPA**, credits earned and your degree class.
If you repeated a course, the page says which attempt counts according to your university's retake policy.

![Results on a phone](images/manual/m-results.png)

### 15.3 Courses, resources and assignments (student and lecturer)

Students open **Courses > Learn** to see notes and links for courses they are registered in, hand in assignments (a link and a note) before the deadline, and read marks and feedback.
Lecturers use **Teaching** to add resources, create assignments, and mark submissions. Marked work is locked.

![Learning on a phone](images/manual/m-learn.png)
![Teaching](images/manual/d-teaching.png)

### 15.3a Who decides your courses: three ways to register (student, coordinator, administrator)

The administrator chooses one way under **University rules > How students get their courses**:

| Way | What the student does | What the coordinator does |
| --- | --- | --- |
| **Students register themselves** (default) | Press **Register** or **Drop** | Nothing |
| **Students ask; the coordinator decides** | Press **Ask to register** or **Ask to drop** | Accepts or rejects each request, giving a reason when rejecting |
| **The coordinator assigns the term's courses** (recommended) | Opens **Courses**, sees the assigned courses and presses **Accept** to join, or **Decline** | Chooses a programme and ticks the term's courses; every active student of the programme is offered them |

In the first way the administrator can also switch off **Students may register themselves** and **Students may drop themselves**; the registry can still act for the student.

**The Programme Coordinator.** This is a lecturer who also holds the role *Programme Coordinator* for a department or faculty (**People > add role**). Their menu gains one item, **Coordination**, which holds everything they do, in tabs, and their home page shows the requests waiting for them. They can only act on students of programmes in their own unit.

1. Open **Coordination** in the menu.
2. The **Programmes** tab lists every programme in the coordinator's area with its active students; pick one to work on it. In **Assign courses**, choose the programme, tick the courses and press **Offer to students**. Students already registered or already offered a course are skipped, and each student receives a notice.
3. In the **Requests** tab, under **Requests to register** and **Requests to drop**, press **Accept** or **Reject**. The student is told either way.
4. Under **Offered, waiting for the student**, see who has not answered yet.

When a student accepts, every normal rule is checked again (seats left, prerequisites, credit limit, timetable clash, fees), so an offer that has become impossible is refused with the reason. A student cannot drop a course that already has marks.

### 15.3b Rolling intake: the module map and "My progress" (student and coordinator)

Trimester universities admit students all year, so "year 2, semester 1" means nothing: a student who joined in May and one who joined in September are in different places but sit in the same classes. The system therefore tracks **modules completed**, not calendar position.

**The coordinator submits the programme's modules once.** Open **Coordination** in the menu, then the **Module map** tab, choose the programme, and under **Module map of the programme** write one module per line: `code, stage, core or elective, terms`. Stage 1 is first. Terms are the trimesters the module runs in, joined with `+` (blank means every term). Example:

```
CSC1101, 1, core
CSC1201, 2, core, 1+3
CSC2150, 3, elective
```

Prerequisites come from the course itself. An unknown course code stops the whole upload so nothing is half saved.

**The system then works out each student's next courses.** It takes the modules the student has not passed, whose prerequisites are passed and that run this term. Retakes come first, then the lowest stage, within the programme's credit limit. Electives are never proposed because the student chooses them. Press **Offer each student their next courses** and every student gets their own list to accept (section 15.3a), whenever they joined. The page also lists each student with modules passed, retakes and what is proposed.

**The student sees it under My progress:** modules passed out of the total, credits, a bar, what is suggested this term, and every module grouped by stage with its state (*Passed*, *Failed: retake*, *This term*, *Offered to you*, *To do*) and the reason a module is not available now (for example *Needs CSC1101 first* or *Does not run this term*).

### 15.4 Graduation documents (student)

**Documents** shows your **graduation clearance** list: each item, who is responsible and whether it is cleared. Fees are checked automatically.
Request a transcript, certificate or letter and choose digital, collect or courier. Follow the steps on the timeline; for courier you will see the tracking reference.
Every issued document has a code and a QR. Anyone can check it on the public **Verify** page.
If a request is refused, the message names what is missing, for example *Clearance is outstanding: Library*.

**Still studying? Statement of results for employers.** On **Documents**, press **Get my statement of results** (or **Get a verifiable statement for employers** on the Results page). It lists your approved results to date, is issued at once with no approval or clearance, and carries a code and QR. An employer scans the QR or types the code on the public **Verify** page and sees that it is genuine, with your name, programme and CGPA to date, marked as *results to date*. Asking again the same day gives the same document; new approved results give a new one. If your university switches this off, the button is hidden. A statement is not a transcript or a certificate; those still follow the request steps above.

![Documents](images/manual/m-documents.png)
![Printable document with QR](images/manual/d-print.png)
![Public verification](images/manual/d-verify.png)

### 15.5 Help desk (student and office)

Open **Help**, write your question and send it. Your ticket shows the date by which the office should reply. Office staff see a queue with **Reply overdue** flags.

![Help on a phone](images/manual/m-help.png)
![Office tickets](images/manual/d-tickets.png)

### 15.6 Registrar: grading, clearance and requests

* **Grading:** set grade letters, minimum scores and points, and the degree classes. Incoherent scales are refused. Existing grades are not changed.
* **Clearance:** define the items and the office for each, then clear students as they finish.
* **Document requests:** open the desk, approve, mark ready, dispatch with a tracking reference, complete or revoke.

![Grading](images/manual/d-grading.png)
![Desk](images/manual/d-desk.png)
![Clearance](images/manual/d-clearance.png)

### 15.6a Modules: adopt the system in parts (administrator)

Open **Modules**. The system is made of parts: *Admissions*, *Fees and payments*, *Courses and registration*, *Marks, results and grading*, *Learning resources*, *Graduation and documents* and *Help desk*. Switch on only what you need. People, structure, roles, rules and approvals are always there. The setup wizard asks the same question first ("What do you want to start with?"), and you can answer later.

- A part that is off disappears from every menu and its API answers *module_disabled*. Nothing is deleted, and switching it back on restores it.
- Some parts need others (Results needs Courses; Documents needs Results). The page switches the needed ones on for you.
- The public page that checks a document code stays available.

**Already have an admission portal that works? Keep it.** Under **Payment channels** create a channel of type *Admission portal*; its key is shown once. Your portal then reports each applicant:

```
POST /api/channel/applications/      Authorization: Channel <key>
{ "external_reference": "PORTAL-77", "first_name": "Ann", "last_name": "Auma",
  "email": "ann@example.org", "programme": "BSC-CS", "status": "admitted" }
```

The same reference updates the same record, so repeating is safe. `status` is *submitted*, *admitted* or *rejected*. An admitted applicant gets a student number and login here, and `GET /api/channel/applications/PORTAL-77/` returns the status and student number, so the applicant can be traced from the portal to the student record. A portal key cannot report payments, and a bank key cannot post applicants.

### 15.6b University leadership (administrator)

Besides the Registrar and the deans, the system comes with ready-made roles for **Chancellor**, **Vice Chancellor**, **Deputy Vice Chancellor (Academic Affairs)**, **Deputy Vice Chancellor (Finance and Administration)** and **University Secretary**. They are ordinary roles: rename them, change their permissions, or add your own (for example a Director of ICT) under **Roles**, assign them under **People**, and use them as steps in **Approval chains** (for example a Vice Chancellor step). The NIU example has an account for each (`vc@niu.test`, `chancellor@niu.test`, `dvc.academic@niu.test`, `dvc.finance@niu.test`, `secretary@niu.test`) and a coordinator (`coordinator.computing@niu.test`).

### 15.6e Lecturers and the timetable (coordinator, head of department, dean)

Coordinators, heads of department and deans hold the permission **teaching.plan** for their own unit. A coordinator finds it in **Coordination > Lecturers and timetable**; a head of department or dean has **Teaching plan** in the menu. For each course on offer this term they:

1. **Choose the lecturer** from the staff of their area. The lecturer is told, and students see the name on their courses and timetable. A lecturer who already teaches at that time cannot be chosen.
2. **Add timetable slots**: day, start, end and venue. A venue already booked, or a lecturer already teaching at that time, is refused with the reason. Remove a slot with the cross on its chip.

**Students** see the result at once under **Timetable** in their menu: for each day, the time, course, venue and lecturer of the courses they are registered for.

![Student timetable](images/manual/m-timetable.png)

### 15.6c Admission offer and payment plans (registrar, administrator, student)

Each university decides how its admission and fee payment work. Under **University rules** the administrator sets:

* **Provisional admission** (`admissions.two_stage`): admit first, make the admission full later.
* **Conditions** (`admissions.conditions`): one per line, for example "Fill, sign and submit the acceptance and registration form", "Submit certified copies of your A-level and O-level certificates", "Pay the deposit or the full fees for the term".
* **Offer letter text** (`admissions.offer_letter`) with fields such as `{name}`, `{programme}`, `{student_number}`, `{conditions}` and `{payment_options}`, and the **signatory**.
* **Payment plans** (`fees.payment_plans`): one per line as `code | label | deposit percent | parts | days between parts`, for example `instalments | 10% deposit within one week, then 3 monthly payments | 10 | 3 | 30`. Leave it empty to allow only full payment. `fees.deposit_days` sets how long the deposit is allowed to take.

**Registrar:** in **Admissions**, open the **Admitted** tab and choose **Offer and conditions** to read the letter, print it, and tick each condition as it is met.

**Student:** a provisional student sees a notice on the home page and the **My offer** page with the letter, the checklist and an **Accept offer** button. You are fully admitted when you have accepted and every condition is ticked. On **Fees**, choose **All at once** or a plan before your first payment; the schedule shows each part, its due date and whether it is paid. The plan cannot change after a payment.

![My offer on a phone](images/manual/m-offer.png)
![Instalment plan on a phone](images/manual/m-fees-plan.png)
![Offer and conditions for the registrar](images/manual/d-offer.png)

### 15.6d Document templates and automatic issue (registrar)

Under **Set-up > Document templates** the registrar writes the wording of the **certificate**, **transcript**, **letter of completion** and **statement of results** once. Use fields such as `{name}`, `{student_number}`, `{programme}`, `{cgpa}`, `{classification}`, `{credits}`, `{issued_on}`, `{university}`, `{signatory}` and `{code}`; the system refuses a field it does not know. Set the **signatory** (name and title) and a **footer line**, and read the **preview** with a sample student. The transcript's table of courses stays automatic.

Switch on **Issue automatically** and an eligible, cleared student who asks for a document gets it at once, with no approval step; eligibility, clearance and fee rules still apply and a document can still be withdrawn. With it off, requests go through the approval chain as before. The wording is saved inside each document when it is issued, so changing a template later never alters a document already handed out.

![Document templates](images/manual/d-templates.png)

### 15.7 Administrator and finance

* **Settings:** choose **semester** or **trimester**, the retake policy, graduation credits and minimum CGPA, PRN validity, payment instructions, delivery options and the help-desk reply hours. You cannot return to semesters while a third term exists.
* **Payment channels (finance):** add a bank or mobile-money partner. The key is shown **once**; copy it then. Revoke it to stop the partner.
* **Payments:** record a payment by PRN when a bank sends a list instead of using the API.

![Settings](images/manual/d-settings.png)
![Channels](images/manual/d-channels.png)
![Payments by PRN](images/manual/d-payments-prn.png)

---

## Appendix A: Tasks done through the API

These tasks are for technical staff or the administrator. Replace `API` with your API address (for example `https://university-sis-api.onrender.com/api`),
`KEY` with the university key, and `TOKEN` with the `access` value returned by sign-in. Send JSON with `Content-Type: application/json`. A full list is in [`API.md`](API.md).

**A.1 Sign in and get a token**

```bash
curl -X POST API/auth/login/ -H "X-University: KEY" -H "Content-Type: application/json" \
  -d '{"email":"admin@demo.edu","password":"Demo@12345"}'
```

Every later call adds `-H "X-University: KEY" -H "Authorization: Bearer TOKEN"`.

**A.2 Create an account and staff record**

```bash
curl -X POST API/users/ ... -d '{"email":"new.lecturer@uni.ac.ug","first_name":"Ann","last_name":"Aber","password":"A-strong-pass-1"}'
curl -X POST API/staff/ ... -d '{"user":ID,"staff_number":"S-020","unit":UNIT_ID,"title":"Lecturer"}'
```

Then assign a role in **Roles & people**. A password you set must be changed by the person at first use; omit `password` for a Google-only account.

**A.3 Semesters**

```bash
curl -X POST API/semesters/ ... -d '{"year_label":"2026/2027","number":1,"start_date":"2026-08-03","end_date":"2026-12-18","registration_open":true}'
curl -X POST API/semesters/ID/set-current/ ...
```

**A.4 Courses, curriculum, offerings, fees**

```bash
curl -X POST API/courses/ ...       -d '{"code":"CSC2101","title":"Data Structures","credits":4,"unit":UNIT_ID,"prerequisites":[]}'
curl -X POST API/curriculum/ ...    -d '{"programme":P,"course":C,"year_of_study":2,"semester_number":1,"is_core":true}'
curl -X POST API/offerings/ ...     -d '{"course":C,"semester":S,"lecturer":STAFF_ID,"capacity":200}'
curl -X POST API/fee-structures/ ... -d '{"programme":P,"semester":S,"category":CAT,"amount":"1500000"}'
```

**A.5 Admit an applicant**

```bash
curl -X POST API/applications/ ... -d '{"first_name":"Ann","last_name":"Aber","email":"ann@students.uni.ac.ug","programme":P,"entry_semester":S}'
curl -X POST API/applications/ID/admit/ ... -d '{"note":"Admitted"}'
```

Admission creates the login and student number and then runs the automation rules (invoice, welcome notice).

**A.6 Fee categories and grading**

`POST API/fee-categories/` with `{"name":"Government sponsored","code":"govt"}`. The grading scale is edited at `API/grade-bands/` (needs university-wide settings permission).

**A.7 Delegate a role for a period**

```bash
curl -X POST API/role-assignments/ASSIGNMENT_ID/delegate/ ... -d '{"to_user":USER_ID,"ends_on":"2026-12-10"}'
```

---

## Appendix B: Glossary

| Term | Meaning |
| --- | --- |
| **Approval chain / flow** | The ordered steps that must approve an action |
| **Assignment** | A person holding a role at a unit |
| **Clearance** | Having paid enough of the invoice to register |
| **Delegation** | Handing a role to a colleague for a limited time |
| **Draft / Submitted / Approved** | The three states of marks |
| **Invoice** | What a student owes for a semester |
| **Offering** | A course taught in a given semester |
| **Programme** | A degree a student studies (for example BSc Computer Science) |
| **Role** | A named set of permissions |
| **Scope** | A unit and everything below it |
| **Tenant / University key** | The identifier of your university in the system |
| **Unit** | A box in the university tree (school, department ...) |
