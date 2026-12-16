# On-premise: running University SIS on the university's own server

For a **university's ICT team**. The system runs on a server you control, for your university only.
The bundle is in [`deploy/onprem`](../deploy/onprem). For the choice between hosted and on-premise,
see [`DEPLOYMENT_OPTIONS.md`](DEPLOYMENT_OPTIONS.md).

```
  sis.niu.ac.ug ──► Caddy (HTTPS) ─┬─ /api, /static, /health ──► api (Django + gunicorn)
  (or any name/IP   proxy          └─ everything else ─────────► web (React app, nginx)
   of the server)                                                    │
                                     PostgreSQL ◄── backup (nightly copy into ./backups)
```

## What you need

* A Linux server (2 CPUs, 4 GB memory, 40 GB disk is plenty for a few thousand students).
* Docker with the compose plugin.
* Ports 80 and 443 open to your users (campus network, internet, or both).
* A name in your DNS, e.g. `sis.niu.ac.ug`, pointing at the server (an **A record** to its IP).
  You can start with the server's IP and add the name later.

## 1. Install (about 10 minutes)

```bash
git clone <this repository> university-sis
cd university-sis/deploy/onprem
cp .env.example .env
nano .env                      # set DB_PASSWORD and DJANGO_SECRET_KEY (openssl rand -base64 32)
docker compose up -d --build
docker compose logs api | grep -A3 SETUP
```

The last command shows a **one-time setup code**, for example:

```
  FIRST-RUN SETUP
  Open this server's address in a browser and enter the setup code:

      1AC1-2318-3F3E
```

Open the server's address in a browser (`http://<server IP>` at first). The **install screen** asks for:

1. the setup code (it proves you have access to the server, so nobody who finds the address first can take over);
2. your university's name and short name (e.g. *Nexus International University*, *NIU*);
3. the address people will use (e.g. `sis.niu.ac.ug`);
4. the first administrator's name, email and password.

Then sign in as that administrator. The **setup wizard** opens: sign-in method, structure, teaching year,
grading, fees and approvals. See [`DEPLOYMENT_OPTIONS.md`](DEPLOYMENT_OPTIONS.md#the-setup-wizard-each-answer-sets-the-direction-of-the-next-steps)
for how each answer shapes the next steps.

Lost the code? `docker compose exec api python manage.py setup_code` prints a new one. Once the university
exists, the install screen is gone for good.

## 2. Turn on HTTPS

Edit `.env` and choose **one** of these, then `docker compose up -d`:

| Your situation | Settings |
| --- | --- |
| The server is reachable from the internet at `sis.niu.ac.ug` | `SITE_ADDRESS=sis.niu.ac.ug` and `TLS_MODE=auto`: a free Let's Encrypt certificate, renewed automatically. |
| You have your own certificate (e.g. a wildcard for `*.niu.ac.ug`) | Put `fullchain.pem` and `privkey.pem` in `deploy/onprem/certs/`, then `SITE_ADDRESS=sis.niu.ac.ug` and `TLS_MODE=files`. |
| Campus network only, no certificate yet | `SITE_ADDRESS=sis.niu.ac.ug` and `TLS_MODE=internal`. Browsers warn until you install Caddy's root certificate on the university's computers (`docker compose exec proxy cat /data/caddy/pki/authorities/local/root.crt`). |

Set `SERVER_IP` in `.env` too: the setup wizard then shows the exact DNS record to add.

## 3. Backups

The `backup` container writes a full copy of the database to `deploy/onprem/backups/` when it starts and
then every `BACKUP_EVERY_HOURS` (24), keeping `BACKUP_KEEP_DAYS` (14) days.

* **Copy that folder off the server every day** (another server, cloud storage, an external disk).
  A backup on the same disk does not survive the disk.
* Make one now: `docker compose exec backup sh /backup.sh`.
* Restore: `./restore.sh backups/sis_2027-01-15_0200.dump` (asks you to type `RESTORE`; stops the system
  while it runs). Practise a restore on a spare machine once a term.

## 4. Everyday operation

| Task | How |
| --- | --- |
| Upgrade to a new version | `git pull && docker compose up -d --build`. Database changes are applied at start. Take a backup first. |
| See what is happening | `docker compose ps`, `docker compose logs -f api` |
| Health check for monitoring | `https://sis.niu.ac.ug/health/` returns `{"status": "ok", ...}` |
| Restart | `docker compose restart` |
| Stop | `docker compose down` (data stays in the `db-data` volume) |
| Google Workspace sign-in | Create an OAuth **Web** client in Google Cloud Console with `https://sis.niu.ac.ug` as an authorised JavaScript origin, set `GOOGLE_OAUTH_CLIENT_ID` in `.env`, restart, then choose Google in the wizard's sign-in step. |

## 5. Security checklist

* Change `DB_PASSWORD` and `DJANGO_SECRET_KEY`, and keep `.env` readable only by administrators (`chmod 600 .env`).
* Expose only ports 80 and 443. The database port is not published by the bundle; keep it that way.
* Keep the server's operating system and Docker updated.
* Keep the payment sandbox off (it is off in this bundle).
* Review who holds the University Admin role (Roles & people) at the start of each term.

## Running the parts separately

Both images run on their own, e.g. the web app on a separate web server:

* **API:** `docker run -p 8000:8000 -e DEPLOYMENT_MODE=onprem -e DATABASE_URL=postgres://... -e DJANGO_SECRET_KEY=... -e DJANGO_DEBUG=0 -e DJANGO_ALLOWED_HOSTS='*' sis-api`
* **Web app:** `docker run -p 8080:80 -e API_URL=https://sis-api.niu.ac.ug/api -e TENANT_MODE=key -e DEFAULT_UNIVERSITY=<the university's address> sis-web`
  (the API then also needs `ALLOW_TENANT_HEADER=1` and `CORS_ALLOWED_ORIGINS=<web app address>`).
