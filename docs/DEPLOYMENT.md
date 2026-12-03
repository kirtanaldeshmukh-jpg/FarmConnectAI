# Deployment & Operations Guide — KrishiSetu Karnataka

This guide covers both **Docker Compose** deployment and **Local Development** setup (Windows / Linux / macOS) for the Smart Farmer Market Linkage and Agricultural Price Prediction System.

---

## 1. Prerequisites
- **PostgreSQL 16+** (Docker container or local PostgreSQL installation)
- **Python 3.12+** (local setup)
- **Node.js 20+ / npm** (local setup)
- Optional external API keys:
  - `DATA_GOV_API_KEY`: Free API key from https://data.gov.in/ for automated AGMARKNET resource sync (`9ef84268-d588-465a-a308-a864a43d0070`).
  - `CEDA_API_KEY`: Optional institutional/research key from https://ceda.ashoka.edu.in/.
  - `OPENWEATHERMAP_API_KEY`: Optional if switching `WEATHER_PROVIDER=openweathermap` (default `open_meteo` works without any API key).
  - SMTP credentials (`SMTP_ENABLED=true`, `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD`) if email notifications are desired alongside in-app notifications.

---

## 2. Environment Configuration
1. Copy `.env.example` to `.env` in the repository root:
   ```powershell
   Copy-Item .env.example .env
   ```
2. For production deployments, **always update**:
   - `APP_ENV=production`
   - `DEBUG=false`
   - `SECRET_KEY`: Generate a strong cryptographic random secret:
     ```powershell
     python -c "import secrets; print(secrets.token_urlsafe(48))"
     ```
   - `DATABASE_URL`: Point to your PostgreSQL instance (`postgresql+psycopg://<user>:<password>@<host>:5432/smartfarmer_db`).
   - `CORS_ORIGINS`: Comma-separated allowed frontend origin URLs (no trailing slashes).

---

## 3. Option A — Docker Compose Deployment (Recommended for Portability)
Ensure Docker Desktop / Docker Engine is running, then build and launch PostgreSQL, FastAPI, and Vite:

```bash
docker compose up --build -d
```

What runs automatically on startup:
1. **`db` (`postgres:16-alpine`)**: Starts PostgreSQL 16 with persistent volume `postgres_data` and healthcheck.
2. **`backend` (`backend/Dockerfile`)**: Runs `alembic upgrade head`, idempotently seeds demo data & 77-crop catalogue via `python -m app.database.seed`, and starts `uvicorn app.main:app` on port `8000`.
3. **`frontend` (`frontend/Dockerfile`)**: Starts the React + Vite frontend on port `5173` wired to `VITE_API_BASE_URL=http://localhost:8000/api/v1` and `VITE_BACKEND_ORIGIN=http://localhost:8000`.

### First-Time Data & ML Model Initialization (Docker)
Fetch historical Karnataka AGMARKNET datasets and train prediction models inside the running backend container if starting from an empty database:
```bash
docker compose exec backend python /app/scripts/fetch_historical_mandi_datasets.py
```
*(Or mount/run `scripts/fetch_historical_mandi_datasets.py` from host against PostgreSQL port `5432` and click **Train Models** in Admin Dashboard or call `POST /api/v1/ml/train`.)*

Check service logs:
```bash
docker compose logs -f backend frontend
```

---

## 4. Option B — Local Development Deployment (Windows / Linux)

### Step 1: PostgreSQL Database
Start PostgreSQL 16 on port `5432` (on Windows with portable binaries: `scripts\start_postgres.ps1`) and ensure database `smartfarmer_db` exists.

### Step 2: Backend Virtual Environment & Dependencies
> **Windows Application Control Note**: If `uv` shims are blocked by Windows Smart App Control, create the venv directly from signed Python 3.12 (`python -m venv backend\.venv --copies`) and invoke `backend\.venv\Scripts\python.exe -m ...`. Pinning `sqlalchemy==2.0.36` and `pandas==2.2.3` in `backend/requirements.txt` ensures compatibility on locked-down Windows hosts.

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

### Step 3: Migrations, Catalogue Images, Seed & Historical Mandi Data
```powershell
# 1. Apply Alembic schema migrations (24 domain tables)
cd backend
.\.venv\Scripts\python.exe -m alembic upgrade head

# 2. Fetch Wikimedia/Wikipedia crop photographs (77 crops) if not present
cd ..
backend\.venv\Scripts\python.exe scripts\fetch_crop_images.py

# 3. Seed categories, crops, Karnataka APMCs, 32 verified warehouses/godowns, data sources & demo accounts
cd backend
.\.venv\Scripts\python.exe -m app.database.seed

# 4. Import verified historical Karnataka AGMARKNET CSV archives (72,126 rows across 10 commodities)
cd ..
backend\.venv\Scripts\python.exe scripts\fetch_historical_mandi_datasets.py
```

### Step 4: Start Backend Server
```powershell
cd backend
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```
- API Health Check: `http://127.0.0.1:8000/health`
- Interactive Swagger API Docs: `http://127.0.0.1:8000/docs`

### Step 5: Train ML Prediction Models
Authenticate as Admin (`admin@krishisetu.in` / `Admin@1234`) in the Admin Dashboard (**ML Model Retraining**) or via `POST /api/v1/ml/train` for all 10 stored commodities (`Tomato`, `Onion`, `Maize`, `Rice`, `Toor Dal`, `Soybean`, `Wheat`, `Green Gram`, `Black Gram`, `Peas`).
To generate standalone Matplotlib plots from normalized CSVs:
```powershell
backend\.venv\Scripts\python.exe ml\training\train_from_csv.py --csv ml\datasets\agmarknet_tomato_karnataka_2016_2020.csv --commodity Tomato
```

### Step 6: Start Frontend Server (Development or Production Preview)
```powershell
cd frontend
npm install
npm run dev
```
- Web App: `http://localhost:5173`
- Production static bundle build (`dist/`):
  ```powershell
  npm --prefix frontend run build
  ```

---

## 5. Automated Verification Commands
```powershell
# Backend integration & ML tests (against PostgreSQL database `smartfarmer_test`)
cd backend
.\.venv\Scripts\python.exe -m pytest tests -v

# Frontend TypeScript check + production bundle
npm --prefix frontend run build

# Frontend Vitest suite
npm --prefix frontend test -- --run
```

---

## 6. Production Security & Operational Checklist
1. Change all default demo user passwords (`Farmer@1234`, `Buyer@1234`, `Admin@1234`) or seed without demo accounts before public hosting.
2. Replace `SECRET_KEY` in `.env` with a unique 48+ byte secret.
3. Put FastAPI and the built Vite `dist/` assets behind HTTPS reverse proxy (Nginx / Caddy / Cloud Load Balancer).
4. Back up and restore PostgreSQL (`smartfarmer_db`) plus `backend/uploads/` and `ml/saved_models/` periodically:
   ```powershell
   # Backup SQL dump
   pg_dump -h 127.0.0.1 -p 5432 -U postgres -d smartfarmer_db -F p -f smartfarmer_backup.sql
   # Restore into target DB
   psql -h 127.0.0.1 -p 5432 -U postgres -d smartfarmer_db -f smartfarmer_backup.sql
   ```
5. Configure `DATA_GOV_API_KEY` if automated 12-hour AGMARKNET synchronization (`MARKET_SYNC_INTERVAL_HOURS`) is required; otherwise use Admin CSV Import with official AGMARKNET exports.
