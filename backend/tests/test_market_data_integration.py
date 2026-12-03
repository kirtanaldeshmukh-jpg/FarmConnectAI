from datetime import date
from unittest.mock import AsyncMock, MagicMock, patch
from app.core.security import hash_password
from app.models.catalogue import Crop, CropCategory
from app.models.engagement import Notification, PriceAlert
from app.models.market import DataSource
from app.models.user import User
from app.services import market_data_service


def test_market_providers_csv_fallback_msp_separation_and_alerts(client, db_session):
    # Setup category, crop, data sources, farmer with price alert, and admin
    cat = db_session.query(CropCategory).filter(CropCategory.slug == "mkt-int-cat").first()
    if not cat:
        cat = CropCategory(name="Mkt Int Cereals", slug="mkt-int-cat", display_order=20)
        db_session.add(cat)
        db_session.flush()

    crop = db_session.query(Crop).filter(Crop.slug == "mkt-int-paddy").first()
    if not crop:
        crop = Crop(
            category_id=cat.id,
            name="Paddy IntTest",
            slug="mkt-int-paddy",
            agmarknet_commodity_name="Paddy(Dhan)(Common)",
            description="Paddy test crop",
        )
        db_session.add(crop)
        db_session.flush()

    for key, name in [
        ("data_gov_agmarknet", "AGMARKNET via data.gov.in"),
        ("ceda_agmarknet", "AGMARKNET via CEDA Ashoka API"),
        ("official_csv_import", "AGMARKNET / Official CSV Import"),
    ]:
        if not db_session.query(DataSource).filter(DataSource.provider_key == key).first():
            db_session.add(DataSource(name=name, provider_key=key, is_official=True, is_active=True))

    admin = db_session.query(User).filter(User.email == "mktadmin@krishisetu.in").first()
    if not admin:
        admin = User(
            email="mktadmin@krishisetu.in",
            mobile_number="9000000666",
            password_hash=hash_password("MktAdmin@123"),
            full_name="Mkt Admin",
            role="admin",
            is_active=True,
            is_verified=True,
            preferred_language="en",
        )
        db_session.add(admin)

    farmer = db_session.query(User).filter(User.email == "mktfarmer@krishisetu.in").first()
    if not farmer:
        farmer = User(
            email="mktfarmer@krishisetu.in",
            mobile_number="9000000667",
            password_hash=hash_password("MktFarmer@123"),
            full_name="Mkt Farmer",
            role="farmer",
            is_active=True,
            is_verified=True,
            preferred_language="en",
        )
        db_session.add(farmer)
        db_session.flush()
        db_session.add(
            PriceAlert(
                user_id=farmer.id,
                crop_id=crop.id,
                target_price_per_quintal=2300.0,
                condition="above",
                alert_basis="actual_mandi_price",
                is_active=True,
            )
        )

    db_session.commit()

    admin_tok = client.post(
        "/api/v1/auth/login",
        json={"identifier": "mktadmin@krishisetu.in", "password": "MktAdmin@123"},
    ).json()["access_token"]
    farmer_tok = client.post(
        "/api/v1/auth/login",
        json={"identifier": "mktfarmer@krishisetu.in", "password": "MktFarmer@123"},
    ).json()["access_token"]
    admin_hdr = {"Authorization": f"Bearer {admin_tok}"}

    # 1. CSV template endpoint
    tpl = client.get("/api/v1/markets/sync/csv-template")
    assert tpl.status_code == 200
    assert "Modal_Price" in tpl.text and "Price_Type" in tpl.text

    # 2. Unconfigured CEDA provider honestly logs 'unavailable'
    ceda_res = client.post(
        "/api/v1/markets/sync/trigger",
        headers=admin_hdr,
        json={"provider_key": "ceda_agmarknet", "state": "Karnataka"},
    )
    assert ceda_res.status_code == 200
    assert ceda_res.json()["status"] == "unavailable"
    assert "CEDA_API_KEY" in ceda_res.json()["error_message"]

    # 3. Mocked data.gov.in API response when DATA_GOV_API_KEY is configured
    mock_payload = {
        "records": [
            {
                "state": "Karnataka",
                "district": "Mandya",
                "market": "Mandya APMC",
                "commodity": "Paddy(Dhan)(Common)",
                "variety": "Sona",
                "grade": "FAQ",
                "arrival_date": "01/12/2026",
                "min_price": "2200",
                "max_price": "2550",
                "modal_price": "2400",
            }
        ]
    }
    mock_resp = MagicMock(status_code=200)
    mock_resp.json.return_value = mock_payload
    mock_client_instance = AsyncMock()
    mock_client_instance.get.return_value = mock_resp
    mock_client_ctx = AsyncMock()
    mock_client_ctx.__aenter__.return_value = mock_client_instance

    with patch.object(market_data_service.settings, "DATA_GOV_API_KEY", "test-demo-key"), patch(
        "app.services.market_data_service.httpx.AsyncClient", return_value=mock_client_ctx
    ):
        sync_ok = client.post(
            "/api/v1/markets/sync/trigger",
            headers=admin_hdr,
            json={"provider_key": "data_gov_agmarknet", "state": "Karnataka"},
        )
    assert sync_ok.status_code == 200
    assert sync_ok.json()["status"] == "success"
    assert sync_ok.json()["records_inserted"] == 1

    # Verify farmer's actual-price alert triggered a notification!
    f_notifs = client.get(
        "/api/v1/engagement/notifications",
        headers={"Authorization": f"Bearer {farmer_tok}"},
    ).json()
    assert any(n["notification_type"] == "price_alert_actual" for n in f_notifs)

    # 4. Mocked data.gov.in 401 key rejection
    mock_401 = MagicMock(status_code=401)
    mock_client_401 = AsyncMock()
    mock_client_401.get.return_value = mock_401
    mock_ctx_401 = AsyncMock()
    mock_ctx_401.__aenter__.return_value = mock_client_401
    with patch.object(market_data_service.settings, "DATA_GOV_API_KEY", "bad-key"), patch(
        "app.services.market_data_service.httpx.AsyncClient", return_value=mock_ctx_401
    ):
        sync_401 = client.post(
            "/api/v1/markets/sync/trigger",
            headers=admin_hdr,
            json={"provider_key": "data_gov_agmarknet", "state": "Karnataka"},
        )
    assert sync_401.status_code == 200
    assert sync_401.json()["status"] == "failed"
    assert "401" in sync_401.json()["error_message"]

    # 5. CSV Import Fallback: separates MSP from mandi_modal and counts malformed rows
    csv_data = (
        "State,District,Market,Commodity,Variety,Grade,Arrival_Date,Min_Price,Max_Price,Modal_Price,Arrivals_Tonnes,Price_Type\n"
        "Karnataka,Mandya,Mandya APMC,Paddy(Dhan)(Common),Common,FAQ,2026-12-01,2300,2300,2300,0,msp\n"
        "Karnataka,Mandya,,Paddy(Dhan)(Common),Common,FAQ,bad-date,0,0,0,0,mandi_modal\n"
    ).encode("utf-8")
    csv_res = client.post(
        "/api/v1/markets/sync/import-csv",
        headers=admin_hdr,
        files={"file": ("msp_and_bad.csv", csv_data, "text/csv")},
        data={"source_label": "CACP MSP Official CSV"},
    )
    assert csv_res.status_code == 200
    assert csv_res.json()["records_inserted"] == 1
    assert csv_res.json()["records_failed"] == 1
    assert csv_res.json()["status"] == "partial"

    # Verify mandi_modal and msp remain strictly separated in /markets/prices
    mandi_only = client.get(
        "/api/v1/markets/prices",
        params={"commodity": "Paddy(Dhan)(Common)", "price_type": "mandi_modal"},
    ).json()
    msp_only = client.get(
        "/api/v1/markets/prices",
        params={"commodity": "Paddy(Dhan)(Common)", "price_type": "msp"},
    ).json()
    assert mandi_only["count"] == 1 and mandi_only["records"][0]["modal_price"] == 2400.0
    assert msp_only["count"] == 1 and msp_only["records"][0]["modal_price"] == 2300.0
    assert mandi_only["last_successful_sync_at"] is not None
