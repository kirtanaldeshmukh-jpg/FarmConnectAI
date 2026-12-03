from datetime import date
from app.core.security import hash_password
from app.models import (
    Crop,
    CropCategory,
    DataSource,
    Market,
    MarketPrice,
    User,
    Warehouse,
)


def _register_and_login(client, email: str, password: str, role: str, district: str = "Kalaburagi"):
    if role == "admin":
        # Create admin directly in caller via db_session
        r = client.post("/api/v1/auth/login", json={"identifier": email, "password": password})
        return r.json()["access_token"]
    endpoint = "/api/v1/auth/register/farmer" if role == "farmer" else "/api/v1/auth/register/buyer"
    payload = {
        "email": email,
        "mobile_number": "9900112233" if role == "farmer" else "9900114455",
        "password": password,
        "full_name": f"Test {role.title()}",
        "district": district,
        "preferred_language": "en",
    }
    if role == "farmer":
        payload["village"] = "Sedam Road"
        payload["farm_location"] = "Sedam Road Plot 10"
        payload["farm_size_acres"] = 4.5
    else:
        payload["business_name"] = "Kalaburagi Dal Mills"
        payload["business_location"] = "Nehru Gunj, Kalaburagi"
        payload["buyer_type"] = "processor"
    reg = client.post(endpoint, json=payload)
    assert reg.status_code in (200, 201), reg.text
    login = client.post("/api/v1/auth/login", json={"identifier": email, "password": password})
    assert login.status_code == 200, login.text
    return login.json()["access_token"]


def test_dynamic_commodities_aliases_and_unmapped_markets(client, db_session):
    cat = db_session.query(CropCategory).filter(CropCategory.slug == "upg-oilseeds").first()
    if not cat:
        cat = CropCategory(name="Upgrade Oilseeds", slug="upg-oilseeds", display_order=90)
        db_session.add(cat)
        db_session.flush()

    soy = db_session.query(Crop).filter(Crop.name == "Soybean").first()
    if not soy:
        soy = Crop(
            category_id=cat.id,
            name="Soybean",
            slug="soybean-upg",
            agmarknet_commodity_name="Soyabean",
            description="Oilseed crop",
        )
        db_session.add(soy)
        db_session.flush()

    gg = db_session.query(Crop).filter(Crop.name == "Green Gram").first()
    if not gg:
        gg = Crop(
            category_id=cat.id,
            name="Green Gram",
            slug="green-gram-upg",
            agmarknet_commodity_name="Green Gram (Moong)(Whole)",
            description="Pulse crop",
        )
        db_session.add(gg)
        db_session.flush()

    ds = db_session.query(DataSource).filter(DataSource.provider_key == "upg_test_src").first()
    if not ds:
        ds = DataSource(
            name="Test Govt Archive",
            provider_key="upg_test_src",
            is_official=True,
            is_active=True,
        )
        db_session.add(ds)
        db_session.flush()

    m_mapped = Market(
        name="Bidar Soybean Yard",
        district="Bidar",
        state="Karnataka",
        latitude=17.9104,
        longitude=77.5199,
    )
    m_unmapped = Market(
        name="Bhalki Unmapped APMC",
        district="Bidar",
        state="Karnataka",
        latitude=None,
        longitude=None,
    )
    db_session.add_all([m_mapped, m_unmapped])
    db_session.flush()

    db_session.add_all(
        [
            MarketPrice(
                crop_id=soy.id,
                market_id=m_mapped.id,
                data_source_id=ds.id,
                commodity_name="Soybean",
                state="Karnataka",
                district="Bidar",
                market_name="Bidar Soybean Yard",
                arrival_date=date(2017, 6, 22),
                min_price=2800.0,
                max_price=3150.0,
                modal_price=3000.0,
                price_unit="INR/quintal",
                price_type="mandi_modal",
                source_name="AGMARKNET Archive",
                is_official=True,
            ),
            MarketPrice(
                crop_id=soy.id,
                market_id=m_unmapped.id,
                data_source_id=ds.id,
                commodity_name="Soybean",
                state="Karnataka",
                district="Bidar",
                market_name="Bhalki Unmapped APMC",
                arrival_date=date(2017, 6, 21),
                min_price=2900.0,
                max_price=3200.0,
                modal_price=3100.0,
                price_unit="INR/quintal",
                price_type="mandi_modal",
                source_name="AGMARKNET Archive",
                is_official=True,
            ),
            MarketPrice(
                crop_id=gg.id,
                market_id=m_mapped.id,
                data_source_id=ds.id,
                commodity_name="Green Gram",
                state="Karnataka",
                district="Bidar",
                market_name="Bidar Soybean Yard",
                arrival_date=date(2017, 6, 21),
                min_price=4800.0,
                max_price=5300.0,
                modal_price=5100.0,
                price_unit="INR/quintal",
                price_type="mandi_modal",
                source_name="AGMARKNET Archive",
                is_official=True,
            ),
        ]
    )
    db_session.commit()

    # Dynamic commodities endpoint returns Soybean & Green Gram with date span
    comm_res = client.get("/api/v1/markets/commodities")
    assert comm_res.status_code == 200
    commodities = {c["commodity_name"]: c for c in comm_res.json()}
    assert "Soybean" in commodities
    assert commodities["Soybean"]["record_count"] >= 2

    # Synonym lookup: "Moong" matches "Green Gram"
    moong_res = client.get("/api/v1/markets/prices", params={"commodity": "Moong"})
    assert moong_res.status_code == 200
    moong_data = moong_res.json()
    assert moong_data["available"] is True
    assert len(moong_data["records"]) >= 1
    assert moong_data["records"][0]["commodity_name"] == "Green Gram"

    # Market recommendation via synonym "Soyabean" returns both mapped + unmapped markets
    rec1 = client.post(
        "/api/v1/markets/recommend",
        json={
            "commodity_name": "Soyabean",
            "origin_latitude": 17.3297,
            "origin_longitude": 76.8343,
            "quantity_quintals": 10,
            "transport_cost_per_km_per_quintal": 0.65,
            "loading_handling_cost_inr": 500,
        },
    )
    assert rec1.status_code == 200, rec1.text
    d1 = rec1.json()
    assert len(d1["recommendations"]) >= 1
    assert d1["skipped_missing_coordinates_count"] >= 1
    assert any(u["market_name"] == "Bhalki Unmapped APMC" for u in d1["unmapped_markets"])

    # Recalculates when inputs change
    rec2 = client.post(
        "/api/v1/markets/recommend",
        json={
            "commodity_name": "Soybean",
            "origin_latitude": 17.3297,
            "origin_longitude": 76.8343,
            "quantity_quintals": 25,
            "transport_cost_per_km_per_quintal": 1.1,
            "loading_handling_cost_inr": 1000,
        },
    )
    assert rec2.status_code == 200
    d2 = rec2.json()
    assert (
        d2["recommendations"][0]["estimated_net_revenue_inr"]
        != d1["recommendations"][0]["estimated_net_revenue_inr"]
    )


