# Lynch Screener 📈

A full-stack stock screener built around Peter Lynch's rule of thumb: **buy companies whose earnings growth rate is higher than their P/E ratio** (PEG < 1).

Search any US ticker to see its 1-year net income growth, P/E, PEG and a pass/fail Lynch verdict. Log in to save favorites (stored in DynamoDB with their industry), filter them by industry using a Global Secondary Index, and open an in-depth page with a price chart, analyst targets, upcoming earnings, peers and news.

![Favorites page](docs/screenshots/4_favs.png)

---

## Features

| Requirement | Where it lives |
|---|---|
| Query a stock by ticker | `SearchPage.jsx` → `GET /api/stocks/:symbol` |
| Growth rate from 2 years of net income | `backend/app/services/metrics.py` → `growth_rate()` |
| P/E ratio | yfinance `trailingPE`, falls back to price ÷ EPS |
| P/E vs growth (PEG, Growth ÷ P/E, Lynch verdict) | `metrics.py` → `peg_ratio()`, `growth_to_pe()`, `passes_lynch()` |
| Pop-up error for unknown tickers | `ErrorModal.jsx` (accessible `alertdialog`, closes with OK/Esc) |
| Favorite a stock (stored in DB) | `POST /api/favorites` → DynamoDB `Favorites` table |
| Favorites shown with live metrics | `FavoritesPage.jsx` → `GET /api/favorites` |
| Industry stored with each favorite + GSI | `UserIndustryIndex` and `IndustryIndex` GSIs |
| Filter favorites by industry | `GET /api/favorites?industry=…` (a GSI **Query**, not a Scan) |
| Login + routing | JWT auth, React Router: `/login`, `/`, `/favorites`, `/stock/:symbol` |
| Per-user favorites | Favorites partition key is `user_id` |
| Extras | Analyst price targets, next earnings date, peers, 1-yr price chart, key stats |
| News for selected ticker | `GET /api/stocks/:symbol/news` → `NewsList.jsx` |
| Offline demo mode | `USE_MOCK_DATA=true` serves sample data if Yahoo is down or rate-limiting |

## The math

**1-year growth rate** (from the annual income statement, last two fiscal years):

```
Growth Rate = [(Ending Net Income − Beginning Net Income) / |Beginning Net Income|] × 100
```

We divide by the *absolute* beginning value so a company going from a −$100M loss to a +$50M profit shows **+150%** instead of a misleading negative number. If the beginning value is 0 or missing, growth is shown as "—".

**P/E** = price ÷ trailing 12-month EPS. Negative or missing earnings → no P/E.

**Lynch check.** Lynch wanted the growth rate to be higher than the P/E. We show it two ways:

- **PEG** = P/E ÷ growth → good when **below 1**
- **Growth ÷ P/E** → good when **above 1**

