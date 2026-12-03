# Government Market Price API Investigation & Integration Report

## 1. Empirical Endpoint Testing Results

All target official and research agricultural market endpoints were directly probed from this workspace:

| Source / Portal | Tested Endpoint | Observed HTTP Result | Access Condition & Finding |
| :--- | :--- | :--- | :--- |
| **Open Government Data Platform (`data.gov.in`)** | `https://api.data.gov.in/resource/9ef84268-d588-465a-a308-a864a43d0070?format=json&limit=1` | `HTTP 200` JSON: `{"error": "Authorization field missing"}` | **Accessible Official REST API.** Requires a free API key registered at `https://data.gov.in/` configured via backend environment variable `DATA_GOV_API_KEY`. |
| **AGMARKNET 2.0 (`agmarknet.gov.in`)** | `https://agmarknet.gov.in/` | `HTTP 200` HTML (`<title>Agmarknet 2.0</title>` React SPA) | Web reporting UI only; no official public developer REST API key/contract directly on `agmarknet.gov.in`. Official programmatic access is channeled via `data.gov.in`. |
| **e-NAM (`enam.gov.in`)** | `https://enam.gov.in/web/` | `HTTP 403 Forbidden` (nginx WAF) | Live electronic auction portal restricted to authenticated stakeholders; no public self-serve developer API. |
| **CEDA Ashoka University** | `https://api.ceda.ashoka.edu.in/v1/agmarknet/commodities` | `HTTP 401` JSON: `{"status":"failure","message":"Unauthorised, no api key passed.","isAuthenticated":false}` | Secondary structured AGMARKNET API; requires email+OTP API key configured in `CEDA_API_KEY`. |

## 2. Implemented Architecture (`backend/app/services/market_data_service.py`)

- **Modular `MarketDataProvider` Interface**:
  - `DataGovAgmarknetProvider`: Queries `api.data.gov.in` with `DATA_GOV_API_KEY` (server-side only, never exposed to frontend), implements 3x retry handling, date/price validation, and honest `"unavailable"` sync logging when no key is configured.
  - `CedaAgmarknetProvider`: Extensible second provider demonstrating multi-source pluggability via `CEDA_API_KEY`.
- **Official CSV Import Fallback**:
  - `POST /api/v1/markets/sync/import-csv` accepts official AGMARKNET / `data.gov.in` CSV downloads, normalizes multi-format dates (`DD/MM/YYYY`, `YYYY-MM-DD`, `DD-MMM-YYYY`), detects and skips duplicates via PostgreSQL unique constraint (`uq_market_price_record`), separates `mandi_modal` from `msp`, and logs all runs in `data_sync_logs`.
  - Header-only template downloadable at `GET /api/v1/markets/sync/csv-template` and stored at `ml/datasets/agmarknet_official_template.csv`.
- **Configurable Scheduled Sync**:
  - Background asyncio loop in `backend/app/main.py` runs every `MARKET_SYNC_INTERVAL_HOURS` when `DATA_GOV_API_KEY` is configured.

## 3. Activation Instructions for Live Government Data
1. Register a free developer account at `https://data.gov.in/` and generate an API key.
2. Add `DATA_GOV_API_KEY=<your_key>` to `.env` and restart the FastAPI backend.
3. Click **Sync Now** in Admin Dashboard → **Market Data Sync & CSV** (or wait for the scheduled sync interval).
4. Alternatively, download official daily/historical CSV reports from `https://agmarknet.gov.in/` or `https://data.gov.in/` and upload them via **Official AGMARKNET CSV Import Fallback**.
