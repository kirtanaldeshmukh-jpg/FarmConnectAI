from datetime import date, timedelta
from app.core.security import hash_password
from app.models.catalogue import Crop, CropCategory
from app.models.market import DataSource
from app.models.user import User


def test_security_privacy_and_honest_data_guards(client, db_session):
    cat = CropCategory(name="Cereals", slug="cereals-test", display_order=1)
    db_session.add(cat)
    db_session.flush()

    crop = Crop(
        category_id=cat.id,
        name="Finger Millet SecTest",
        slug="ragi-sectest",
        agmarknet_commodity_name="Ragi SecTest",
        description="Finger millet",
    )
    db_session.add(crop)

    db_session.add(
        DataSource(
            name="AGMARKNET via data.gov.in",
            provider_key="data_gov_agmarknet",
            is_official=True,
            is_active=True,
        )
    )
    admin = User(
        email="secadmin@krishisetu.in",
        mobile_number="9000000888",
        password_hash=hash_password("SecAdmin@123"),
        full_name="Sec Admin",
        role="admin",
        is_active=True,
        is_verified=True,
        preferred_language="en",
    )
    db_session.add(admin)
    db_session.commit()

    # Register Farmer A & Farmer B
    f_a = client.post(
        "/api/v1/auth/register/farmer",
        json={
            "full_name": "Farmer A",
            "mobile_number": "9111111111",
            "email": "farmera@test.in",
            "password": "Password@123",
            "district": "Kolar",
            "village": "V1",
            "farm_location": "Loc1",
            "farm_size_acres": 2.0,
        },
    )
    assert f_a.status_code == 201
    tok_a = f_a.json()["access_token"]

    # Duplicate email conflict
    dup = client.post(
        "/api/v1/auth/register/farmer",
        json={
            "full_name": "Farmer Dup",
            "mobile_number": "9222222222",
            "email": "farmera@test.in",
            "password": "Password@123",
            "district": "Kolar",
            "village": "V1",
            "farm_location": "Loc1",
            "farm_size_acres": 2.0,
        },
    )
    assert dup.status_code == 409

    # Wrong password returns 401
    bad_pw = client.post(
        "/api/v1/auth/login",
        json={"identifier": "farmera@test.in", "password": "WrongPassword"},
    )
    assert bad_pw.status_code == 401

    f_b = client.post(
        "/api/v1/auth/register/farmer",
        json={
            "full_name": "Farmer B",
            "mobile_number": "9333333333",
            "email": "farmerb@test.in",
            "password": "Password@123",
            "district": "Mysuru",
            "village": "V2",
            "farm_location": "Loc2",
            "farm_size_acres": 3.0,
        },
    )
    tok_b = f_b.json()["access_token"]

    # Farmer A creates listing; Farmer B cannot edit it (403)
    lst = client.post(
        "/api/v1/marketplace/listings",
        headers={"Authorization": f"Bearer {tok_a}"},
        json={
            "crop_id": crop.id,
            "quantity_quintals": 15,
            "expected_price_per_quintal": 3300,
            "harvest_date": date.today().isoformat(),
            "district": "Kolar",
            "location_text": "Loc1",
        },
    )
    lid = lst.json()["id"]
    forbidden_edit = client.put(
        f"/api/v1/marketplace/listings/{lid}",
        headers={"Authorization": f"Bearer {tok_b}"},
        json={"expected_price_per_quintal": 1000},
    )
    assert forbidden_edit.status_code == 403

    # Admin sync without DATA_GOV_API_KEY reports 'unavailable' honestly
    admin_tok = client.post(
        "/api/v1/auth/login",
        json={"identifier": "secadmin@krishisetu.in", "password": "SecAdmin@123"},
    ).json()["access_token"]

    sync_res = client.post(
        "/api/v1/markets/sync/trigger",
        headers={"Authorization": f"Bearer {admin_tok}"},
        json={"state": "Karnataka"},
    )
    assert sync_res.status_code == 200
    assert sync_res.json()["status"] == "unavailable"
    assert sync_res.json()["records_inserted"] == 0

    # Empty market prices returns available=False
    mp_res = client.get("/api/v1/markets/prices", params={"commodity": "Ragi SecTest"})
    assert mp_res.status_code == 200
    assert mp_res.json()["available"] is False

    # Admin verifies Farmer A and checks reports
    fa_id = f_a.json()["user"]["id"]
    ver_res = client.put(
        f"/api/v1/admin/users/{fa_id}/verify",
        headers={"Authorization": f"Bearer {admin_tok}"},
        json={"verification_status": "verified"},
    )
    assert ver_res.status_code == 200
    assert ver_res.json()["is_verified"] is True

    rep_res = client.get("/api/v1/admin/reports", headers={"Authorization": f"Bearer {admin_tok}"})
    assert rep_res.status_code == 200

    # Demand insights returns platform signals cleanly
    dem_res = client.get("/api/v1/ml/demand-insights")
    assert dem_res.status_code == 200
    assert len(dem_res.json()) >= 1


def test_smtp_email_notification_toggle(monkeypatch):
    from unittest.mock import MagicMock, patch
    from app.services import email_service

    # Disabled by default -> returns False cleanly without attempting SMTP connection
    monkeypatch.setattr(email_service.settings, "SMTP_ENABLED", False)
    assert email_service.send_email_notification("farmer@example.com", "Test", "Body") is False

    # Enabled with SMTP_HOST -> invokes smtplib.SMTP
    monkeypatch.setattr(email_service.settings, "SMTP_ENABLED", True)
    monkeypatch.setattr(email_service.settings, "SMTP_HOST", "smtp.example.local")
    monkeypatch.setattr(email_service.settings, "SMTP_PORT", 587)
    monkeypatch.setattr(email_service.settings, "SMTP_USER", "")
    monkeypatch.setattr(email_service.settings, "SMTP_PASSWORD", "")

    mock_smtp_cls = MagicMock()
    with patch("app.services.email_service.smtplib.SMTP", mock_smtp_cls):
        ok = email_service.send_email_notification("farmer@example.com", "Price Alert", "Tomato crossed target")
        assert ok is True
        mock_smtp_cls.assert_called_once_with("smtp.example.local", 587, timeout=10)


def test_production_secret_key_validation():
    import pytest
    from app.core.config import Settings

    with pytest.raises(ValueError, match="SECRET_KEY"):
        Settings(APP_ENV="production", SECRET_KEY="dev-secret-key-please-change-in-production-min-32-chars")