A stock "passes" when growth rate > P/E. (Note: the assignment wording says "peg > 1"; that's true for growth ÷ P/E, and the classic PEG is the inverse, so we display both to avoid confusion.)

## Tech stack

- **Frontend:** React 19, Vite, React Router 7, plain CSS (no UI library), Vitest + React Testing Library
- **Backend:** Python 3.12, Flask 3, yfinance, PyJWT, boto3, pytest + moto
- **Database:** Amazon DynamoDB (DynamoDB Local in Docker for development)
- **CI:** GitHub Actions runs lint, tests and build on every push

Why yfinance? It's free with no API key, and unlike Alpha Vantage's free tier (25 requests/day) it won't run out during a demo. The backend caches responses for 5 minutes so we stay friendly to Yahoo.

## Architecture

```
React (Vite :5173) ──/api──► Flask API (:5000) ──► yfinance ──► Yahoo Finance
       │                         │
  JWT in localStorage            └──► DynamoDB (Local :8000 or AWS)
```

```
stock-screener/
├── backend/
│   ├── app/
│   │   ├── __init__.py          # app factory + error handlers
│   │   ├── auth.py              # JWT create/verify, @require_auth
│   │   ├── config.py            # env-driven settings
│   │   ├── routes/              # auth, stocks, favorites blueprints
│   │   └── services/
│   │       ├── metrics.py       # pure math (growth, P/E, PEG, Lynch)
│   │       ├── stock_service.py # yfinance wrapper + cache
│   │       ├── repository.py    # DynamoDB tables, GSIs, queries
│   │       └── mock_data.py     # offline demo data
│   ├── scripts/create_tables.py
│   ├── tests/                   # pytest (54 tests)
│   └── run.py
├── frontend/
│   └── src/
│       ├── api/client.js        # fetch wrapper (adds JWT, handles 401)
│       ├── context/AuthContext.jsx
│       ├── hooks/useFavoriteSymbols.js
│       ├── components/          # ErrorModal, MetricsGrid, StockCard, PriceChart, NewsList, NavBar…
│       ├── pages/               # Login, Search, Favorites, StockDetail
│       └── test/                # Vitest (17 tests)
├── docker-compose.yml           # DynamoDB Local (+ optional API)
└── .github/workflows/ci.yml
```

## DynamoDB design

**`StockApp_Users`**: PK `username`. Stores a salted password hash (Werkzeug/scrypt), never the password.

**`StockApp_Favorites`**

| Key | Attribute | Why |
|---|---|---|
| Partition key | `user_id` | Every user's favorites live together, so "my favorites" is one Query |
| Sort key | `symbol` | A user can't favorite the same stock twice; delete by key |
| GSI `UserIndustryIndex` | PK `user_id`, SK `industry` | "My favorites in Semiconductors" is a single Query |
| GSI `IndustryIndex` | PK `industry`, SK `symbol` | "What has anyone favorited in Auto Manufacturers" (community view) |

Other attributes: `name`, `sector`, `added_at`. The industry comes from Yahoo's company profile and is looked up **on the server** when you favorite, so the client can't store a fake industry or favorite a ticker that doesn't exist.

Live prices and metrics are **not** stored; they're fetched fresh (with a 5-minute cache) so favorites never show stale numbers.

## Getting started

### Prerequisites
- Python 3.11+
- Node 20+
- Docker Desktop (for DynamoDB Local)

### 1. Start DynamoDB Local
```bash
docker compose up -d dynamodb
```

### 2. Backend
```bash
cd backend
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
cp .env.example .env             # then set JWT_SECRET to a long random string
python -m scripts.create_tables  # creates both tables + GSIs (safe to rerun)
python run.py                    # http://localhost:5000
```

Generate a secret with `python -c "import secrets; print(secrets.token_hex(32))"`.

### 3. Frontend
```bash
cd frontend
npm install
npm run dev                      # http://localhost:5173
```

Vite proxies `/api` to Flask, so there's no CORS setup needed in development. Open http://localhost:5173, sign up, and search for a ticker.

### Demo mode (no internet / Yahoo blocked)
Set `USE_MOCK_DATA=true` in `backend/.env` and restart Flask. AAPL, NVDA, TSLA, F, NKE, PFE and MSFT return sample data; anything else triggers the "ticker not found" pop-up. **Turn this off for real data.**

### Using real AWS instead of DynamoDB Local
Remove `DYNAMODB_ENDPOINT` from `.env`, configure credentials (`aws configure` or env vars) and set `AWS_REGION`. Run `python -m scripts.create_tables` once. The IAM user needs `dynamodb:CreateTable`, `DescribeTable`, `ListTables`, `PutItem`, `GetItem`, `DeleteItem` and `Query`.

## Running tests

```bash
# Backend: 54 tests, ~89% coverage. No network or AWS needed (yfinance is faked, DynamoDB is mocked with moto)
cd backend && pytest --cov=app

# Frontend: 17 tests (Vitest + React Testing Library, fetch is mocked)
cd frontend && npm test
```

What's covered:
- **Metrics:** growth (positive, negative, loss→profit, zero/missing), P/E with bad EPS, PEG, Lynch verdict
- **Stock service:** ticker validation, income statement parsing, not-found vs network errors, caching, both yfinance news formats
- **Repository:** user creation/duplicates, per-user isolation, GSI industry filter, cross-user industry index
- **API:** register/login/JWT rejection, 404 for unknown tickers, favorites add/list/filter/delete, users can't see each other's favorites
- **UI:** search shows metrics, **error pop-up on unknown ticker**, favoriting, industry filter, protected routes, login/logout

## API reference

All routes except `/api/health` and `/api/auth/*` need `Authorization: Bearer <token>`.

| Method | Route | Description |
|---|---|---|
| POST | `/api/auth/register` | `{username, password}` → `{token, username}` (201) |
| POST | `/api/auth/login` | `{username, password}` → `{token, username}` |
| GET | `/api/auth/me` | Current user |
| GET | `/api/stocks/:symbol` | Summary + metrics. **404** if not found, **400** if malformed |
| GET | `/api/stocks/:symbol/detail` | Summary + analyst targets, earnings date, peers, price history |
| GET | `/api/stocks/:symbol/news` | Up to 10 recent articles |
| GET | `/api/favorites?industry=X` | Your favorites with live metrics, plus your industry list |
| GET | `/api/favorites/symbols` | Just your favorited symbols (cheap) |
| POST | `/api/favorites` | `{symbol}`: industry is looked up server-side |
| DELETE | `/api/favorites/:symbol` | Remove (204, or 404 if not a favorite) |

Example response for `GET /api/stocks/NVDA`:
```json
{
  "symbol": "NVDA", "name": "NVIDIA Corporation", "price": 176.0,
  "industry": "Semiconductors", "sector": "Technology",
  "pe_ratio": 48.5, "growth_rate": 140.0, "peg_ratio": 0.35,
  "growth_to_pe": 2.89, "lynch_pass": true,
  "net_income_beginning": 30000000000.0, "net_income_ending": 72000000000.0
}
```

## Deploying to production

1. **Database:** create the tables in AWS with `python -m scripts.create_tables` (no `DYNAMODB_ENDPOINT`).
2. **API:** `backend/Dockerfile` runs gunicorn. Deploy to Render, Railway, Elastic Beanstalk or ECS. Set `JWT_SECRET`, `AWS_REGION`, AWS credentials (or an IAM role) and `CORS_ORIGINS=https://your-frontend-domain`.
3. **Frontend:** `npm run build` with `VITE_API_URL=https://your-api-domain/api`, then host `dist/` on Netlify, Vercel, S3 + CloudFront or Amplify. Configure SPA fallback (all routes → `index.html`).

Production checklist: strong `JWT_SECRET`, HTTPS only, `CORS_ORIGINS` locked to your domain, no `USE_MOCK_DATA`.

## Known limitations

- yfinance is an unofficial Yahoo scraper. Yahoo can rate-limit or change its format; the service handles errors gracefully and demo mode is the fallback.
- Growth uses only the last two **annual** reports, as the assignment specifies. A multi-year CAGR would be steadier.
- Companies with negative earnings have no P/E, so they show "Not enough data" instead of a verdict.
- The JWT lives in localStorage (simple for a class project). A production app would use httpOnly cookies and refresh tokens.

## Screenshots

| Login | Search | Not found |
|---|---|---|
| ![](docs/screenshots/1_login.png) | ![](docs/screenshots/2_search.png) | ![](docs/screenshots/3_error.png) |

| Favorites | Filtered by industry | In-depth view |
|---|---|---|
| ![](docs/screenshots/4_favs.png) | ![](docs/screenshots/5_filter.png) | ![](docs/screenshots/6_detail.png) |

---

*For education only. Not investment advice.*
