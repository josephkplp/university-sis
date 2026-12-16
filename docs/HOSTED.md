# Hosted: running University SIS for many universities

For the **University SIS technical team**. You run one installation; each university reaches it at
its own domain. The bundle is in [`deploy/hosted`](../deploy/hosted). For the choice between hosted and
on-premise, see [`DEPLOYMENT_OPTIONS.md`](DEPLOYMENT_OPTIONS.md).

```
            sis.niu.ac.ug ─┐
     sis.other-uni.ac.ug ──┼──► Caddy (HTTPS) ─┬─ /api, /admin, /static, /health ──► api (Django + gunicorn)
 console.universitysis.app ┘   proxy           └─ everything else ─────────────────► web (React app, nginx)
                                                                                         │
                                                       PostgreSQL: public schema + one schema per university
```

The API picks the university from the address: `sis.niu.ac.ug` opens NIU's schema; the platform's own
address (`PLATFORM_DOMAINS`) opens the Platform Console; any other address is refused.

## 1. Try it on one computer (about 5 minutes)

Needs Docker with the compose plugin. Ports 80 and 443 must be free.

```bash
cd deploy/hosted
cp .env.example .env
docker compose up -d --build
docker compose logs -f api        # wait for "Booting worker"
```

| Open | What you see |
| --- | --- |
| http://console.localhost | The University SIS home page: modules, plans, the demo-request form and the universities on the service. |
| http://console.localhost/console | Platform Console. Sign in as `ops@sis.test` / `Platform@12345`. |
| http://niu.localhost | The NIU example university: Student portal and Staff portal (accounts in [`DEMO.md`](DEMO.md), password `Demo@12345`). |
| http://demo.localhost | The Demo University. |

`*.localhost` addresses reach your own computer in Chrome, Edge and Firefox without any set-up.

## 2. Put it on a server

1. **A server** with a public IP, Docker, and ports 80 and 443 open. Two CPUs and 4 GB of memory are enough
   for a few universities.
2. **Two DNS names you own** pointing at the server:
   * the console, e.g. `console.universitysis.app`;
   * a name universities will point *their* domains at, e.g. `edge.universitysis.app`.
3. **Edit `.env`**:

   ```ini
   DB_PASSWORD=<openssl rand -base64 32>
   DJANGO_SECRET_KEY=<openssl rand -base64 48>
   PLATFORM_DOMAINS=console.universitysis.app
   PLATFORM_ADMIN_EMAIL=you@universitysis.app
   PLATFORM_ADMIN_PASSWORD=<a strong password>
   PLATFORM_CNAME_TARGET=edge.universitysis.app
   SITE_ADDRESS=https://
   TLS_MODE=on-demand
   SEED_EXAMPLES=
   PAYMENTS_SANDBOX=
   ```

   `TLS_MODE=on-demand` makes Caddy obtain a free Let's Encrypt certificate the first time each
   university's address is visited. Before asking, it checks with the API that the address belongs to a
   university, so strangers cannot make it request certificates for other names.
4. `docker compose up -d --build`, then open the console address.

`PLATFORM_ADMIN_*` creates the first operator at every start (and resets that operator's password to the
value in `.env`). Add more operators with
`docker compose exec api python manage.py create_operator --email ... --password ...`.

## 3. Onboard a university (example: NIU)

1. In the console, **Onboard**: name *Nexus International University*, short name *NIU*, address
   `sis.niu.ac.ug`, the first administrator's email, and (optionally) the Google Workspace domain `niu.ac.ug`.
2. The console shows a **one-time password** for the administrator and the **DNS record** for NIU's ICT team:

   | Type | Name | Value |
   | --- | --- | --- |
   | CNAME | sis.niu.ac.ug | edge.universitysis.app |

3. When NIU has added it, **Manage › Check DNS** reports *Points here*. The first visit to
   `https://sis.niu.ac.ug` obtains its certificate.
4. NIU's administrator signs in, chooses a new password, and the **setup wizard** opens. The console's
   university list shows their progress (*3 of 7 steps*).

**Pause** a university (unpaid account, security incident) from its page: its address then answers with a
notice and nobody can sign in. **Resume** restores it unchanged.

## 4. Operating the service

| Task | How |
| --- | --- |
| Upgrade | `git pull && docker compose up -d --build`. Database changes for every university are applied at start. |
| Logs | `docker compose logs -f api` (requests and errors), `docker compose logs -f proxy` (certificates). |
| Health | `https://<console>/health/` returns the mode and `APP_VERSION`; the console's overview shows the database state. |
| Backups | Back up the `db-data` volume daily, e.g. `docker compose exec -T db pg_dump -U sis -Fc sis > sis.dump`, and keep copies off the server. The on-premise bundle's [`backup.sh`](../deploy/onprem/backup.sh) shows a ready-made schedule. |
| Django admin | `https://<console>/admin/` with an operator account. |
| Google sign-in | Set `GOOGLE_OAUTH_CLIENT_ID` (one OAuth client for the service), or set a client ID per university in the admin. Each university's address must be an authorised JavaScript origin of that client. |

## 5. Running the parts separately

The two images do not need each other's containers:

* **API alone:** `docker run -p 8000:8000 -e DATABASE_URL=postgres://... -e DJANGO_SECRET_KEY=... -e DJANGO_DEBUG=0 -e PLATFORM_DOMAINS=api.example.com sis-api`
* **Web app alone** (e.g. on a CDN or another host): `docker run -p 8080:80 -e API_URL=https://api.example.com/api -e TENANT_MODE=key sis-web`.
  With `TENANT_MODE=key` the sign-in screen asks for the university key, and the API needs
  `ALLOW_TENANT_HEADER=1` and `CORS_ALLOWED_ORIGINS=<web app address>`. This is how the free demo runs (see [`DEPLOYMENT.md`](DEPLOYMENT.md)).

## Environment variables (API)

| Variable | Meaning |
| --- | --- |
| `DEPLOYMENT_MODE` | `hosted` (this bundle) or `onprem`. |
| `PLATFORM_DOMAINS` | Comma-separated addresses of the Platform Console. |
| `PLATFORM_CNAME_TARGET` | The name universities point their domain at; shown as the DNS record and used by the DNS check. |
| `PLATFORM_PUBLIC_IPS` | The server's public IPs, for an A record instead of a CNAME, and for the DNS check. |
| `PLATFORM_ADMIN_EMAIL`, `PLATFORM_ADMIN_PASSWORD` | First console operator, created at start. |
| `SEED_EXAMPLES` | Example universities, e.g. `niu:niu.localhost demo:demo.localhost`. Empty in production. |
| `DJANGO_SECRET_KEY`, `DB_*` or `DATABASE_URL` | Secret key and database. |
| `ALLOW_TENANT_HEADER` | `1` only when the web app is on another address and sends the university key (see above). |
| `GOOGLE_OAUTH_CLIENT_ID` | Default Google OAuth client. |
| `WEB_CONCURRENCY` | gunicorn workers (default 2). |
| `APP_VERSION` | Shown in the console and `/health/`. |
