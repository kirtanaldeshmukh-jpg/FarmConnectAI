# Smart Farmer Market Linkage and Agricultural Price Prediction System Using Machine Learning

## 1. Abstract
Indian agricultural producers—particularly smallholder and horticultural farmers in Karnataka—face persistent price volatility, fragmented market information, reliance on intermediaries, and post-harvest losses. This project designs, implements, and validates **KrishiSetu Karnataka**, an end-to-end full-stack web platform combining official government mandi price integration (AGMARKNET / `data.gov.in` / CSV fallback), time-ordered Machine Learning price forecasting (Linear Regression, Random Forest Regressor, and XGBoost Regressor), transport-adjusted net-revenue market recommendations, and a direct farmer-buyer marketplace with QR produce traceability, group selling, and bilingual English/Kannada support.

## 2. Introduction
Agriculture sustains a substantial proportion of India's rural workforce, yet price realization at the farm gate often diverges sharply from wholesale market rates. While government portals such as AGMARKNET and e-NAM publish periodic mandi reports, farmers lack unified decision-support tools that link official market rates, short-term price forecasts, transportation economics, and direct buyer discovery in one accessible interface.

## 3. Problem Statement
Farmers encounter eight interconnected market-linkage challenges:
1. Limited visibility into verified government-reported APMC mandi prices.
2. Difficulty discovering reliable direct buyers beyond local middlemen.
3. High dependence on intermediaries that compress farm-gate margins.
4. Price uncertainty across 7-to-30-day harvest horizons.
5. Lack of net-revenue market comparison accounting for transport and handling expenses.
6. High logistics costs for small, fragmented harvest lots.
7. Post-harvest spoilage caused by delayed buyer matching.
8. Limited farmer-friendly, local-language digital tools.

## 4. Existing System
Existing ecosystems are fragmented across:
- **Static Price Portals (AGMARKNET / data.gov.in)**: Provide periodic tabular reports without net-revenue comparison, forecasting, or buyer matching.
- **Academic ML Prototypes**: Often train on global futures or short datasets using random splits (risking future data leakage) without farmer-facing web applications.
- **General Classifieds / Informal Brokers**: Lack transparent government price benchmarks, structured counteroffer workflows, and produce traceability.

## 5. Proposed System
**KrishiSetu Karnataka** unifies four pillars in a role-based web platform (`Farmer`, `Buyer`, `Admin`):
1. **Verified Market Data Layer**: Modular provider interface connecting to `data.gov.in` (AGMARKNET resource `9ef84268-d588-465a-a308-a864a43d0070`) plus an official CSV import mechanism, preserving arrival dates, sync timestamps, and separating MSP from mandi modal prices.
2. **Time-Ordered ML Forecasting Engine**: Chronological preprocessing, causal lag/rolling/seasonal feature engineering, and automated model comparison across Ridge Linear Regression, Random Forest Regressor, and XGBoost Regressor using `MAE`, `RMSE`, `MAPE`, and `sMAPE`.
3. **Intelligent Market Recommendation & Transport Calculator**: Computes `Estimated Net Revenue = Expected Gross Revenue - Transport Cost - Loading/Handling - Other Expenses` across Karnataka APMCs mapped on OpenStreetMap/Leaflet.
4. **Direct Farmer-Buyer Marketplace & Farmer Services**: Crop catalogue with individual photographs, produce listings, multi-round enquiry negotiation, order confirmation/tracking, QR produce traceability, group selling pools, price alerts, AI crop identification/quality grading prototypes, weather advisories, and English/Kannada localization.

