# Stripe Ops Console

A multi-tenant billing dashboard: FastAPI + SQLAlchemy backend, JWT auth,
Stripe-webhook-driven real-time updates over WebSockets, and an AI-powered
natural-language query feature, with a React (Vite) frontend.

This is a "v2" of a simpler Stripe → Google Sheets sync project, rebuilt as a
proper full-stack app to demonstrate a wider slice of backend engineering:
schema design, auth, event-driven updates, and safe LLM tool-use.

## Architecture

```
Stripe  ──webhook──▶  FastAPI  ──▶  SQLite/Postgres
                         │  ▲
                         │  └── /demo/simulate-payment (fakes a webhook event)
                         │
                         ├── WebSocket ──▶  React dashboard (live updates)
                         └── /query/ask ──▶  Claude (NL question → validated SQL → result)
```

- **Backend**: `backend/` — FastAPI, SQLAlchemy, JWT auth (`python-jose` +
  `passlib`), SQLite by default (swap in Postgres via `DATABASE_URL`).
- **Frontend**: `frontend/` — React + Vite, no UI framework dependency,
  plain CSS matching the original dashboard's look.

## Why these design choices

**Auth.** Email/password with bcrypt hashing and JWT bearer tokens. Every
payments/stats/query endpoint requires a valid token and is scoped to
`current_user.id` — one user can never see another's data.

**Multi-tenant webhook attribution.** A single Stripe account can serve
multiple app users in this demo. Incoming `payment_intent.succeeded` events
carry `metadata.owner_email`, which the webhook handler uses to find the
right `User` row and attach the payment to them (see
`backend/app/routers/webhooks.py` for the full reasoning — the alternative,
production-grade approach would be Stripe Connect with per-account
attribution).

**Real-time without polling.** The old project polled Stripe on an hourly
cron. This one reacts to Stripe webhooks immediately and pushes the new
payment to the browser over a WebSocket
(`backend/app/ws_manager.py` + `/ws/payments`). A `POST
/demo/simulate-payment` endpoint fires the exact same broadcast path with
fake data, so the live-update behavior is demoable without a real Stripe
account or webhook forwarding — click "Simulate Payment" in the UI and
watch the dashboard update instantly.

**AI natural-language query — safety design.** `POST /query/ask` takes a
plain-English question, asks Claude to translate it into a single SQL
`SELECT`, and then — critically — never trusts that output directly. Every
generated query passes through `backend/app/sql_guard.py`, which enforces:
single statement only, `SELECT`-only (regex-blocks any DML/DDL keyword),
must query the `payments` table exclusively, must include the literal
`:user_id` bind placeholder (so tenant scoping can't be bypassed by the
model), and gets a `LIMIT` enforced if the model didn't add one. The query
is then executed as a parameterized statement with `user_id` bound to the
authenticated caller — never string-interpolated. The generated SQL is
also returned to the frontend and shown in a collapsible panel, so the
query is auditable rather than a black box.

## Running locally

### Backend

```bash
cd backend
python -m venv venv
source venv/bin/activate   # venv\Scripts\activate on Windows
pip install -r requirements.txt
cp .env.example .env       # edit as needed; SQLite works with zero changes
python -m app.seed         # creates demo@example.com / demo1234 with fake payments
uvicorn app.main:app --reload
```

API docs (Swagger UI) are then at http://127.0.0.1:8000/docs.

The AI query feature (`/query/ask`) needs `ANTHROPIC_API_KEY` set in `.env`
to work; everything else runs without it.

### Frontend

```bash
cd frontend
npm install
cp .env.example .env
npm run dev
```

Visit http://localhost:5173 and sign in with the seeded demo account
(pre-filled on the login form).

### Trying the real-time + AI features

1. Sign in, then click **Simulate Payment** — a new row appears in the
   table and the stat cards update instantly, no refresh, via the
   WebSocket.
2. Use the **Ask your data** box (try one of the example chips) to see a
   plain-English question turned into a validated SQL query and its
   result, with the generated SQL visible underneath.

### Wiring up a real Stripe account (optional)

1. Set `STRIPE_API_KEY` in `backend/.env`.
2. Create a webhook endpoint in the Stripe dashboard (or use `stripe
   listen --forward-to localhost:8000/webhooks/stripe` for local testing)
   pointed at `/webhooks/stripe`, and set `STRIPE_WEBHOOK_SECRET`.
3. When creating PaymentIntents, include
   `metadata={"owner_email": "<the app user's email>"}` so the webhook
   handler can attribute the payment to the right account.

## Tests

```bash
cd backend
source venv/bin/activate
pytest
```

Covers the full register/login/me auth flow, per-user data isolation, and
the SQL-guard validator (accepts safe scoped `SELECT`s, rejects mutations,
multi-statement injection, wrong-table access, and missing tenant
scoping).

## Deployment notes

- **Backend**: any host that runs an ASGI app works (Render, Railway,
  Fly.io). Swap `DATABASE_URL` to a managed Postgres instance and run
  behind HTTPS (needed for `wss://` WebSockets in production).
- **Frontend**: deploy to Vercel/Netlify like the original dashboard;
  set `VITE_API_URL`/`VITE_WS_URL` to the deployed backend's URL (`wss://`
  for the WebSocket URL once the backend is behind TLS).

## Possible next steps

- Alembic migrations instead of `create_all` on startup.
- Stripe Connect for real multi-account attribution instead of metadata.
- Rate-limit `/query/ask` (LLM calls cost money and are the most
  expensive endpoint per request).
- Move the AI query's SQL execution to a read-only DB role for
  defense-in-depth beyond the application-level guard.
