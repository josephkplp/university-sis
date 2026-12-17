# Presentation plan (BIT 3204)

Oral presentation and demonstration, Thursday 17 December 2026, 20:00 (Google Meet, per the class page).
The slides are a 17-slide deck with speaker notes on every slide. This page gives the timing, the live demonstration order and likely questions.
The full click-by-click demonstration script, with every login, is in [`DEMO.md`](DEMO.md).

## Timing (about 15 minutes; shrink or stretch to the time you are given)

| Minutes | Slides | What to say |
| --- | --- | --- |
| 0:00–1:30 | 1 to 3 | Who you are; the problem (rigid rules, hidden status, manual payments); aim and objectives |
| 1:30–2:30 | 4 | Nexus International University as the example of the kind of university the system is for (public facts only) |
| 2:30–5:00 | 5 to 8 | Method, architecture (schema per university), what a university configures, security and integrity |
| 5:00–10:00 | 9 to 12 | **Live demonstration** (below) with slides 9 to 12 as the fallback if the demo fails |
| 10:00–12:30 | 13 to 15 | Tests, measured response times, honest limits |
| 12:30–15:00 | 16 to 17 | Conclusion, next steps, questions |

## Live demonstration (5 minutes)

Do this on your own computer before the call, once: start the system as `DEMO.md` explains and sign in to each account in a separate browser window so no logging in happens in front of the panel.

1. **Student on a phone-sized window** (`student@niu.test`): Fees. Generate a PRN for part of the invoice. Use the demonstration button to simulate the bank payment. Show the receipt and balance. Say it is a sandbox.
2. **Student: Documents.** Show the clearance list, request a certificate, read the message that names what is outstanding.
3. **Registrar** (`registrar@niu.test`): open Grading and show the scale and degree classes; open the document desk and approve a request.
4. **Public verification:** open the verify page and check an issued document's code.

If the live system fails, say so calmly and use slides 9 to 12 (they carry real screenshots).

## What to say plainly

* The payment partner is simulated; no live bank or mobile-money provider is connected.
* The usability study with participants has not yet been carried out, so there is no usability score.
* Response times were measured on a local machine with a small data set; they are not hosted free-tier results.
* The group-chat evidence is anonymised, one-sided and used only for themes; no institution is accused.

## Likely questions and short answers

| Question | Answer |
| --- | --- |
| How does it handle trimester universities where students join at any time? | The programme is a map of modules (stage, prerequisites, the trimesters each runs in). Progress comes from approved results, and each student's next courses are proposed from what they have not passed, whatever their intake date. The coordinator submits the modules once. |
| What if a university already has an admission portal? | Keep it. Admissions is a module that can be off, or on with an admission-portal key so the portal reports each applicant here. The same reference updates the same record, and an admitted applicant gets a student number that the portal can read back. |
| Can a university adopt only some parts? | Yes. Seven modules can be switched on or off, with their needs enforced. A part that is off is hidden and its API refuses; nothing is lost. The setup wizard asks which to start with. |
| Where are the Vice Chancellor and Chancellor? | They are ready-made roles (with the two Deputy Vice Chancellors and the University Secretary), editable like any role and usable in approval chains. |
| Why one schema per university? | A missing filter cannot leak another university's data, at moderate cost on one database. Tokens are also bound to one university. |
| How do you stop a person approving their own marks? | The requester cannot decide, one person cannot approve two steps of a request, and the chain is copied into the request when it starts. |
| What if a bank sends the same payment twice? | Reports are idempotent on the partner's own reference, so a repeat returns the first receipt. A PRN is for one exact amount and expires. |
| What was actually tested? | 187 back-end tests with pytest (89% coverage, including tenant isolation), 47 scripted attack checks and dependency audits, 10 front-end tests, lint, migration and type checks, and a scripted run of the whole student life cycle. |
| Why is there no usability score? | The study has not been run yet. It will be run with volunteers under supervision; research question RQ6 stays open until then. |
| Is the public verification page safe? | It returns only name, programme, classification, date and validity, is rate limited, and shows when a document has been withdrawn. |
| Does NIU use this system? | No. NIU is the example of the kind of university it is designed for; only public information about NIU is used. |
| Where did the WhatsApp evidence come from? | A group chat of graduates made available to the author; used only as anonymised themes, without names, numbers or quotations. |

| Did you do a penetration test? | I ran my own scripted attack checks (47, all passed), dependency audits and a code scanner on my own copy. It is not a professional penetration test; that is listed as future work. See `docs/SECURITY_TEST.md`. |
| How does a university with its own payment rules use it? | Payment plans are a university rule: it writes each plan as a line (code, label, deposit percent, parts, days apart) and students choose one on the Fees page. |
| Can the registrar change how certificates look? | Yes. The registrar writes the wording of each document once, with fields for the student's facts, a signatory and footer, and can switch on automatic issue. The wording is frozen into each document when issued. |