## 6. Literature Review (Synthesized from `Literature_Analysis_Table.pdf`)
An analysis of 14 recent research studies and edited volumes highlights clear patterns across agricultural forecasting and supply-chain linkage:
1. **Krishna et al. (Biol. Life Sci. Forum, 2025)**: Evaluated Linear Regression, SVR, AdaBoost, Random Forest, and XGBoost on Kaggle AGMARKNET-based data (2023–2024); XGBoost achieved R² 0.988, RMSE 9.26, MAE 7.22, identifying demand volume, supply volume, and transport cost as key drivers, though limited by ~2 years of data and an 80:20 random split instead of time-ordered validation.
2. **Tamimu et al. (Appl. Sci., 2026)**: Combined LSTM + multi-head attention on daily global futures (2000–2023), showing sharp spikes remain difficult and local mandi prices/exogenous variables were absent.
3. **Khin and Lee (Crops, 2026)**: Proposed an integrated API for crop recommendation, yield, and price forecasting with LIME explainability (WFP/FAOSTAT/UCI), but lacked a working farmer-facing app, buyer linkage, and Indian mandi validation.
4. **Varshini et al. (Discover Computing, 2026)**: Applied CNN-Transformer hybrids to weekly potato prices in 4 Indian markets (last 10% test split), noting univariate limitations and lack of farmer delivery tools.
5. **Wang and Zhang (arXiv, 2026)**: Benchmarked 17 methods including 5 zero-shot time-series foundation models on USDA ERS monthly field crop prices (1997–2025); untested on perishable Indian crops or farmer systems.
6. **Nayak et al. (Scientific Reports, 2024)**: Evaluated NBEATSX and TransformerX with NASA POWER rainfall/temperature on weekly Tomato, Onion, and Potato AGMARKNET prices (2002–2023), noting missing market-side supply/demand/transport variables and farmer-buyer linkage.
7. **Shinyclimensa & Parthiban (Front. Agron., 2026)**: Analyzed 52 years of Indian district yield data across 311 districts using time-series CV; temporal lag features dominated accuracy, though it predicted yield rather than price or market linkage.
8. **Abu-Alhaija (2026)**: Surveyed 290 agricultural respondents in Jordan; digital connectivity (β = 0.384, p < 0.001) and trust in local, explainable, local-language forecasts were decisive adoption factors.
9. **Kumar and Chandel (Modern Supply Chain Research and Applications, 2026)**: PLS-SEM of 500 horticultural farmers in Himachal Pradesh showed logistics (β = 0.395) and coordination (β = 0.350) strongly drive market linkage (R² = 0.630), yet offered no working digital platform or price forecasting.
10. **Liao, Lin, Yuan (IEEE Access, 2020)**: Built an Ethereum PoA contract-farming prototype, but it lacked price prediction and real farmer usability validation.
11. **Zheng, Liu, Lee (Tsinghua Sci. Tech., 2006)**: Demonstrated in emerging markets that intermediaries reduce search duration, underscoring why digital platforms must build trust and search efficiency.
12. **Bhai et al. (J. Exp. Agric. Int., 2026)**: Reviewed value addition and producer groups, reporting 15–40% income gains and reduced post-harvest losses, while noting market-information access gaps.
13. **Judijanto (Revista RegeO, 2026)** & **14. Agribusiness Edited Volume TOC**: Highlighted climate risk, smallholder welfare, contract farming policy, and AI marketing gaps in Indian agribusiness.

## 7. Research Gaps Addressed
Drawing directly from the literature synthesis, this project addresses:
- **Time-ordered validation**: Strict chronological train/validation splitting without future data leakage.
- **Local Indian mandi focus**: Karnataka APMC integration (INR/quintal, `Asia/Kolkata`) via official APIs and CSV import.
- **Market-side economics**: Explicit inclusion of distance, transport cost, loading/handling expenses, and arrival quantities.
- **Integrated farmer-buyer linkage**: Direct listings, negotiation, order lifecycle, and group selling in one working application.
- **Explainability & accessibility**: Transparent model error metrics, uncertainty notes, insufficient-data safeguards, and English/Kannada UI.

*Note on Scope and Contribution*: Individual ML algorithms (Ridge, Random Forest, XGBoost) are established methods; the engineering contribution of this project is their end-to-end integration with Indian market data pipelines, net-revenue decision support, and direct marketplace execution.

