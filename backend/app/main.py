import asyncio
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from app.api.routes import admin, auth, catalogue, engagement, market, marketplace, ml, warehouses
from app.core.config import get_settings
from app.database.session import SessionLocal
from app.models.market import DataSource
from app.services.market_data_service import DataGovAgmarknetProvider, persist_market_records

settings = get_settings()


async def _periodic_market_sync_loop():
    """Configurable background synchronization for government market prices."""
    interval_seconds = max(3600, settings.MARKET_SYNC_INTERVAL_HOURS * 3600)
    while True:
        await asyncio.sleep(interval_seconds)
        if not settings.DATA_GOV_API_KEY.strip():
            continue
        db = SessionLocal()
        try:
            provider = DataGovAgmarknetProvider()
            source = (
                db.query(DataSource)
                .filter(DataSource.provider_key == provider.provider_key)
                .first()
            )
            if source:
                records, err = await provider.fetch_records(
                    state=settings.MARKET_SYNC_DEFAULT_STATE, limit=200
                )
                persist_market_records(
                    db=db,
                    data_source=source,
                    records=records,
                    sync_type="scheduled",
                    error_message=err,
                )
        finally:
            db.close()


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings.upload_path.mkdir(parents=True, exist_ok=True)
    sync_task = asyncio.create_task(_periodic_market_sync_loop())
    try:
        yield
    finally:
        sync_task.cancel()


app = FastAPI(
    title=settings.APP_NAME,
    description=(
        "REST API for Smart Farmer Market Linkage and Agricultural Price Prediction System "
        "(Karnataka initial focus, INR/quintal, Asia/Kolkata)."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/uploads", StaticFiles(directory=str(settings.upload_path)), name="uploads")

api_prefix = settings.API_V1_PREFIX
app.include_router(auth.router, prefix=api_prefix)
app.include_router(catalogue.router, prefix=api_prefix)
app.include_router(marketplace.router, prefix=api_prefix)
app.include_router(market.router, prefix=api_prefix)
app.include_router(ml.router, prefix=api_prefix)
app.include_router(engagement.router, prefix=api_prefix)
app.include_router(admin.router, prefix=api_prefix)
app.include_router(warehouses.router, prefix=api_prefix)


@app.get("/health", tags=["Health"])
def health_check():
    return {
        "status": "healthy",
        "app_name": settings.APP_NAME,
        "timezone": settings.TIMEZONE,
        "currency": settings.CURRENCY,
    }
