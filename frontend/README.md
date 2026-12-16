# Frontend

React 18, TypeScript, MUI, Redux Toolkit Query, Zod. Built with Vite.

```bash
cp .env.example .env
npm install
npm run dev          # http://localhost:5173
npm run typecheck && npm test && npm run build
```

**Docker:** `docker build -t sis-web .` gives an nginx image serving the built app. It reads its settings
when the container starts, so one image serves every university and both deployment modes:

| Variable | Default | Meaning |
| --- | --- | --- |
| `API_URL` | `/api` | Where the API is (same address behind a reverse proxy, or a full URL). |
| `TENANT_MODE` | `domain` | `domain`: the web address picks the university. `key`: the sign-in screen asks for a university key. |
| `DEFAULT_UNIVERSITY` | | Key filled in on the sign-in screen (`key` mode). |
| `GOOGLE_CLIENT_ID` | | Fallback Google client; normally the API tells the app per university. |
| `PAYMENTS_SANDBOX` | `0` | `1` shows the demo-only "simulate bank payment" button. |

The values are written to `config.js` at start-up (`docker/40-sis-config.sh`) and read by `src/lib/config.ts`;
without Docker the `VITE_*` values from `.env` are used.

## Three faces of one app

`App.tsx` first asks the API what the current address is (`GET /api/site/`) and shows one of:

* a **university**: sign-in, then the system; a new university's administrator is sent to the **setup wizard** (`pages/SetupPage.tsx`);
* the **Platform Console** for the University SIS team (`pages/console/`);
* the **install screen** of a new on-premise installation (`pages/InstallPage.tsx`).

## Structure

| Path | Purpose |
| --- | --- |
| `src/api/api.ts` | The single API layer: base URL, token, `X-University` header, silent refresh, all endpoints. |
| `src/app/` | Redux store and sign-in state. |
| `src/components/` | Layout (phone bottom navigation, desktop side menu), page helpers, toasts. |
| `src/pages/` | One file per screen. |
| `src/lib/` | Permission helpers, Zod schemas, formatting, runtime config, setup-wizard rules. |
| `src/theme.ts` | Colours and typography (navy and gold, serif headings). |

Menus are built from the permissions returned by `/api/me/`, so people only see what they can use. The server
still checks every request; hiding a menu is only a convenience.