def test_warehouses_kalaburagi_filters_booking_and_audit_logs(client, db_session):
    admin = db_session.query(User).filter(User.email == "upg_admin@krishisetu.in").first()
    if not admin:
        admin = User(
            email="upg_admin@krishisetu.in",
            mobile_number="9000998877",
            password_hash=hash_password("Admin@1234"),
            full_name="Upgrade Admin",
            role="admin",
            is_active=True,
            is_verified=True,
        )
        db_session.add(admin)

    w1 = Warehouse(
        name="Central Warehouse, Gulbarga-I (Nehru Gunj)",
        operator_name="Central Warehousing Corporation (CWC)",
        ownership_type="government",
        storage_type="cwc",
        address="Nehru Gunj, Kalaburagi",
        district="Kalaburagi",
        taluk="Kalaburagi",
        state="Karnataka",
        latitude=17.34927,
        longitude=76.84192,
        capacity_mt=None,
        source_of_information="CWC Karnataka Directory + OSM Nominatim",
        verification_status="verified",
        public_booking_confirmed=False,
    )
    w2 = Warehouse(
        name="KSWC / Government Grain Warehouse, Aland",
        operator_name="KSWC",
        ownership_type="government",
        storage_type="kswc",
        address="Aland Town, Kalaburagi District",
        district="Kalaburagi",
        taluk="Aland",
        state="Karnataka",
        latitude=17.56327,
        longitude=76.56785,
        capacity_mt=15568.0,
        source_of_information="KSWC Annual Report",
        verification_status="verified",
        public_booking_confirmed=False,
    )
    w3 = Warehouse(
        name="KSWC Nalwar / Chittapur Godown",
        operator_name="KSWC",
        ownership_type="government",
        storage_type="kswc",
        address="Nalwar Road, Chittapur Taluk",
        district="Kalaburagi",
        taluk="Chittapur",
        state="Karnataka",
        latitude=None,
        longitude=None,
        capacity_mt=6500.0,
        source_of_information="KSWC Warehouse Directory",
        verification_status="verified",
        public_booking_confirmed=False,
    )
    db_session.add_all([w1, w2, w3])
    db_session.commit()

    # Kalaburagi query + distance sorting leaves un-geocoded facility with distance_km = None
    res_kal = client.get(
        "/api/v1/warehouses/",
        params={"district": "Kalaburagi", "origin_lat": 17.3297, "origin_lon": 76.8343},
    )
    assert res_kal.status_code == 200
    items = res_kal.json()
    assert len(items) == 3
    assert items[0]["name"] == "Central Warehouse, Gulbarga-I (Nehru Gunj)"
    assert items[0]["distance_km"] is not None
    chittapur_row = [w for w in items if w["taluk"] == "Chittapur"][0]
    assert chittapur_row["distance_km"] is None

    # Taluk search for Aland and Chittapur
    assert len(client.get("/api/v1/warehouses/", params={"taluk": "Aland"}).json()) == 1
    assert len(client.get("/api/v1/warehouses/", params={"taluk": "Chittapur"}).json()) == 1

    farmer_tok = _register_and_login(client, "upg_farmer@krishisetu.in", "Farmer@1234", "farmer")
    buyer_tok = _register_and_login(client, "upg_buyer@krishisetu.in", "Buyer@1234", "buyer")
    admin_tok = _register_and_login(client, "upg_admin@krishisetu.in", "Admin@1234", "admin")

    # Farmer cannot create warehouses (RBAC 403)
    rbac = client.post(
        "/api/v1/warehouses/",
        headers={"Authorization": f"Bearer {farmer_tok}"},
        json={
            "name": "Unauthorized Godown",
            "operator_name": "Self",
            "ownership_type": "private",
            "storage_type": "private",
            "address": "Kalaburagi",
            "district": "Kalaburagi",
            "source_of_information": "Self test",
        },
    )
    assert rbac.status_code == 403

    # Farmer creates enquiry/booking request -> must stay pending_operator_confirmation
    enq = client.post(
        f"/api/v1/warehouses/{w2.id}/enquiries",
        headers={"Authorization": f"Bearer {farmer_tok}"},
        json={
            "commodity_name": "Toor Dal",
            "quantity_mt": 12.5,
            "expected_storage_days": 60,
            "preferred_start_date": "2026-12-15",
            "purpose": "booking_request",
            "message": "Need dry storage for 12.5 MT Toor Dal bags after harvest.",
        },
    )
    assert enq.status_code == 201, enq.text
    enq_data = enq.json()
    assert enq_data["status"] == "pending_operator_confirmation"

    # Buyer cannot confirm operator status
    buyer_confirm = client.put(
        f"/api/v1/warehouses/enquiries/{enq_data['id']}/status",
        headers={"Authorization": f"Bearer {buyer_tok}"},
        json={"status": "operator_confirmed"},
    )
    assert buyer_confirm.status_code == 403

    # Admin confirms enquiry and logs audit entry
    admin_confirm = client.put(
        f"/api/v1/warehouses/enquiries/{enq_data['id']}/status",
        headers={"Authorization": f"Bearer {admin_tok}"},
        json={"status": "operator_confirmed", "operator_notes": "Confirmed via KSWC Aland desk"},
    )
    assert admin_confirm.status_code == 200
    assert admin_confirm.json()["status"] == "operator_confirmed"

    logs = client.get("/api/v1/admin/audit-logs", headers={"Authorization": f"Bearer {admin_tok}"})
    assert logs.status_code == 200
    assert any(l["action"] == "update_warehouse_enquiry_status" for l in logs.json())


