# Choosing how to run University SIS: hosted or on-premise

University SIS can run in two ways. Both use **the same code and the same two Docker images**
(`sis-api` for the backend, `sis-web` for the web app). The difference is who owns the server and how
many universities share it. A university chooses once, at the start, and can move later (see the end of
this page).

| | **Hosted** | **On-premise** |
| --- | --- | --- |
| Who runs the servers | The University SIS team | The university's ICT department |
| Universities per installation | Many, each in its own database schema | One |
| The university's web address | Its own, e.g. `sis.niu.ac.ug`, pointed at the hosted service with one DNS record | Its own, pointed at its own server |
| How the university is created | The University SIS team onboards it in the **Platform Console** | The ICT team opens the new server and fills in the **install screen** |
| Backups, upgrades, certificates | The University SIS team | The ICT team, with the scripts provided |
| Where the data lives | On the hosted service's servers | On the university's own server |
| Setup after that | The university's administrator answers the **setup wizard** | Same wizard |
| Guide | [`HOSTED.md`](HOSTED.md) | [`ON_PREMISE.md`](ON_PREMISE.md) |

## Which one to choose

Choose **hosted** when the university:

* has a small ICT team, or wants to spend it on teaching and support rather than servers;
* wants to start quickly: onboarding takes minutes and the university only adds one DNS record;
* is content for its data to be kept by the service provider under an agreement.

Choose **on-premise** when the university:

* must keep student records on its own premises, by policy or regulation;
* already runs servers, backups and monitoring;
* has unreliable internet and wants the system to keep working on the campus network.

## What happens in each case

```mermaid
flowchart TD
    D{How will you run it?}
    D -- Hosted --> H1[University SIS team onboards the university<br/>in the Platform Console]
    H1 --> H2[University ICT adds one DNS record<br/>sis.niu.ac.ug → the hosted service]
    D -- On-premise --> P1[ICT team starts the on-premise bundle<br/>docker compose up]
    P1 --> P2[ICT team opens the server and enters the setup code<br/>from the server log: install screen]
    H2 --> W[University administrator signs in:<br/>the setup wizard opens]
    P2 --> W
    W --> W1[Sign-in: password or Google Workspace]
    W1 --> W2[Structure: faculties, schools, departments]
    W2 --> W3[Teaching year, grading, fees]
    W3 --> W4[Approvals: the chain follows the structure chosen above]
    W4 --> R[The system enforces the university's own rules]
```

### The setup wizard: each answer sets the direction of the next steps

The wizard is the same in both modes. It asks a few questions, one step at a time, and configures the
system with the answers. Later steps depend on earlier ones:

| If the administrator answers... | ...the wizard then |
| --- | --- |
| "We run it on our own server" (on-premise) | asks for the web address and shows the DNS **A record** for the server |
| "Hosted" | shows the address(es) the platform team set up and the **CNAME record** to add, with a button to check it |
| Sign-in with **Google Workspace** | asks for the Workspace domain (e.g. `niu.ac.ug`) |
| Structure **with departments** | makes the **Head of Department** the first approver of results |
| Structure with **faculties only** | makes the **Dean** the first approver of results |
| Students **must clear fees** before registering | asks what percentage of the invoice must be paid |
| The university **already has a structure** | skips the structure step and says why |

Every answer can be changed later on the ordinary set-up screens (Structure, University rules, Grading,
Approval chains). The wizard adds no rules of its own: it calls the same services those screens use.

## Example: Nexus International University

The demonstration uses an example modelled on **public information** about Nexus International
University, Kampala (`niu.ac.ug`). It does not claim that NIU uses or has endorsed this system.

* NIU already has its domain and subdomains (`apply.niu.ac.ug`, `corporate.niu.ac.ug`), and its staff
  email runs on Google. The SIS would be one more subdomain, `sis.niu.ac.ug`, and Google Workspace sign-in fits.
* NIU's website names five faculties and three terms a year (January, May, September). In the wizard that
  is "Faculties only" with five names, and "Trimesters".
* Because the structure has no departments, the wizard makes the Dean the first approver of results,
  then the Registrar.

**Hosted:** the University SIS team onboards NIU at `sis.niu.ac.ug`; NIU's ICT team adds
`sis.niu.ac.ug CNAME <the hosted service's name>`; NIU's administrator signs in and answers the wizard.

**On-premise:** NIU's ICT team runs `docker compose up -d` on a campus server, enters the setup code,
names the university, and answers the same wizard.

## Moving later

The university's data is one PostgreSQL schema. To move from hosted to on-premise, the University SIS
team exports that schema (`pg_dump --schema=niu`) and the university restores it into its own
installation; the reverse works the same way. The domain stays the same; only its DNS record changes.
This is a planned procedure, not an automated feature (see [Honest limits](../README.md#honest-limits)).
