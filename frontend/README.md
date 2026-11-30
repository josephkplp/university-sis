# Frontend

React 18, TypeScript, MUI, Redux Toolkit Query, Zod. Built with Vite.

```bash
cp .env.example .env
npm install
npm run dev          # http://localhost:5173
npm run typecheck && npm test && npm run build
```

## Structure

| Path | Purpose |
| --- | --- |
| `src/api/api.ts` | The single API layer: base URL, token, `X-University` header, silent refresh, all endpoints. |
| `src/app/` | Redux store and sign-in state. |
| `src/components/` | Layout (phone bottom navigation, desktop side menu), page helpers, toasts. |
| `src/pages/` | One file per screen. |
| `src/lib/` | Permission helpers, Zod schemas, formatting. |
| `src/theme.ts` | Colours and typography (navy and gold, serif headings). |

Menus are built from the permissions returned by `/api/me/`, so people only see what they can use. The server
still checks every request; hiding a menu is only a convenience.
