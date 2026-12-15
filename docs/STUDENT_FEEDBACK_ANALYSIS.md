# Analysis of a WhatsApp group chat of graduates, and how the system responds

**Status:** project working paper · **Method:** thematic reading of one **WhatsApp group-chat export** (about 100 messages over three days, December 2026)
**Privacy:** the chat is **anonymised here**. No names, phone numbers, institution name or verbatim quotations are reproduced. Only themes are reported.

## 1. Why this document exists

**Data source disclosed.** One secondary source is a **WhatsApp group-chat export** of graduates of a university (institution withheld), covering about three days and about 100 messages in December 2026, which was made available to the author. It was read as a **thematic, informal source of requirements evidence**. It is anonymised here (no names, numbers, institution or quotations), it is one-sided, and the consent of the group members to use it was not obtained individually; the use is therefore limited to unattributed themes, and it should be replaced or confirmed by interviews with consenting participants.


While developing the system, a conversation from a student group chat of an online university with graduates in several countries was shared as a real-world example
of what goes wrong when a student information process is opaque. It is used here as **requirements evidence** (a small, informal, one-sided data source), not as a finding about any institution.

**Limits of the evidence.** It contains only the students' side. It cannot show why certificates were delayed (there may be a legitimate clearance, printing, accreditation or
shipping reason), and it must not be read as proof of wrongdoing. What it does show reliably is **what the students experienced and what information they lacked**.
That is exactly what a student information system is meant to supply.

## 2. What the conversation shows

| # | Theme | What students experienced (paraphrased) |
| --- | --- | --- |
| T1 | **No visible status** | Graduates had attended the graduation ceremony, yet two weeks later they still had no certificate or transcript and no stated date. |
| T2 | **Unclear obligations** | They believed they had paid every fee they knew of (tuition, equating, registration, graduation) and asked whether anything else was owed. Nobody told them either way. |
| T3 | **Complaints without a channel** | Messages addressed to staff in a chat group were repeated by many people word for word, a sign that there was no ticket, no owner and no reply time. Frustration grew into accusations. |
| T4 | **Delivery for people abroad** | Graduates asked for courier delivery (international couriers) and other convenient options, because the university is online and its graduates live in different countries. |
| T5 | **Recognition and verification worry** | A graduate asked whether anyone had used this degree to enter a master's programme in their home country, i.e. whether the degree would be accepted and verified. |
| T6 | **Trust erosion** | Language such as being "held hostage" and doubting whether the ceremony was real shows how quickly silence turns into distrust. |

## 3. What would have prevented each problem

The common root is **missing information flow**, not missing data. The university almost certainly knew each graduate's status; the graduates could not see it.

| Theme | Remedy | In this system |
| --- | --- | --- |
| T1 | A visible, timed request with every status change recorded and notified | **Built.** Document requests with timeline (submitted, approved, ready/dispatched, completed), notifications at each step |
| T2 | A published list of exactly what must be cleared, with who holds each item | **Built.** Graduation clearance checklist; the fees item is worked out automatically from invoices; the others show the office and a note |
| T2 | A clear financial position | **Built.** PRN receipts and balances on the student's Fees screen; clearance reads the same invoices |
| T3 | Tickets with an owner and a first-reply deadline, and an overdue list the management can see | **Built.** Help desk: `support.response_hours` per university, "Reply overdue" flag, oldest-first office queue |
| T4 | Several delivery options, with tracking | **Built.** Digital copy, collect, courier; the university switches options on or off; courier needs an address and a tracking reference that the graduate sees |
| T5 | Documents that anyone can verify instantly | **Built.** Every issued document has a code and QR; a public page confirms name, programme, classification and date, and shows if it was withdrawn |
| T6 | Proactive communication | **Partly built** (notifications, ticket replies). Cohort announcements are proposed (section 5) |

## 4. Process recommendations for any university (not software)

1. **Publish a graduation timeline** with target days from clearance to document release, and report against it.
2. **Name one owner** for graduate documents and one contact channel. Move complaints out of chat groups into tickets.
3. **Release a digital, verifiable transcript the day a graduate is cleared**, even when printed certificates take longer. This removes most postgraduate-application stress (T5).
4. **Tell graduates in advance** which fees remain and which offices must clear them (T2).
5. **Offer courier delivery with tracking** and say who pays, so the question does not arise (T4).
6. **Answer within a stated time**, even if the answer is "not yet, because ...". Silence costs more than a delay.
7. **Explain recognition**: tell graduates which regulator accredits the programme and how to have the degree attested abroad. This system can supply the verification code, but recognition is decided by the receiving institution.

## 5. Further ideas (proposed, not built)

| Idea | Value | Notes |
| --- | --- | --- |
| **Cohort status board** | "Your cohort: 118 cleared, 14 waiting on Library" gives everyone the same facts and stops rumours | Needs only counts per clearance item; privacy-safe |
| **Announcements** | One official message to a programme or cohort | Replaces copied chat messages |
| **Automatic escalation** | A ticket past its deadline notifies the dean or registrar | Uses the existing overdue flag and approval roles |
| **Signed QR codes** | The QR itself carries a digital signature so a document can be checked offline | Replaces trust in the web page by cryptographic proof |
| **Open standards** | Export documents as W3C Verifiable Credentials or Open Badges so they fit digital wallets | Standards cited from memory: verify before relying on them |
| **Attestation requests** | A request type for apostille or embassy attestation with fee and tracking | Same request model as documents |
| **International payments** | Card or remittance partners in addition to local bank and mobile money | The PRN channel API already allows more partners |
| **Messaging channels** | Notifications by email, SMS or a messaging app | Needs provider accounts and consent |

## 6. How the evidence is used in the project

* It motivates requirements F14 to F22 in [`RESEARCH.md`](RESEARCH.md) section 6.1 and objectives O6 to O8 in [`PROJECT_PROPOSAL.md`](PROJECT_PROPOSAL.md).
* In evaluation, scenario S12 (a graduate who is held by one clearance item) replays theme T2 and checks that the system **names the item**.
* The analysis is reported as **informal, one-sided evidence**. Interviews with graduates and the registry (Appendix A) would be needed before any claim about causes.
* Before any wider use of the chat, check consent and the university's rules; this working paper deliberately keeps only themes.
