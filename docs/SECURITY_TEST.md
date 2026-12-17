# Security testing report

**Author:** Kalibbala Joseph, NIU-2024-JAN-BSCS-004, Nexus International University
**Date run:** 17 December 2026
**Scope:** the author's own installation, run locally in production mode (`DJANGO_DEBUG=0`) and seeded with the Nexus International University example. This is a set of automated black-box checks and standard scanners. **It is not a professional penetration test**, and it was not run against any system the author does not own.

## 1. What was run

| Test | Tool | Result |
| --- | --- | --- |
| Attack checks against the running API | `backend/scripts/security_scan.py` (written for this project) | **47 of 47 passed** |
| Known vulnerabilities in Python libraries | `pip-audit` on `requirements.txt` | No known vulnerabilities |
| Known vulnerabilities in front-end libraries | `npm audit --omit=dev` | 3 found at first (open-redirect advisories in `react-router-dom`, a denial-of-service advisory in `zod`); **fixed by upgrading both; now 0** |
| Insecure code patterns | `bandit` on the back end | Only low-severity items, all accepted (see 3) |
| Production configuration | `manage.py check --deploy` | 5 warnings at first; **fixed** (HSTS, secure cookies, referrer policy, proxy header); 2 remain by design (see 3) |
| Automated tests | `pytest` (pytest-django, pytest-xdist, pytest-cov) | 193 passed, 90% of back-end code covered |

## 2. The attack checks

Run with `python scripts/security_scan.py http://localhost:8000 niu` against the production-mode server. Each check prints PASS or FAIL.

| Area | What was tried | Expected | Result |
| --- | --- | --- | --- |
| Not signed in | 10 endpoints called with no token | Refused | Pass |
| Forged sign-in | Token with an edited payload; `alg=none`; broken signature | Refused (401) | Pass |
| Another university | A valid token from one university used at another | Refused (401) | Pass |
| Another student | Generate a PRN on, drop a course of, or accept an offer made to another student | Not found (404) | Pass |
| Staff routes | A student reading a transcript through the staff route | Refused (403) | Pass |
| Wrong role | Student and lecturer on payment channels, settings, modules, applications, coordination | Refused (403) | Pass |
| Administrator only | Registrar switching modules off | Refused | Pass |
| Mass assignment | Student sends `status`, `programme` or `student_number` through the profile | Ignored | Pass |
| Self-promotion | Granting oneself staff rights or permissions | Impossible | Pass |
| Passwords | Many wrong passwords; unknown versus wrong account; weak new password | Throttled (429); same answer for both; refused | Pass |
| Hostile input | SQL-looking and script-looking text in search, paths and ticket text | No server error, nothing leaked, stored as plain text | Pass |
| Partner keys | Injection in a channel key; unknown key; an admission-portal key used for payments | Refused (403) | Pass |
| Public page | Guessing document codes | Throttled | Pass |
| Browser protection | `X-Content-Type-Options`, `X-Frame-Options`, referrer policy | Present | Pass |
| CORS | A request from an unknown website | Not allowed | Pass |
| Information leaks | Error pages; an unknown host name | No code, settings or paths; not served | Pass |

## 3. Accepted and open items

* **Accepted, low severity (bandit):** a development-only secret key that the server refuses to use when `DJANGO_DEBUG` is not `1`; demonstration passwords in the demo seed; seeded random numbers used only for demo data; one `assert` in the demo seed; one outbound request in a measurement script that the author runs by hand.
* **Left to the hosting setup (deploy check):** redirecting plain HTTP to HTTPS (`DJANGO_SSL_REDIRECT=1`, off by default because the proxy decides it) and HSTS preload. Both depend on how the university hosts the system.
* **Not done:** a professional penetration test by an independent party; load or denial-of-service testing beyond the sign-in and code-guessing throttles; review of the Google sign-in against a live Google Workspace; testing of live bank or mobile-money partners.

## 4. Changes made because of testing

1. `react-router-dom` and `zod` upgraded to versions without known advisories.
2. Production transport settings added in `config/settings.py`: HSTS, secure session and CSRF cookies, trusted proxy header, `same-origin` referrer policy, optional HTTPS redirect.
3. The scan script was kept in the repository so the checks can be repeated after every change.