## 8. Objectives
1. Implement secure role-based authentication (`farmer`, `buyer`, `admin`) with hashed credentials and JWT refresh handling.
2. Build a database-driven Indian crop catalogue of 60+ items across 6 categories with individual attributable photographs.
3. Integrate official government market price ingestion (`data.gov.in` + CSV fallback) with duplicate detection and freshness metadata.
4. Train and evaluate multiple regression models chronologically and expose honest forecast APIs.
5. Deliver net-revenue market recommendations using OpenStreetMap coordinates and a dedicated transport cost calculator.
6. Implement direct farmer-buyer listings, enquiries, multi-round negotiations, orders, QR traceability, group selling, and bilingual support.

## 9. Scope
- **Geographic Focus**: Karnataka APMCs initially (30 districts), architected via normalized `state` and `district` fields for all-India expansion.
- **Currency & Units**: Indian Rupees (`INR`), standardized to `INR/quintal`.
- **Timezone**: `Asia/Kolkata`.

## 10. Functional Requirements
- Role-specific registration, login, token refresh, and admin verification.
- Catalogue browsing, search, category filtering, alphabetical sorting, and admin crop/image management.
- Direct marketplace listing creation, photo upload, buyer enquiry, counteroffer negotiation, order confirmation, and reviews.
- Market price sync, CSV import, net-revenue recommendation, transport cost calculator, and ML price prediction.
- Group selling pools, price alerts, weather context, QR traceability, and AI crop/quality prototypes.

## 11. Non-Functional Requirements
- Security: Argon2/bcrypt password hashing, JWT validation, strict RBAC, no secrets in frontend code.
- Data Integrity: Normalized 24-table PostgreSQL schema with foreign keys, check constraints, and Alembic migrations.
- Usability: Responsive mobile-friendly React + Tailwind UI in English and Kannada.
- Honesty & Observability: Sync logging, explicit unavailable/insufficient-data states, no fabricated market quotes.

## 12. Software and Hardware Requirements
- **Software**: Python 3.12, FastAPI, SQLAlchemy 2.0, Alembic, PostgreSQL 16, React 18, TypeScript, Vite, Tailwind CSS, Scikit-learn, XGBoost, Pandas, Leaflet, Recharts.
- **Hardware**: Modern x64 workstation/server (4+ GB RAM, 2+ CPU cores, broadband internet for optional external API sync).

## 13. System Architecture
```
[React + Vite + Tailwind + Leaflet + Recharts SPA]
                      |  HTTPS / REST (JSON + Multipart)
                      v
[FastAPI Application Server (JWT Auth + RBAC + Static Uploads)]
      |                   |                      |
      v                   v                      v
[PostgreSQL 16]   [ML Pipeline & Artifacts]   [External Providers]
 (24 tables,       (Joblib models in           - data.gov.in AGMARKNET
  Alembic)          ml/saved_models/)          - Open-Meteo Weather
```

## 14. Use-Case Diagram
```mermaid
flowchart LR
  Farmer((Farmer))
  Buyer((Buyer))
  Admin((Admin))
  Farmer --> UC1[Publish Produce & Upload Photos]
  Farmer --> UC2[Check Mandi Prices & ML Forecasts]
  Farmer --> UC3[Calculate Net Revenue & Transport]
  Farmer --> UC4[Negotiate Offers & Manage Orders]
  Farmer --> UC5[Create/Join Group Selling & Alerts]
  Buyer --> UC6[Search Catalogue & Farm Lots]
  Buyer --> UC7[Send Enquiries & Confirm Orders]
  Admin --> UC8[Verify Users & Manage Catalogue]
  Admin --> UC9[Sync Market Data & Train ML Models]
```

## 15. Data-Flow Diagrams (Level 0 & Level 1)
- **Level 0**: Farmers submit listings/enquiries/negotiations; Buyers submit searches/offers/orders; Official Market Sources supply mandi reports; System outputs net-revenue advisories, ML forecasts, QR traceability records, and confirmed transactions.
- **Level 1**: Market Data Sync -> Validation & Deduplication -> `market_prices` table -> ML Preprocessing & Feature Engineering -> Chronological Evaluation -> `model_versions` & `predictions` -> Dashboard Charts.

