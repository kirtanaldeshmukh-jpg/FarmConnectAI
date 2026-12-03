from datetime import date, timedelta
import math
from unittest.mock import AsyncMock, patch

from app.core.security import hash_password
from app.models.catalogue import Crop, CropCategory
from app.models.market import DataSource, Market, MarketPrice
from app.models.ml_models import ModelVersion, Prediction
from app.models.user import User


def _seed_ml_fixtures(db_session):
    cat = db_session.query(CropCategory).filter(CropCategory.slug == "ml-test-cat").first()
    if not cat:
        cat = CropCategory(name="ML Test Crops", slug="ml-test-cat", display_order=91)
        db_session.add(cat)
        db_session.flush()

    crop_big = db_session.query(Crop).filter(Crop.slug == "mltest-tomato").first()
    if not crop_big:
        crop_big = Crop(
            category_id=cat.id,
            name="MLTestTomato",
            slug="mltest-tomato",
            agmarknet_commodity_name="MLTestTomato",
            description="Test commodity for ML validation",
        )
        db_session.add(crop_big)
        db_session.flush()

    crop_small = db_session.query(Crop).filter(Crop.slug == "mltest-small").first()
    if not crop_small:
        crop_small = Crop(
            category_id=cat.id,
            name="MLTestSmall",
            slug="mltest-small",
            agmarknet_commodity_name="MLTestSmall",
            description="Short series test commodity",
        )
        db_session.add(crop_small)
        db_session.flush()

    ds = db_session.query(DataSource).filter(DataSource.provider_key == "ml_test_source").first()
    if not ds:
        ds = DataSource(
            name="ML Test Historical Source",
            provider_key="ml_test_source",
            is_official=True,
            is_active=True,
        )
        db_session.add(ds)
        db_session.flush()

    market = (
        db_session.query(Market)
        .filter(Market.name == "MLTest APMC", Market.district == "Kolar", Market.state == "Karnataka")
        .first()
    )
    if not market:
        market = Market(
            name="MLTest APMC",
            district="Kolar",
            state="Karnataka",
            market_type="APMC Mandi",
            latitude=13.1362,
            longitude=78.1291,
        )
        db_session.add(market)
        db_session.flush()

    admin = db_session.query(User).filter(User.email == "mladmin@krishisetu.in").first()
    if not admin:
        admin = User(
            email="mladmin@krishisetu.in",
            mobile_number="9000000881",
            password_hash=hash_password("MlAdmin@123"),
            full_name="ML Admin",
            role="admin",
            is_active=True,
            is_verified=True,
            preferred_language="en",
        )
        db_session.add(admin)

    farmer = db_session.query(User).filter(User.email == "mlfarmer@krishisetu.in").first()
    if not farmer:
        farmer = User(
            email="mlfarmer@krishisetu.in",
            mobile_number="9000000882",
            password_hash=hash_password("MlFarmer@123"),
            full_name="ML Farmer",
            role="farmer",
            is_active=True,
            is_verified=True,
            preferred_language="en",
        )
        db_session.add(farmer)

    db_session.flush()

    # Seed 140 consecutive daily observations for MLTestTomato (sufficient for 7d and 30d forecasts)
    existing_big = (
        db_session.query(MarketPrice.id)
        .filter(MarketPrice.commodity_name == "MLTestTomato")
        .count()
    )
    if existing_big == 0:
        start_d = date.today() - timedelta(days=139)
        for i in range(140):
            d = start_d + timedelta(days=i)
            modal = round(2000.0 + 250.0 * math.sin(i / 7.0) + 2.5 * i, 2)
            db_session.add(
                MarketPrice(
                    crop_id=crop_big.id,
                    market_id=market.id,
                    data_source_id=ds.id,
                    commodity_name="MLTestTomato",
                    variety="Hybrid",
                    state="Karnataka",
                    district="Kolar",
                    market_name="MLTest APMC",
                    arrival_date=d,
                    min_price=modal - 150.0,
                    max_price=modal + 150.0,
                    modal_price=modal,
                    price_unit="INR/quintal",
                    arrival_quantity_tonnes=120.0 + (i % 15) * 4.0,
                    price_type="mandi_modal",
                    source_name="ML Test Historical Archive",
                    is_official=True,
                )
            )

    # Seed only 60 consecutive days for MLTestSmall (enough for 7d >= 45, insufficient for 30d < 120)
    existing_small = (
        db_session.query(MarketPrice.id)
        .filter(MarketPrice.commodity_name == "MLTestSmall")
        .count()
    )
    if existing_small == 0:
        start_small = date.today() - timedelta(days=59)
        for i in range(60):
            d = start_small + timedelta(days=i)
            modal = round(1600.0 + 80.0 * math.cos(i / 5.0), 2)
            db_session.add(
                MarketPrice(
                    crop_id=crop_small.id,
                    market_id=market.id,
                    data_source_id=ds.id,
                    commodity_name="MLTestSmall",
                    variety="Local",
                    state="Karnataka",
                    district="Kolar",
                    market_name="MLTest APMC",
                    arrival_date=d,
                    min_price=modal - 100.0,
                    max_price=modal + 100.0,
                    modal_price=modal,
                    price_unit="INR/quintal",
                    arrival_quantity_tonnes=50.0,
                    price_type="mandi_modal",
                    source_name="ML Test Historical Archive",
                    is_official=True,
                )
            )

    db_session.commit()


