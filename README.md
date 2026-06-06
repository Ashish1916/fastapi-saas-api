# linkvault

A multi-tenant **bookmarks SaaS API** built with FastAPI: token authentication,
strict per-user data isolation, subscription tiers enforced by **Stripe**, and the
production scaffolding (tests, Docker, CI) you'd ship a real backend with.

It's small on purpose — the resource (bookmarks) is incidental. The point is the
backend engineering around it: secure auth, tenant isolation, a payments
integration with a webhook as the source of truth, and a fully tested, containerized
service.

## Features

- **JWT authentication.** Register and log in (OAuth2 password flow); passwords hashed
  with bcrypt; protected routes require a bearer token.
- **Per-user tenant isolation.** Every bookmark is scoped to its owner; one user can
  never read or delete another's data (cross-tenant access returns `404`, not `403`,
  so row existence isn't leaked).
- **Subscription tiers via Stripe.** Free accounts are capped at N bookmarks; a Stripe
  Checkout flow upgrades to Pro. A signed **webhook** is the source of truth for plan
  state (upgrade on `checkout.session.completed`, downgrade on
  `customer.subscription.deleted`).
- **Tested & CI'd.** Auth, isolation, tier limits, and the full billing flow are
  covered by tests (Stripe mocked, in-memory DB) — and CI also builds the Docker image.
- **Containerized.** `Dockerfile` + `docker-compose.yml` (API + Postgres) for a
  one-command production-like run.

## Quickstart

```bash
uv sync                      # install (uv + Python 3.12)
uv run linkvault             # serve at http://127.0.0.1:8000  (docs at /docs)
```

Try it (SQLite is the default — no setup):

```bash
# register + log in
curl -s localhost:8000/auth/register -H 'content-type: application/json' \
  -d '{"email":"me@example.com","password":"password123"}'
TOKEN=$(curl -s localhost:8000/auth/login \
  -d 'username=me@example.com&password=password123' | jq -r .access_token)

# create + list bookmarks (scoped to you)
curl -s localhost:8000/bookmarks -H "authorization: Bearer $TOKEN" \
  -H 'content-type: application/json' -d '{"url":"https://anthropic.com","title":"Anthropic"}'
curl -s localhost:8000/bookmarks -H "authorization: Bearer $TOKEN"
```

Run with Postgres instead of SQLite:

```bash
docker compose up --build      # API on :8000, Postgres on :5432
```

## API

| Method | Path | Auth | Purpose |
|--------|------|------|---------|
| POST | `/auth/register` | — | create an account (starts on the free plan) |
| POST | `/auth/login` | — | exchange email + password for a JWT |
| GET  | `/auth/me` | ✅ | current user + plan |
| GET  | `/bookmarks` | ✅ | list *your* bookmarks |
| POST | `/bookmarks` | ✅ | create a bookmark (free tier capped; `402` when exceeded) |
| DELETE | `/bookmarks/{id}` | ✅ | delete your bookmark (`404` for others') |
| POST | `/billing/checkout` | ✅ | create a Stripe Checkout session to upgrade to Pro |
| POST | `/billing/webhook` | Stripe sig | apply subscription state changes |
| GET  | `/health` | — | liveness |

## Design decisions

- **Tenant isolation in the query layer.** `user_id` is on the bookmark row and every
  query filters by the authenticated user — the same pattern that keeps real
  multi-tenant SaaS data separated. Cross-tenant reads/deletes return `404`.
- **Webhook is the source of truth for billing.** The client never sets its own plan;
  Stripe tells the server when a subscription starts or ends, and the server updates
  `User.plan`. The webhook signature is verified before any state change.
- **`402 Payment Required` for the tier limit.** The HTTP status communicates exactly
  why the write was refused.
- **Schemas separate from tables.** Pydantic request/response models are decoupled from
  the SQLModel tables, so the hashed password can never be serialized to a client.
- **SQLite for dev/CI, Postgres for prod.** Same code, swapped by `DATABASE_URL`; tests
  run on an isolated in-memory DB with no network.

## Project layout

```
src/linkvault/
  config.py      # env-driven settings (pydantic-settings)
  db.py          # engine + session dependency
  models.py      # SQLModel tables (User, Bookmark)
  schemas.py     # request/response models
  security.py    # bcrypt hashing + JWT
  deps.py        # get_current_user, session dependencies
  auth.py        # /auth register, login, me
  bookmarks.py   # tenant-isolated CRUD + free-tier limit
  billing.py     # Stripe checkout + webhook
  main.py        # app assembly
tests/           # auth, isolation, tier limits, billing (Stripe mocked)
Dockerfile · docker-compose.yml · .github/workflows/ci.yml
```

## Tech stack

Python 3.12 · uv · FastAPI · SQLModel (SQLAlchemy) · Pydantic · PyJWT · bcrypt ·
Stripe · Postgres / SQLite · Docker · pytest · ruff · GitHub Actions