def test_warehouse_cwc_ulip_sync_and_csv_import_fallback(client, db_session, monkeypatch):
    admin = db_session.query(User).filter(User.email == "upg_admin@krishisetu.in").first()
    if not admin:
        admin = User(
            email="upg_admin@krishisetu.in",
            mobile_number="9000998877",
            password_hash=hash_password("Admin@1234"),
            full_name="Upgrade Admin",
            role="admin",
            is_active=True,
            is_verified=True,
        )
        db_session.add(admin)
        db_session.commit()

    admin_tok = client.post(
        "/api/v1/auth/login",
        json={"identifier": "upg_admin@krishisetu.in", "password": "Admin@1234"},
    ).json()["access_token"]
    hdr = {"Authorization": f"Bearer {admin_tok}"}

    # 1. Sources endpoint initializes both CWC ULIP API and CWC/WDRA CSV Import sources
    src_res = client.get("/api/v1/warehouses/sources")
    assert src_res.status_code == 200
    src_keys = {s["provider_key"]: s for s in src_res.json()}
    assert "cwc_ulip_warehouse" in src_keys
    assert "cwc_wdra_csv_import" in src_keys

    # 2. Unconfigured ULIP_API_TOKEN returns honest unavailable log without fabricating data
    trig_unconf = client.post("/api/v1/warehouses/sync/trigger", headers=hdr)
    assert trig_unconf.status_code == 200, trig_unconf.text
    assert trig_unconf.json()["status"] == "unavailable"
    assert "ULIP_API_TOKEN" in (trig_unconf.json()["error_message"] or "")

    # 3. CSV template & Official CWC/WDRA CSV import fallback + deduplication
    tpl = client.get("/api/v1/warehouses/sync/csv-template")
    assert tpl.status_code == 200
    assert "WDRA_Reg_No" in tpl.text

    csv_body = (
        "Name,Operator_Name,Ownership_Type,Storage_Type,District,Taluk,State,Address,"
        "Capacity_MT,WDRA_Reg_No,Contact_Phone,Contact_Email,Supported_Commodities,Latitude,Longitude,Source_Of_Information\n"
        "Central Warehouse CSV Test Yard,Central Warehousing Corporation (CWC),government,cwc,"
        "Kalaburagi,Kalaburagi,Karnataka,APMC Link Road Kalaburagi,12000,9900112,,cwc@example.in,Toor Dal,,,"
        "CWC Regional Office Bangalore CSV\n"
    )
    imp = client.post(
        "/api/v1/warehouses/sync/import-csv",
        headers=hdr,
        files={"file": ("cwc_karnataka.csv", csv_body.encode("utf-8"), "text/csv")},
        data={"source_label": "CWC Regional Office Bangalore CSV"},
    )
    assert imp.status_code == 200, imp.text
    assert imp.json()["status"] == "success"
    assert imp.json()["records_inserted"] == 1

    # Duplicate CSV upload updates/skips rather than inserting duplicates
    imp2 = client.post(
        "/api/v1/warehouses/sync/import-csv",
        headers=hdr,
        files={"file": ("cwc_karnataka.csv", csv_body.encode("utf-8"), "text/csv")},
    )
    assert imp2.status_code == 200
    assert imp2.json()["records_skipped_duplicate"] == 1
    assert imp2.json()["records_inserted"] == 0

    # Verify persisted in PostgreSQL and exposed with last_successful_sync_at
    listed = client.get("/api/v1/warehouses/", params={"search": "Central Warehouse CSV Test Yard"}).json()
    assert len(listed) == 1
    assert listed[0]["capacity_mt"] == 12000.0
    assert listed[0]["latitude"] is None  # missing coord never fabricated

    src_after = {s["provider_key"]: s for s in client.get("/api/v1/warehouses/sources").json()}
    assert src_after["cwc_wdra_csv_import"]["last_successful_sync_at"] is not None

    # 4. Mocked ULIP API fetch when token IS configured
    from app.services import warehouse_data_service

    class _FakeResp:
        status_code = 200

        @staticmethod
        def json():
            return {
                "response": [
                    {
                        "warehouseName": "CW ULIP Synced Bidar Depot",
                        "district": "Bidar",
                        "address": "Industrial Estate, Bidar",
                        "capacityMt": 8500,
                        "wdraRegNo": "ULIP-5544",
                    }
                ]
            }

    class _FakeClient:
        def __init__(self, *a, **kw):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *a):
            return False

        async def post(self, *a, **kw):
            return _FakeResp()

    monkeypatch.setattr(warehouse_data_service.settings, "ULIP_API_TOKEN", "test-ulip-token")
    monkeypatch.setattr(warehouse_data_service.httpx, "AsyncClient", _FakeClient)
    trig_ok = client.post("/api/v1/warehouses/sync/trigger", headers=hdr)
    assert trig_ok.status_code == 200, trig_ok.text
    assert trig_ok.json()["status"] == "success"
    assert trig_ok.json()["records_inserted"] == 1

    wh_ulip = client.get("/api/v1/warehouses/", params={"search": "CW ULIP Synced Bidar Depot"}).json()
    assert len(wh_ulip) == 1
    assert wh_ulip[0]["source_of_information"] == "CWC Live API via DPIIT ULIP"
