# Carteira

Personal investment portfolio app, single user, used on the owner's Mac. A Desktop shortcut starts the server and opens it in an app window.

## Stack (do not change without asking the user)
- Backend: Python 3.12, FastAPI, SQLAlchemy 2, Alembic, SQLite (Postgres by changing only the URL). Dependencies with uv.
- Market data: yfinance, no API keys, always behind `MarketDataProvider` (`backend/app/market/`).
- Frontend: React, Vite, TypeScript, Tailwind, Recharts. FastAPI serves the build.

## Commands
- Start everything: `./run.py` (repo root). Fictitious example assets: `./run.py --examples`
- Desktop shortcut: `uv run --with pillow tools/make_mac_app.py` (rebuild after moving the folder)
- Backend tests: `cd backend && uv run pytest`
- New migration: `cd backend && uv run alembic revision --autogenerate -m "description"`
- Frontend: `cd frontend && npm test`, `npm run build` (includes type checking), `npm run dev` (proxies to port 8000)
- Backups: `cd backend && uv run python -m scripts.backup [--restore FILE [--replace]]`

## Non-negotiable rules
- **Code is in English** (identifiers, files, comments, API, database). **The interface stays in Brazilian Portuguese**: every text the user sees, including API error messages (`DomainError`).
- **Money is Decimal, never float.** In the database, use the types in `app/types.py`: SQLite stores them as text, so add up and sort values in Python, not SQL. In the API they travel as strings. In the frontend, use `decimal.js`.
- **The frontend never calls external APIs.** Only the backend does, and only Yahoo. No telemetry, third-party fonts or scripts.
- **Tests never touch the network** (pytest-socket blocks it). Use the fake provider.
- Displayed formats: `R$ 1.234,56` and `US$ 1,234.56`.
- Personal data lives in `data/`, outside git. Never put the user's real values in seeds, tests or docs.
- Schema changes only through Alembic migrations.

## Glossary (Portuguese UI → code)
ativo = asset, carteira = portfolio, aporte = contribution, categoria = category, meta = target (percent), alvo = goal (amount), nota = rating, cotação = quote, câmbio = fx_rate, fluxo = cash_flow, rendimento = gain, variação = change, resgate = withdrawal, cadastro = registration, Visão Geral = overview, Ajustes = settings.

## Currency rules
- Stocks and Crypto: primary value in USD, BRL equivalent as secondary text.
- Renda Fixa BR and Ações Brasileiras: primary value in BRL.
- The R$/US$ toggle changes totals and charts; asset rows keep the native currency highlighted.
- Contributions are typed in BRL; the FX rate used is stored and editable in the review.

## Domain decisions
- `.SA` assets are bought in whole shares (configurable); Stocks and Crypto are fractional.
- Rating 0 = never suggest a contribution. Empty rating = neutral (5).
- Within a category, the split follows the ratings unless the owner sets `Asset.category_target` on every asset (Metas › Dentro de cada categoria, `PUT /api/categories/{id}/asset-targets`, summing 100%). Then money follows each asset's gap, like between categories; 0% or unset gets nothing.
- Targets add up to 100%; saving is blocked until they do.
- Gain discounts `cash_flows` (contributions, registrations, quantity adjustments, withdrawals).
- Per-asset performance (manually valued assets, `RowOut.performance`): invested = `invested_amount` if set, else the registration flows, plus later flows; since = `applied_at` or the first flow. The annual rate only shows with a single application held 30+ days.
- An asset with history is archived, not deleted.
- The asset currency comes from the category and never changes after registration. Tickers are completed (`petr4` → `PETR4.SA`, `btc` → `BTC-USD`).
- A manual value only changes through `POST /api/assets/{id}/values`, which keeps the history; editing the asset does not change it.
- `GET /api/portfolio` only reads the database; `POST /api/quotes/refresh` is what talks to Yahoo. The screen never waits for the network.
- `manual_price` replaces Yahoo while set. An asset with a position and no price is left out of totals, with a warning.
- `cash_flows`: a position change is a flow, a price change is gain. Without price or FX rate, `record_pending` records the entry later. Undo offsets with an opposite flow, never deletes, because older snapshots counted on it.
- Every position change ends in `finish` (`services/assets.py`): completes cash flows, redoes today's snapshot and commits.
- Gain = total − base − flows after the base's `updated_at` (the instant, not the day). "Since start" starts at zero, because every position comes in through a flow.
- The snapshot day follows Brasília time. A background task (`app/scheduler.py`) refreshes hourly while the server runs.
- Contribution engine in `app/domain/` (`allocation`, `score`, `parameters`): pure functions, no database or network. `services/simulation.py` joins it with the portfolio; `services/contributions.py` reviews, confirms and undoes.
- Quantities are always computed on the server. `POST /api/contributions/review` shows what will be saved, and confirmation sends back the same amounts and prices. Confirmation is one transaction, idempotent by `idempotency_key`.
- The contribution flow records what was paid: the gap between the paid and market FX rate shows up as a cost in gain.
- `ManualValue.date` equal to `Contribution.date` links both; that value only goes away by undoing the contribution.
- Fundamentals are valid for 24 h. Yahoo serves some Brazilian statements in dollars without saying so (Petrobras, Vale): only use ratios within the same statement, unless `_same_currency` confirms.
- Engine weights and limits are edited in Settings (table `settings`, key `aporte`).
- Backup: `services/backup.py` exports every table as JSON and restores all or nothing, only on the same migration version. `./run.py` saves one per day in `data/backups/`.
- `public/sw.js` caches only the interface; `/api` is never cached. When changing it, bump the cache name.

## Design
- Apple/iOS style, claro e escuro, sidebar on wide screens. Colors only through the tokens in `frontend/src/design/tokens.css` (`--ui-*`, Tailwind names like `bg-card`, `text-secondary`).
- Touch targets ≥ 44px, AA contrast, visible focus, `prefers-reduced-motion`. Color is never the only signal.

## Status
Phases 1–6 are done (foundation, registrations and targets, Yahoo and portfolio, overview, contribution engine, polish and backup). After that: Mac shortcut, two-column overview and the translation of the code to English.
