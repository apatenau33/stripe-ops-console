# Deploying Stripe Ops Console

Everything account-bound (creating repos, signing into hosts, setting
secrets) is on you — here's the exact sequence. This assumes Render for
the backend; a Railway alternative is noted where it differs.

## 1. Push to GitHub

```bash
cd stripe-ops-console
git remote add origin https://github.com/<your-username>/stripe-ops-console.git
git branch -M main
git push -u origin main
```

(The project already has one local commit from scaffolding — create the
empty repo on GitHub first, with no README/license, so this push doesn't
conflict.)

## 2. Backend — Render

1. https://dashboard.render.com → **New** → **Blueprint** → connect the
   `stripe-ops-console` repo. Render reads `backend/render.yaml`
   automatically and provisions a free Postgres database plus a web
   service wired to it via `DATABASE_URL`.
2. Render will prompt for the env vars marked `sync: false` in
   `render.yaml`:
   - `STRIPE_API_KEY`, `STRIPE_WEBHOOK_SECRET` — from your Stripe
     dashboard (skip these if you're only using the "Simulate Payment"
     demo flow, not live Stripe).
   - `ANTHROPIC_API_KEY` — needed for the AI query feature.
   - `CORS_ORIGINS` — leave blank for now; you'll set it after step 3
     once you know the Vercel URL.
3. Deploy. Render gives you a URL like
   `https://stripe-ops-console-api.onrender.com`.
4. Seed the production database once, using Render's **Shell** tab on the
   service:
   ```bash
   python -m app.seed
   ```

### Railway alternative

Same repo works as-is: `backend/Procfile` and `backend/runtime.txt` are
there for Railway's Nixpacks builder. New Project → Deploy from GitHub
repo → set root directory to `backend` → add a Postgres plugin → copy its
connection string into `DATABASE_URL` → set the same env vars as above in
the Railway dashboard.

## 3. Frontend — Vercel

1. https://vercel.com/new → import the same GitHub repo.
2. Set **Root Directory** to `frontend` (Vercel auto-detects the Vite
   preset from there).
3. Add environment variables:
   - `VITE_API_URL` = `https://stripe-ops-console-api.onrender.com`
   - `VITE_WS_URL` = `wss://stripe-ops-console-api.onrender.com`
     (`wss://`, not `ws://` — Render serves over TLS)
4. Deploy. You'll get a URL like
   `https://stripe-ops-console.vercel.app`.

## 4. Close the loop: CORS

Back in Render, set the `CORS_ORIGINS` env var on the backend service to
your Vercel URL from step 3 (e.g.
`https://stripe-ops-console.vercel.app`), then trigger a redeploy. Without
this, the browser will block API requests from the deployed frontend.

## 5. (Optional) Wire up real Stripe webhooks

In the Stripe dashboard: **Developers → Webhooks → Add endpoint**, URL
`https://stripe-ops-console-api.onrender.com/webhooks/stripe`, event
`payment_intent.succeeded`. Copy the signing secret into the
`STRIPE_WEBHOOK_SECRET` env var on Render. Remember PaymentIntents need
`metadata.owner_email` set to attribute them to the right app user (see
the main README).

## Verifying it worked

Visit the Vercel URL, sign in with the seeded demo account
(`demo@example.com` / `demo1234`), click **Simulate Payment**, and confirm
the dashboard updates live. Then try the **Ask your data** box to confirm
`ANTHROPIC_API_KEY` is wired up correctly.
