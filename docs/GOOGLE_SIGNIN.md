# Google sign-in and registering people

For a **university's ICT team and administrators**. It explains how people get accounts, and how to turn on
"Sign in with Google" for the university's Google Workspace accounts.

## Who creates which accounts

Nobody can sign up on their own. Accounts are created from the top down:

| Account | Created by | Where |
| --- | --- | --- |
| The university and its **first administrator** | The University SIS platform team (hosted), or the university's ICT team with the setup code (on-premise) | Platform Console › Onboard (hosted); install screen (on-premise) |
| More **administrators** | The platform team | Platform Console › the university › University administrators |
| **Staff** (registrar, bursar, deans, lecturers ...) | The university's administrator | Staff › Enrol staff (login, staff number and role in one step) |
| **Students** | Admissions staff (e.g. the Registrar) | Admissions › New application › Admit |

## Two ways to sign in

* **Temporary password.** The system makes one and shows it once. The person must choose their own password
  the first time they sign in.
* **Sign in with Google.** Only for accounts of the university's **Google Workspace** domain, for example
  `name@niu.ac.ug`. Personal Gmail accounts are refused. The person must still be registered first, with
  that exact Workspace email: Google sign-in never creates accounts.

A university can use either or both. Administrators of the platform always also receive a one-time password,
so they can sign in before Google is set up.

## Turning on Google sign-in

### Step 1: create the OAuth client in Google Cloud (once, by the ICT team)

You need a Google account that can create projects in the university's Google Workspace organisation.

1. Open https://console.cloud.google.com and create a project, e.g. *University SIS*.
2. **APIs & Services › OAuth consent screen** (also shown as *Google Auth Platform › Branding*):
   * User type: **Internal**. This limits sign-in to your Workspace domain at Google's end as well.
   * App name *University SIS*, support email, and your domain (`niu.ac.ug`) as an authorised domain.
3. **APIs & Services › Credentials › Create credentials › OAuth client ID**:
   * Application type: **Web application**.
   * **Authorised JavaScript origins:** the address people use, e.g. `https://sis.niu.ac.ug`
     (for a local test also `http://localhost` and `http://niu.localhost`).
   * No redirect URI is needed: the system uses Google's sign-in button, which returns an ID token.
4. Copy the **Client ID** (it ends in `.apps.googleusercontent.com`). It is not a secret; the client
   secret is not used.

### Step 2: give the client ID to the system

* **On-premise:** in `deploy/onprem/.env` set `GOOGLE_OAUTH_CLIENT_ID=<client ID>`, then `docker compose up -d`.
* **Hosted:** send the client ID to the University SIS team. They set it for your university (or the
  service's shared client is used, with your address added as an authorised origin).

### Step 3: choose Google in the setup wizard

Sign in as the administrator, open **Setup wizard › How people sign in**, choose **Sign in with Google** or
**Both**, and enter the Workspace domain (`niu.ac.ug`). The platform team can also set the domain in the
Platform Console. The sign-in page then shows the **Sign in with Google** button.

### Check it

1. Enrol a test member of staff (Staff › Enrol staff) with their `@niu.ac.ug` email and
   **Sign in with Google**.
2. In a private window open the university's address, **Sign in**, **Sign in with Google**, and choose that
   account. They are signed in with the role you gave them.
3. Try a personal Gmail account: it is refused ("This Google account is not part of the university").

## Registering staff

1. Sign in as an administrator and open **Staff**. Staff are listed by faculty (a tab per faculty);
   the Registrar, the Bursar and others who work for the whole university are listed apart.
2. **Enrol staff**: first and last name, email, the **faculty or unit** they work in, their job title,
   and how they sign in:
   * *Temporary password*, or
   * *Sign in with Google* (the email must be `@` your Workspace domain).
3. Give a **role** and a **position**, e.g. *Lecturer* (member), or *Dean* (position *head*) of a faculty.
   More roles can be added later on **Roles**.
4. The system creates the login and the staff record with the next **staff number** (e.g. `NIU-S-013`),
   and shows the details to hand over: the staff number, the Staff portal address, the email and, for a
   password account, the temporary password (shown only once).

People who need a login but no staff record (for example an external examiner) are added on **People ›
Register a person**. There, **New password** gives a person a fresh temporary password and **Disable**
stops them signing in without deleting their records.

## Registering students

Students are registered by **admitting an application**, so every student has an admission record:

1. Sign in as the Registrar (or anyone with *admissions*) and open **Admissions**.
2. **New application**: name, email, phone, programme and entry term. (Applications can also come from an
   online form or an import through the API, `POST /api/applications/`.)
3. **Admit**, and choose how the student signs in: a temporary password, or Google if the email is in the
   Workspace domain.
4. The system creates the login and the student record, gives the **student number** in the university's
   format (e.g. `2027/BSC-CS/0001`), and the automation rules issue the first invoice and send a welcome
   message. Hand the student their number, the address, their email and the temporary password.