## 16. Database ER Diagram (24 Normalized Tables)
Core table groups implemented in PostgreSQL via SQLAlchemy & Alembic:
- **Identity**: `users`, `farmer_profiles`, `buyer_profiles`
- **Catalogue**: `crop_categories`, `crops`, `crop_images`
- **Market Intelligence**: `data_sources`, `data_sync_logs`, `markets`, `market_prices`
- **Machine Learning**: `model_versions`, `predictions`
- **Marketplace**: `crop_listings`, `listing_images`, `enquiries`, `negotiations`, `orders`, `order_items`, `reviews`, `traceability_records`
- **Engagement**: `notifications`, `price_alerts`, `group_selling`, `group_selling_members`

## 17. UML Diagrams
- **Sequence Diagram (Enquiry to Order)**: Buyer `POST /enquiries` -> Notification to Farmer -> Farmer `POST /enquiries/{id}/negotiate (accept)` -> Buyer `POST /orders` -> Farmer `PUT /orders/{id}/status (confirmed, stock deducted)` -> Buyer `PUT /orders/{id}/status (completed)` -> Review.

## 18. Module Descriptions
- `app/api/routes/auth.py`: Registration, login, refresh, profile updates.
- `app/api/routes/catalogue.py`: Categories, crops, search/sort, image uploads.
- `app/api/routes/marketplace.py`: Listings, QR traceability, enquiries, negotiations, orders, reviews.
- `app/api/routes/market.py`: Mandi prices, `data.gov.in` sync, CSV import, net-revenue recommendation, transport calculator.
- `app/api/routes/ml.py`: Model training, 7/30-day predictions, AI crop ID, quality grading, demand signals, weather insights.
- `app/api/routes/engagement.py`: Notifications, price alerts, group selling pools.
- `app/api/routes/admin.py`: Platform stats, user verification, reports.

## 19. Machine Learning Methodology
Time-series forecasting compares Ridge Linear Regression (`Ridge(alpha=1.0)`), `RandomForestRegressor`, and `XGBRegressor` using strictly causal historical features and chronological 80/20 train/validation splitting. The model achieving the lowest chronological validation `RMSE` is selected and refit on the full clean series for recursive multi-step forecasting.

## 20. Data Preprocessing
- Parse multi-format AGMARKNET dates (`DD/MM/YYYY`, `YYYY-MM-DD`).
- Deduplicate same-day market observations and reindex to continuous daily frequency.
- Causal forward-fill of missing days using prior observations only (zero future leakage).
- Statistical outlier flagging via IQR fences (`2.5 * IQR`).

## 21. Model Training & Features
11 causal features: `lag_1`, `lag_7`, `lag_30`, `rolling_mean_7`, `rolling_std_7`, `rolling_mean_30`, `day_of_year_sin`, `day_of_year_cos`, `month`, `day_of_week`, `arrival_lag_1`.
Minimum dataset thresholds enforced: `>= 45` observations for 7-day forecasts; `>= 120` observations for 30-day forecasts.

## 22. Evaluation Metrics
- `MAE` (Mean Absolute Error, INR/quintal)
- `RMSE` (Root Mean Squared Error on chronological 20% validation holdout, INR/quintal)
- `WF CV RMSE` (3-fold `TimeSeriesSplit` Walk-Forward Cross-Validation RMSE on training window, INR/quintal)
- `MAPE` (Mean Absolute Percentage Error, %)
- `sMAPE` (Symmetric Mean Absolute Percentage Error, %)

### Observed Model Comparison on Genuine Karnataka AGMARKNET Historical Archives (`smartfarmer_db`)

