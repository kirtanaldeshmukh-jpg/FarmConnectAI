from datetime import date, timedelta
from io import BytesIO
from PIL import Image
from app.core.security import hash_password
from app.models.catalogue import Crop, CropCategory
from app.models.market import DataSource, Market
from app.models.user import User


def _make_png_bytes(color=(210, 40, 35)) -> bytes:
    buf = BytesIO()
    Image.new("RGB", (120, 120), color=color).save(buf, format="PNG")
    return buf.getvalue()


def test_health_endpoint(client):
    res = client.get("/health")
    assert res.status_code == 200
    assert res.json()["status"] == "healthy"


def test_full_auth_rbac_catalogue_marketplace_ml_flow(client, db_session):
    # Seed base category, crop, market, data source, and admin user for isolated test DB
    cat = CropCategory(name="Vegetables", slug="vegetables", display_order=1)
    db_session.add(cat)
    db_session.flush()

    crop = Crop(
        category_id=cat.id,
        name="Tomato",
        name_kn="ಟೊಮೆಟೊ",
        slug="tomato",
        agmarknet_commodity_name="Tomato",
        variety="Arka Rakshak",
        description="Fresh Karnataka tomato",
        standard_unit="INR/quintal",
        season="Year-round",
        harvest_months="May - Sep",
    )
    db_session.add(crop)

    mkt1 = Market(
        name="Kolar APMC",
        state="Karnataka",
        district="Kolar",
        latitude=13.1362,
        longitude=78.1291,
        enam_enabled=True,
    )
    mkt2 = Market(
        name="Hubballi APMC",
        state="Karnataka",
        district="Dharwad",
        latitude=15.3647,
        longitude=75.1240,
        enam_enabled=True,
    )
    db_session.add_all([mkt1, mkt2])
    db_session.add(
        DataSource(
            name="AGMARKNET Official CSV Import",
            provider_key="official_csv_import",
            is_official=True,
            is_active=True,
        )
    )
    admin_user = User(
        email="testadmin@krishisetu.in",
        mobile_number="9000000099",
        password_hash=hash_password("AdminPass@123"),
        full_name="Test Admin",
        role="admin",
        is_active=True,
        is_verified=True,
        preferred_language="en",
    )
    db_session.add(admin_user)
    db_session.commit()

    # 1. Farmer registration + password hashing verification
    res_f = client.post(
        "/api/v1/auth/register/farmer",
        json={
            "full_name": "Suresh Farmer",
            "mobile_number": "9845099887",
            "email": "suresh@farm.in",
            "password": "FarmerPass@123",
            "state": "Karnataka",
            "district": "Kolar",
            "village": "Malur",
            "farm_location": "Malur Road",
            "farm_size_acres": 3.5,
            "preferred_language": "en",
        },
    )
    assert res_f.status_code == 201
    farmer_token = res_f.json()["access_token"]
    farmer_refresh = res_f.json()["refresh_token"]
    db_farmer = db_session.query(User).filter(User.email == "suresh@farm.in").first()
    assert db_farmer.password_hash != "FarmerPass@123"

    # 2. Buyer registration
    res_b = client.post(
        "/api/v1/auth/register/buyer",
        json={
            "full_name": "Meena Buyer",
            "business_name": "Meena Agro Traders",
            "mobile_number": "9880099887",
            "email": "meena@buyer.in",
            "password": "BuyerPass@123",
            "business_location": "Yeshwanthpur APMC, Bengaluru",
            "state": "Karnataka",
            "district": "Bengaluru Urban",
            "buyer_type": "wholesaler",
        },
    )
    assert res_b.status_code == 201
    buyer_token = res_b.json()["access_token"]

    # 3. Admin login + refresh flow
    res_a = client.post(
        "/api/v1/auth/login",
        json={"identifier": "testadmin@krishisetu.in", "password": "AdminPass@123"},
    )
    assert res_a.status_code == 200
    admin_token = res_a.json()["access_token"]

    res_ref = client.post("/api/v1/auth/refresh", json={"refresh_token": farmer_refresh})
    assert res_ref.status_code == 200

    # 4. Strict RBAC: farmer cannot access admin stats or verify users
    assert (
        client.get("/api/v1/admin/stats", headers={"Authorization": f"Bearer {farmer_token}"}).status_code
        == 403
    )
    assert (
        client.post(
            "/api/v1/marketplace/listings",
            headers={"Authorization": f"Bearer {buyer_token}"},
            json={
                "crop_id": crop.id,
                "quantity_quintals": 10,
                "expected_price_per_quintal": 2000,
                "harvest_date": date.today().isoformat(),
                "district": "Kolar",
                "location_text": "Malur",
            },
        ).status_code
        == 403
    )

    # 5. Crop search & catalogue
    res_crops = client.get("/api/v1/catalogue/crops", params={"search": "Tom", "sort": "name_asc"})
    assert res_crops.status_code == 200
    assert len(res_crops.json()) == 1

    # 6. Admin crop image upload
    res_cimg = client.post(
        f"/api/v1/catalogue/crops/{crop.id}/images",
        headers={"Authorization": f"Bearer {admin_token}"},
        files={"file": ("tomato.png", _make_png_bytes(), "image/png")},
    )
    assert res_cimg.status_code == 201

    # 7. Farmer creates listing + uploads photo + generates QR traceability
    res_list = client.post(
        "/api/v1/marketplace/listings",
        headers={"Authorization": f"Bearer {farmer_token}"},
        json={
            "crop_id": crop.id,
            "quantity_quintals": 20,
            "expected_price_per_quintal": 2300,
            "quality_grade": "Grade A",
            "harvest_date": date.today().isoformat(),
            "district": "Kolar",
            "location_text": "Malur Farm Gate",
        },
    )
    assert res_list.status_code == 201
    listing_id = res_list.json()["id"]
    trace_code = res_list.json()["traceability"]["trace_code"]

    assert (
        client.get(f"/api/v1/marketplace/trace/{trace_code}").status_code == 200
    )

    res_limg = client.post(
        f"/api/v1/marketplace/listings/{listing_id}/images",
        headers={"Authorization": f"Bearer {farmer_token}"},
        files={"file": ("lot.png", _make_png_bytes(), "image/png")},
    )
    assert res_limg.status_code == 201

    # 8. Buyer enquiry -> Farmer counteroffer -> Farmer accept -> Order -> Confirm -> Complete -> Review
    res_enq = client.post(
        "/api/v1/marketplace/enquiries",
        headers={"Authorization": f"Bearer {buyer_token}"},
        json={
            "listing_id": listing_id,
            "requested_quantity_quintals": 10,
            "proposed_price_per_quintal": 2100,
            "message": "Offer 2100 for 10 qtl",
        },
    )
    assert res_enq.status_code == 201
    enq_id = res_enq.json()["id"]

    res_neg = client.post(
        f"/api/v1/marketplace/enquiries/{enq_id}/negotiate",
        headers={"Authorization": f"Bearer {farmer_token}"},
        json={
            "offer_price_per_quintal": 2200,
            "quantity_quintals": 10,
            "action_type": "accept",
            "message": "Accepted at 2200",
        },
    )
    assert res_neg.status_code == 200
    assert res_neg.json()["status"] == "accepted"

    res_ord = client.post(
        "/api/v1/marketplace/orders",
        headers={"Authorization": f"Bearer {buyer_token}"},
        json={"enquiry_id": enq_id, "delivery_location": "Yeshwanthpur APMC"},
    )
    assert res_ord.status_code == 201
    order_id = res_ord.json()["id"]
    assert res_ord.json()["status"] == "pending_farmer_confirmation"

    res_conf = client.put(
        f"/api/v1/marketplace/orders/{order_id}/status",
        headers={"Authorization": f"Bearer {farmer_token}"},
        json={"status": "confirmed"},
    )
    assert res_conf.status_code == 200
    assert res_conf.json()["status"] == "confirmed"

    # Available quantity on listing reduced from 20 -> 10
    res_check = client.get(f"/api/v1/marketplace/listings/{listing_id}")
    assert res_check.json()["available_quantity_quintals"] == 10.0

    res_comp = client.put(
        f"/api/v1/marketplace/orders/{order_id}/status",
        headers={"Authorization": f"Bearer {buyer_token}"},
        json={"status": "completed"},
    )
    assert res_comp.status_code == 200

    res_rev = client.post(
        "/api/v1/marketplace/reviews",
        headers={"Authorization": f"Bearer {buyer_token}"},
        json={"order_id": order_id, "rating": 5, "comment": "Great quality"},
    )
    assert res_rev.status_code == 201

    # 9. Price prediction insufficient-data check before importing history
    res_pred_empty = client.get("/api/v1/ml/predict", params={"commodity": "Tomato"})
    assert res_pred_empty.status_code == 200
    assert res_pred_empty.json()["status"] == "insufficient_data"

    # 10. CSV Market Data import + Duplicate detection
    csv_lines = ["State,District,Market,Commodity,Variety,Arrival_Date,Min_Price,Max_Price,Modal_Price,Arrivals_Tonnes"]
    start_d = date.today() - timedelta(days=65)
    for i in range(60):
        d = (start_d + timedelta(days=i)).strftime("%d/%m/%Y")
        p_kolar = 2000 + (i % 10) * 40 + i * 3
        p_hub = 2250 + (i % 8) * 35 + i * 2
        csv_lines.append(f"Karnataka,Kolar,Kolar APMC,Tomato,Hybrid,{d},{p_kolar-200},{p_kolar+200},{p_kolar},45.5")
        csv_lines.append(f"Karnataka,Dharwad,Hubballi APMC,Tomato,Hybrid,{d},{p_hub-200},{p_hub+200},{p_hub},30.0")
    csv_bytes = "\n".join(csv_lines).encode("utf-8")

    res_csv = client.post(
        "/api/v1/markets/sync/import-csv",
        headers={"Authorization": f"Bearer {admin_token}"},
        files={"file": ("agmarknet_test.csv", csv_bytes, "text/csv")},
        data={"source_label": "AGMARKNET Test CSV"},
    )
    assert res_csv.status_code == 200
    assert res_csv.json()["records_inserted"] == 120

    # Re-importing same CSV skips duplicates
    res_csv_dup = client.post(
        "/api/v1/markets/sync/import-csv",
        headers={"Authorization": f"Bearer {admin_token}"},
        files={"file": ("agmarknet_test.csv", csv_bytes, "text/csv")},
    )
    assert res_csv_dup.json()["records_skipped_duplicate"] == 120

    # 11. Train ML models & generate 7-day forecast
    res_train = client.post(
        "/api/v1/ml/train",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={"commodity_name": "Tomato", "horizon_days": 7},
    )
    assert res_train.status_code == 200
    assert res_train.json()["rmse"] >= 0

    res_pred = client.get("/api/v1/ml/predict", params={"commodity": "Tomato", "horizon_days": 7})
    assert res_pred.status_code == 200
    assert res_pred.json()["status"] == "ok"
    assert len(res_pred.json()["forecasts"]) == 7

    # 12. Market recommendation & transport cost calculator
    res_rec = client.post(
        "/api/v1/markets/recommend",
        json={
            "crop_id": crop.id,
            "quantity_quintals": 20,
            "origin_latitude": 13.1362,
            "origin_longitude": 78.1291,
            "transport_cost_per_km_per_quintal": 2.5,
            "loading_handling_cost_inr": 500,
            "other_expenses_inr": 100,
        },
    )
    assert res_rec.status_code == 200
    recs = res_rec.json()["recommendations"]
    assert len(recs) == 2
    assert recs[0]["market_name"] == "Kolar APMC"  # Net revenue higher nearby despite lower modal price!

    res_calc = client.post(
        "/api/v1/markets/transport-calculator",
        json={
            "distance_km": 100,
            "vehicle_type": "Mini Truck",
            "quantity_quintals": 20,
            "cost_per_km_inr": 25,
            "loading_unloading_inr": 500,
            "toll_and_other_inr": 100,
        },
    )
    assert res_calc.status_code == 200
    assert res_calc.json()["total_transport_cost_inr"] == 3100.0

    # 13. AI Crop ID & Quality Grading prototype
    res_id = client.post(
        "/api/v1/ml/identify-crop",
        files={"file": ("tomato.png", _make_png_bytes((205, 45, 40)), "image/png")},
    )
    assert res_id.status_code == 200
    assert res_id.json()["requires_user_confirmation"] is True

    res_gr = client.post(
        "/api/v1/ml/grade-quality",
        files={"file": ("tomato.png", _make_png_bytes((205, 45, 40)), "image/png")},
    )
    assert res_gr.status_code == 200
    assert res_gr.json()["manual_override_allowed"] is True

    # 14. Group selling & Price alert
    res_grp = client.post(
        "/api/v1/engagement/group-selling",
        headers={"Authorization": f"Bearer {farmer_token}"},
        json={
            "crop_id": crop.id,
            "title": "Malur Tomato Pool",
            "district": "Kolar",
            "target_quantity_quintals": 100,
            "initial_contribution_quintals": 30,
            "asking_price_per_quintal": 2200,
        },
    )
    assert res_grp.status_code == 201

    res_alert = client.post(
        "/api/v1/engagement/price-alerts",
        headers={"Authorization": f"Bearer {farmer_token}"},
        json={
            "crop_id": crop.id,
            "target_price_per_quintal": 2500,
            "condition": "above",
            "alert_basis": "actual_mandi_price",
        },
    )
    assert res_alert.status_code == 201