def test_ml_training_comparison_walk_forward_and_insufficient_data_guards(client, db_session):
    _seed_ml_fixtures(db_session)

    admin_login = client.post(
        "/api/v1/auth/login",
        json={"identifier": "mladmin@krishisetu.in", "password": "MlAdmin@123"},
    )
    assert admin_login.status_code == 200
    admin_headers = {"Authorization": f"Bearer {admin_login.json()['access_token']}"}

    farmer_login = client.post(
        "/api/v1/auth/login",
        json={"identifier": "mlfarmer@krishisetu.in", "password": "MlFarmer@123"},
    )
    assert farmer_login.status_code == 200
    farmer_headers = {"Authorization": f"Bearer {farmer_login.json()['access_token']}"}

    # 1. RBAC guard: farmer cannot trigger model retraining
    forbidden_resp = client.post(
        "/api/v1/ml/train",
        json={"commodity_name": "MLTestTomato", "horizon_days": 7},
        headers=farmer_headers,
    )
    assert forbidden_resp.status_code == 403

    # 2. Admin trains 3 models (LinearRegression, RandomForestRegressor, XGBoostRegressor)
    train_resp = client.post(
        "/api/v1/ml/train",
        json={"commodity_name": "MLTestTomato", "market_name": "MLTest APMC", "horizon_days": 7},
        headers=admin_headers,
    )
    assert train_resp.status_code == 200, train_resp.text
    mv_data = train_resp.json()
    assert mv_data["commodity_name"] == "MLTestTomato"
    assert mv_data["model_name"] in {"LinearRegression", "RandomForestRegressor", "XGBoostRegressor"}
    assert mv_data["validation_method"] == "time_ordered_80_20_chronological"
    assert mv_data["training_rows"] > 0 and mv_data["validation_rows"] > 0
    assert mv_data["train_start_date"] < mv_data["train_end_date"]

    # Verify /ml/models returns the persisted active model
    models_resp = client.get("/api/v1/ml/models")
    assert models_resp.status_code == 200
    assert any(m["commodity_name"] == "MLTestTomato" and m["is_active"] for m in models_resp.json())

    # 3. Forecast prediction & 3-model comparison metrics (with mocked weather call)
    mock_weather = {
        "available": True,
        "district": "Kolar",
        "temperature_c": 26.5,
        "humidity_pct": 62,
        "forecast_7d_rain_mm": 12.0,
        "advisory": "Normal seasonal weather context.",
        "provider": "Open-Meteo",
    }
    with patch("app.api.routes.ml.fetch_weather_insights", new=AsyncMock(return_value=mock_weather)):
        pred_resp = client.get(
            "/api/v1/ml/predict",
            params={"commodity": "MLTestTomato", "market_name": "MLTest APMC", "horizon_days": 7, "district": "Kolar"},
        )
        assert pred_resp.status_code == 200, pred_resp.text
        pdata = pred_resp.json()
        assert pdata["status"] == "ok"
        assert len(pdata["forecasts"]) == 7

        last_actual = date.fromisoformat(pdata["last_actual_date"])
        for idx, pt in enumerate(pdata["forecasts"], start=1):
            assert date.fromisoformat(pt["target_date"]) == last_actual + timedelta(days=idx)
            assert pt["lower_bound"] <= pt["predicted_price"] <= pt["upper_bound"]

        metrics = pdata["evaluation_metrics"]
        assert metrics["train_start_date"] < metrics["train_end_date"]
        comp = metrics["model_comparison"]
        assert set(comp.keys()) == {"LinearRegression", "RandomForestRegressor", "XGBoostRegressor"}
        for m_name, m_vals in comp.items():
            assert m_vals["mae"] >= 0
            assert m_vals["rmse"] >= 0
            assert m_vals["mape"] >= 0
            assert m_vals["smape"] >= 0
            assert m_vals["walk_forward_rmse"] is not None and m_vals["walk_forward_rmse"] >= 0

        # Verify Prediction rows were persisted in PostgreSQL
        saved_preds = (
            db_session.query(Prediction)
            .filter(Prediction.commodity_name == "MLTestTomato")
            .count()
        )
        assert saved_preds == 7

        # 4. Honest insufficient-data guards (never fabricates predictions)
        no_data_resp = client.get(
            "/api/v1/ml/predict",
            params={"commodity": "MLTestNonexistent", "horizon_days": 7},
        )
        assert no_data_resp.status_code == 200
        assert no_data_resp.json()["status"] == "insufficient_data"
        assert no_data_resp.json()["forecasts"] == []
        assert no_data_resp.json()["insufficient_data_reason"]

        too_short_30d_resp = client.get(
            "/api/v1/ml/predict",
            params={"commodity": "MLTestSmall", "horizon_days": 30},
        )
        assert too_short_30d_resp.status_code == 200
        assert too_short_30d_resp.json()["status"] == "insufficient_data_for_horizon"
        assert too_short_30d_resp.json()["forecasts"] == []
        assert "30-day forecast" in (too_short_30d_resp.json()["insufficient_data_reason"] or "")

        # 5. Stale historical archive guard: 2017 dataset must NEVER return 2017 target dates
        cat = db_session.query(CropCategory).filter(CropCategory.slug == "ml-test-cat").first()
        stale_crop = db_session.query(Crop).filter(Crop.slug == "mltest-stale-2017").first()
        if not stale_crop:
            stale_crop = Crop(
                category_id=cat.id,
                name="MLTestStale2017",
                slug="mltest-stale-2017",
                agmarknet_commodity_name="MLTestStale2017",
                description="2017 stale archive fixture",
            )
            db_session.add(stale_crop)
            db_session.flush()
            mkt = db_session.query(Market).filter(Market.name == "MLTest APMC").first()
            ds = db_session.query(DataSource).filter(DataSource.provider_key == "ml_test_source").first()
            for i in range(60):
                d = date(2017, 4, 22) + timedelta(days=i)
                db_session.add(
                    MarketPrice(
                        crop_id=stale_crop.id,
                        market_id=mkt.id,
                        data_source_id=ds.id,
                        commodity_name="MLTestStale2017",
                        variety="FAQ",
                        state="Karnataka",
                        district="Kolar",
                        market_name="MLTest APMC",
                        arrival_date=d,
                        min_price=5800.0,
                        max_price=6400.0,
                        modal_price=6300.0,
                        price_unit="INR/quintal",
                        price_type="mandi_modal",
                        source_name="AGMARKNET 2017 Archive",
                        is_official=True,
                    )
                )
            db_session.commit()

        train_stale = client.post(
            "/api/v1/ml/train",
            json={"commodity_name": "MLTestStale2017", "market_name": "MLTest APMC", "horizon_days": 7},
            headers=admin_headers,
        )
        assert train_stale.status_code == 200, train_stale.text
        stale_pred = client.get(
            "/api/v1/ml/predict",
            params={"commodity": "MLTestStale2017", "market_name": "MLTest APMC", "horizon_days": 7},
        )
        assert stale_pred.status_code == 200
        sp = stale_pred.json()
        assert sp["status"] == "stale_historical_data"
        assert sp["forecasts"] == []
        assert sp["last_actual_date"] == "2017-06-20"
        assert "Forecast unavailable" in (sp["insufficient_data_reason"] or "")