| Commodity | Archive Span (Train/Val Daily Rows) | Winning Model (by Val RMSE) | LinearRegression (`MAE` / `RMSE` / `WF RMSE` / `sMAPE`) | RandomForestRegressor (`MAE` / `RMSE` / `WF RMSE` / `sMAPE`) | XGBoostRegressor (`MAE` / `RMSE` / `WF RMSE` / `sMAPE`) |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Tomato** | `2016-01-31` to `2020-09-24` (1359 / 340) | **XGBoostRegressor** | ₹101.17 / ₹144.18 / ₹183.94 / 8.78% | ₹97.95 / ₹142.79 / ₹197.63 / 8.54% | ₹99.33 / ₹142.01 / ₹208.17 / 8.56% |
| **Onion** | `2020-01-31` to `2022-07-25` (725 / 182) | **LinearRegression** | ₹131.56 / ₹223.23 / ₹381.70 / 10.64% | ₹154.39 / ₹246.40 / ₹553.60 / 12.45% | ₹153.81 / ₹239.48 / ₹575.13 / 12.50% |
| **Maize** | `2016-01-31` to `2017-06-22` (407 / 102) | **LinearRegression** | ₹59.63 / ₹98.28 / ₹204.81 / 3.81% | ₹60.25 / ₹99.79 / ₹141.70 / 3.86% | ₹65.13 / ₹104.02 / ₹166.46 / 4.17% |
| **Rice** | `2016-01-31` to `2017-06-22` (407 / 102) | **LinearRegression** | ₹152.82 / ₹223.91 / ₹414.14 / 4.92% | ₹244.32 / ₹329.53 / ₹340.27 / 8.13% | ₹245.91 / ₹318.52 / ₹358.83 / 8.15% |
| **Toor Dal** | `2017-01-31` to `2017-06-20` (112 / 29) | **LinearRegression** | ₹260.77 / ₹327.84 / ₹314.10 / 6.38% | ₹313.60 / ₹375.21 / ₹359.96 / 7.53% | ₹368.02 / ₹449.75 / ₹438.03 / 8.73% |
| **Soybean** | `2015-01-01` to `2017-06-22` (699 / 175) | **LinearRegression** | ₹97.33 / ₹118.52 / — / 3.59% | — | — |
| **Wheat** | `2016-01-01` to `2017-06-22` (407 / 102) | **RandomForestRegressor** | — | ₹212.87 / ₹299.71 / — / 9.69% | — |
| **Green Gram** | `2016-01-01` to `2017-06-21` (406 / 102) | **LinearRegression** | ₹344.03 / ₹504.23 / — / 6.75% | — | — |
| **Black Gram** | `2016-01-01` to `2017-06-22` (407 / 102) | **RandomForestRegressor** | — | ₹693.75 / ₹875.88 / — / 9.47% | — |
| **Peas** | `2016-01-01` to `2017-06-21` (406 / 102) | **LinearRegression** | ₹150.04 / ₹378.54 / — / 4.10% | — | — |

*(An evaluation plot generated from `ml/datasets/agmarknet_tomato_karnataka_2016_2020.csv` via `ml/training/train_from_csv.py` is stored at `ml/evaluation/tomato_history.png`.)*

## 23. Implementation
Implemented across `backend/` (FastAPI + SQLAlchemy + Alembic + ML pipeline), `frontend/` (React + TypeScript + Vite + Tailwind + Leaflet + Recharts), `ml/` (standalone training/evaluation scripts), and `scripts/` (image acquisition and PostgreSQL helpers).

## 24. Visual Artifacts & Evaluation Plots
- Matplotlib historical price visualization generated during CSV model evaluation is saved at `ml/evaluation/tomato_history.png`.
- Note: Automated headless Chrome DevTools browser screenshot capture could not be run in this environment because Chrome remote debugging (`DevToolsActivePort`) was not enabled on the host (`TESTING_REPORT.md` ID `UI-01`). All web routes and components were verified via TypeScript/Vite build, Vitest DOM tests (17/17), and live HTTP checks against Vite (`5173`) and FastAPI (`8000`).

