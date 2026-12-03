# KrishiSetu Karnataka — Smart Farmer Market Linkage & Agricultural Price Prediction System

An integrated agricultural marketplace, government mandi price aggregator, machine learning price prediction engine, and net-revenue market advisor built for Indian farmers (initial focus: Karnataka, INR/quintal, `Asia/Kolkata`).

## Key Capabilities
- **Role-Based Authentication & Security**: Separate Farmer, Buyer, and Admin workflows with Argon2 password hashing, JWT access/refresh tokens, and strict RBAC.
- **Database-Driven Indian Crop Catalogue**: 60+ crops across 6 categories (Cereals & Millets, Vegetables, Fruits, Pulses, Spices, Commercial & Oilseeds) with individual photographs, varieties, seasons, harvest windows, search, category filters, and alphabetical sorting.
- **Government Market Price Integration**: Modular provider architecture targeting `data.gov.in` (AGMARKNET resource `9ef84268-d588-465a-a308-a864a43d0070`) via secure backend `DATA_GOV_API_KEY`, plus an official AGMARKNET CSV import fallback, duplicate detection, sync logs, and strict separation of MSP vs mandi modal prices.
- **Machine Learning Price Prediction**: Chronological (time-ordered) preprocessing, causal lag/rolling/seasonal features, and comparison across Ridge Linear Regression, Random Forest Regressor, and XGBoost Regressor (`MAE`, `RMSE`, `MAPE`, `sMAPE`). Forecasts are only generated when sufficient historical records exist.
- **Intelligent Market Recommendation & Transport Calculator**: Dynamically queries all stored commodities (`GET /api/v1/markets/commodities`) with crop alias matching (`Soybean`/`Soyabean`, `Toor Dal`/`Arhar`/`Tur`, `Green Gram`/`Moong`, etc.), computes `Estimated Net Revenue = Gross Revenue - Transport - Loading/Handling - Other Expenses` using OpenStreetMap/Leaflet coordinates, displays freshness warnings for historical prices, and surfaces un-geocoded APMCs in a separate table without inventing distances.
- **Nearby Godowns & Agricultural Storage Directory (`/warehouses`)**: Interactive Leaflet map and filterable directory of 32 verified CWC, KSWC, FCI, cooperative, private/WDRA, and cold-storage facilities across Karnataka (including 12 Kalaburagi facilities across Nehru Gunj, Hirapur, Kotnoor, Nandoor, Aland, Chittapur/Nalwar, Sedam, Afzalpur, Jewargi, Chincholi, and Shahabad) with storage enquiry / booking requests (`pending_operator_confirmation` until confirmed).
- **Direct Farmer-Buyer Marketplace**: Listings, photo uploads, buyer enquiries, multi-round counteroffer negotiations, order confirmation & stock deduction, reviews, and **QR Produce Traceability**.
- **Admin Audit Logs & Governance**: Tracks admin verifications, data syncs, CSV imports, ML trainings, warehouse edits, and storage enquiry updates in `admin_audit_logs`.
- **Additional Modules**: AI Crop Identification & Quality Grading prototypes, Group Selling pools, Platform Demand Insights, Configurable Weather Context (Open-Meteo / OpenWeatherMap), Price Alerts, and English/Kannada bilingual support.

## Folder Structure
```
SmartFarmer_Market/
├── backend/          # FastAPI, SQLAlchemy, Alembic, ML pipeline, Pytest suite
├── frontend/         # React, Vite, TypeScript, Tailwind, Leaflet, Recharts, Vitest
├── ml/               # Datasets, standalone training/evaluation scripts, saved_models
├── scripts/          # Crop image fetcher, PostgreSQL lifecycle helpers
├── docs/             # Academic project report, testing report, architecture diagrams
├── docker-compose.yml
└── .env.example
```

## Quick Start (Local Development)

### 1. Environment Configuration
Copy `.env.example` to `.env` and update values as needed:
- Set `DATA_GOV_API_KEY` from https://data.gov.in/ to enable automated AGMARKNET API sync.

### 2. PostgreSQL Database, Images, Seed & Historical Mandi Data
Start PostgreSQL (via `docker compose up -d db`, system PostgreSQL, or `scripts/start_postgres.ps1`) and initialize the database:
```powershell
cd backend
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m app.database.seed

# Import 72,126 genuine Karnataka historical AGMARKNET archive rows (10 crops)
cd ..
backend\.venv\Scripts\python.exe scripts\fetch_historical_mandi_datasets.py
```

### 3. Run Backend (FastAPI + Swagger UI)
```powershell
cd backend
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```
Swagger API Docs: http://127.0.0.1:8000/docs

### 4. Run Frontend (React + Vite)
```powershell
cd frontend
npm run dev
```
Web App: http://localhost:5173

## Documentation
- [Deployment & Operations Guide](docs/DEPLOYMENT.md)
- [Comprehensive Project Report](docs/PROJECT_REPORT.md)
- [Automated & End-to-End Testing Report](docs/TESTING_REPORT.md)
- [Government Market Data API Investigation](docs/GOVERNMENT_MARKET_API_INVESTIGATION.md)

## Demo Accounts (Local Seed)
| Role | Email | Password |
| :--- | :--- | :--- |
| Farmer | `ramesh.farmer@krishisetu.in` | `Farmer@1234` |
| Farmer | `lakshmi.farmer@krishisetu.in` | `Farmer@1234` |
| Buyer | `ananya.buyer@krishisetu.in` | `Buyer@1234` |
| Admin | `admin@krishisetu.in` | `Admin@1234` |

## Automated Testing
- Backend (Pytest): `backend\.venv\Scripts\python.exe -m pytest backend\tests -v` (13/13 cases passing)
- Frontend (Vitest): `npm --prefix frontend test -- --run` (20/20 tests passing across 7 files)
- Frontend Build: `npm --prefix frontend run build`