## 25. Testing Results
- **Backend (`pytest`)**: **13/13 passed** in 17.14s against real PostgreSQL (`smartfarmer_test`), covering auth/RBAC, 77-crop catalogue & uploads, marketplace negotiation & orders, official market providers/CSV fallback/alerts, dynamic commodities & crop synonym matching, 32 Karnataka warehouses & operator booking workflows, Admin audit logs, configurable SMTP email toggle, production `SECRET_KEY` guard, and chronological + walk-forward ML training/prediction guards across all 10 stored commodities (`72,126` rows).
- **Frontend (`vitest` + Vite)**: **20/20 tests passed** across 7 test suites in 9.32s, and `tsc -b && vite build` built `dist/` cleanly in 9.85s.
- See `docs/TESTING_REPORT.md` for exact test counts, timings, and case-by-case execution logs.

## 26. Advantages
- Eliminates opacity between government mandi prices and farm-gate buyer offers.
- Prevents misleading market selection by ranking APMCs by net revenue after transport.
- Enforces honest data provenance and chronological ML evaluation.
- Accessible on mobile screens with English and Kannada interfaces.

## 27. Limitations
- Live AGMARKNET API access via `data.gov.in` requires an external user-supplied `DATA_GOV_API_KEY`.
- `enam.gov.in` returned HTTP 403 to automated non-browser HTTP probes during testing; CSV import provides the offline fallback.
- AI Crop Identification and Quality Grading modules use Pillow color/texture heuristics as documented prototypes rather than deep CNNs trained on large annotated datasets.
- Platform demand insights reflect on-platform enquiry/listing ratios rather than macro statewide demand.

## 28. Future Enhancements
- Integrate state-level e-NAM / KMF / Krishi Marata Vahini APIs upon institutional API onboarding.
- Train MobileNetV3 / EfficientNet crop & grade classifiers on certified Indian APMC image datasets.
- Add UPI escrow / e-NAM payment gateway integration and SMS/WhatsApp price alert delivery.

## 29. Conclusion
KrishiSetu Karnataka demonstrates how open government price data, time-validated machine learning, logistics-aware recommendations, and direct digital trade can be unified into a practical, transparent, farmer-first platform.

## 30. References
1. Krishna et al., *Machine Learning Based Agricultural Price Forecasting for Major Food Crops in India Using Environmental and Economic Factors*, Biol. Life Sci. Forum, 2025.
2. Tamimu et al., *Attention-Based Deep Learning Hybrid Model for Cash Crop Price Forecasting*, Appl. Sci., 2026.
3. Khin and Lee, *Integrating Crop Types, Yield Products, and Price Forecasting with Explainable AI for Agricultural APIs*, Crops, 2026.
4. Varshini et al., *CNN-Transformer Hybrid Deep Learning Model for Agricultural Commodities Price Forecasting*, Discover Computing, 2026.
5. Wang and Zhang, *The Promise of Time-Series Foundation Models for Agricultural Forecasting*, arXiv:2601.06371v3, 2026.
6. Nayak et al., *Exogenous Variable Driven Deep Learning Models for Improved Price Forecasting of TOP Crops in India*, Scientific Reports, 2024.
7. Shinyclimensa C and Parthiban A, *Network-Enhanced Machine Learning Framework for Multi Crop Yield Prediction*, Front. Agron., 2026.
8. Abu-Alhaija, *Integrating AI-Enabled Platforms in Agricultural Marketing in Jordan's Agriculture Sector*, 2026.
9. Kumar and Chandel, *Supply Chain Networks in Horticulture: An Assessment of Farmers' Perceptions and Market Linkages*, Modern Supply Chain Research and Applications, 2026.
10. Liao, Lin, Yuan, *Blockchain-Enabled Integrated Market Platform for Contract Production*, IEEE Access, 2020.
11. Zheng, Liu, Lee, *Buyer Search and the Role of Broker in an Emerging Housing Market*, Tsinghua Sci. Tech., 2006.
12. Bhai et al., *A Review of the Economic Impact of Value Addition and Food Processing on Farmers' Income*, J. Exp. Agric. Int., 2026.
13. Judijanto, *Navigating Uncertainty: Palm Oil Sector Outlook for 2026*, Revista RegeO, 2026.
14. AGMARKNET Official Portal: https://agmarknet.gov.in/ & Open Government Data Platform India: https://www.data.gov.in/.
