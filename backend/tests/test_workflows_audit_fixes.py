from datetime import date, timedelta
import io
from PIL import Image

from app.models.catalogue import Crop, CropCategory
from app.models.market import DataSource, Market, MarketPrice


def _png_bytes() -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", (60, 60), color=(46, 139, 87)).save(buf, format="PNG")
    return buf.getvalue()


def test_real_workflows_tests_a_b_c_d_e_and_freshness_guards(client, db_session):
    # Setup Toor Dal crop + category + historical & recent mandi data in smartfarmer_test
    cat = db_session.query(CropCategory).filter(CropCategory.slug == "audit-pulses").first()
    if not cat:
        cat = CropCategory(name="Audit Pulses", slug="audit-pulses", display_order=95)
        db_session.add(cat)
        db_session.flush()

    toor = (
        db_session.query(Crop)
        .filter((Crop.name == "Toor Dal") | (Crop.slug == "audit-toor-dal"))
        .first()
    )
    if not toor:
        toor = Crop(
            category_id=cat.id,
            name="Toor Dal",
            slug="audit-toor-dal",
            agmarknet_commodity_name="Arhar (Tur/Red Gram)(Whole)",
            description="Kalaburagi Tur Dal test crop",
        )
        db_session.add(toor)
        db_session.flush()

    ds = db_session.query(DataSource).filter(DataSource.provider_key == "audit_archive_src").first()
    if not ds:
        ds = DataSource(
            name="AGMARKNET Historical Archive (Test)",
            provider_key="audit_archive_src",
            is_official=True,
            is_active=True,
        )
        db_session.add(ds)
        db_session.flush()

    m_kal = Market(name="Kalaburagi APMC Audit", district="Kalaburagi", state="Karnataka", latitude=17.3297, longitude=76.8343)
    m_bid = Market(name="Bidar APMC Audit", district="Bidar", state="Karnataka", latitude=17.9104, longitude=77.5199)
    m_nocoord = Market(name="APMC-9999-Audit", district="Kalaburagi", state="Karnataka", latitude=None, longitude=None)
    db_session.add_all([m_kal, m_bid, m_nocoord])
    db_session.flush()

    for m, pr, d in [
        (m_kal, 5200.0, date(2017, 6, 20)),
        (m_bid, 5400.0, date(2017, 6, 18)),
        (m_nocoord, 5900.0, date(2017, 6, 19)),
    ]:
        db_session.add(
            MarketPrice(
                crop_id=toor.id,
                market_id=m.id,
                data_source_id=ds.id,
                commodity_name="Toor Dal",
                variety="Red Gram",
                state="Karnataka",
                district=m.district,
                market_name=m.name,
                arrival_date=d,
                min_price=pr - 200,
                max_price=pr + 200,
                modal_price=pr,
                price_unit="INR/quintal",
                price_type="mandi_modal",
                source_name="AGMARKNET Historical Archive (Karnataka 2017)",
                is_official=True,
            )
        )
    db_session.commit()

    # TEST A: Register farmer, create Toor Dal listing in Kalaburagi, upload image, edit/deactivate/delete
    f_res = client.post(
        "/api/v1/auth/register/farmer",
        json={
            "full_name": "Mallikarjun Kalaburagi Farmer",
            "mobile_number": "9611111111",
            "email": "kalaburagi.toor@krishisetu.in",
            "password": "Farmer@1234",
            "state": "Karnataka",
            "district": "Kalaburagi",
            "village": "Sedam",
            "farm_location": "Sedam Road Plot 14",
            "farm_size_acres": 6.5,
        },
    )
    assert f_res.status_code == 201, f_res.text
    f_hdr = {"Authorization": f"Bearer {f_res.json()['access_token']}"}

    lst_res = client.post(
        "/api/v1/marketplace/listings",
        headers=f_hdr,
        json={
            "crop_id": toor.id,
            "variety": "BSMR-736 Tur",
            "quantity_quintals": 30.0,
            "expected_price_per_quintal": 6750.0,
            "quality_grade": "Grade A",
            "harvest_date": date.today().isoformat(),
            "district": "Kalaburagi",
            "location_text": "Sedam APMC Link Road",
            "description": "Fresh machine-cleaned Kalaburagi Toor Dal",
        },
    )
    assert lst_res.status_code == 201, lst_res.text
    listing_id = lst_res.json()["id"]
    assert lst_res.json()["is_sample"] is False

    img_res = client.post(
        f"/api/v1/marketplace/listings/{listing_id}/images",
        headers=f_hdr,
        files={"file": ("toor.png", _png_bytes(), "image/png")},
    )
    assert img_res.status_code == 201

    # Draft listing CRUD check (edit -> deactivate -> reactivate -> delete)
    draft_res = client.post(
        "/api/v1/marketplace/listings",
        headers=f_hdr,
        json={
            "crop_id": toor.id,
            "quantity_quintals": 10.0,
            "expected_price_per_quintal": 6500.0,
            "harvest_date": date.today().isoformat(),
            "district": "Kalaburagi",
            "location_text": "Chittapur Gate",
        },
    )
    draft_id = draft_res.json()["id"]
    edit_res = client.put(
        f"/api/v1/marketplace/listings/{draft_id}",
        headers=f_hdr,
        json={"expected_price_per_quintal": 6600.0, "status": "closed"},
    )
    assert edit_res.status_code == 200 and edit_res.json()["status"] == "closed"
    assert client.delete(f"/api/v1/marketplace/listings/{draft_id}", headers=f_hdr).status_code == 200

    # TEST B & C: Register buyer, search "Toor Dal", "Toor dal", "Toordal", and test price range filtering
    b_res = client.post(
        "/api/v1/auth/register/buyer",
        json={
            "full_name": "Basavaraj Buyer",
            "business_name": "Gulbarga Dal Mills",
            "mobile_number": "9622222222",
            "email": "gulbarga.buyer@krishisetu.in",
            "password": "Buyer@1234",
            "business_location": "APMC Yard Kalaburagi",
            "buyer_type": "processor",
        },
    )
    assert b_res.status_code == 201, b_res.text
    b_hdr = {"Authorization": f"Bearer {b_res.json()['access_token']}"}

    for spelling in ("Toor Dal", "Toor dal", "Toordal"):
        found = client.get(
            "/api/v1/marketplace/listings",
            params={"search": spelling, "district": "Kalaburagi", "min_price": 6500, "max_price": 7000},
        )
        assert found.status_code == 200
        assert any(item["id"] == listing_id for item in found.json()), f"Failed matching '{spelling}'"

    out_of_range = client.get(
        "/api/v1/marketplace/listings",
        params={"search": "Toordal", "district": "Kalaburagi", "min_price": 7500, "max_price": 9000},
    )
    assert out_of_range.status_code == 200 and out_of_range.json() == []

    # TEST D: Buyer submits enquiry -> Farmer sees notification & counteroffers -> Buyer confirms order
    enq_res = client.post(
        "/api/v1/marketplace/enquiries",
        headers=b_hdr,
        json={
            "listing_id": listing_id,
            "requested_quantity_quintals": 12.0,
            "proposed_price_per_quintal": 6600.0,
            "message": "Need 12 quintals at Kalaburagi mill",
        },
    )
    assert enq_res.status_code == 201
    enq_id = enq_res.json()["id"]

    farmer_notifs = client.get("/api/v1/engagement/notifications", headers=f_hdr).json()
    assert any(n["related_entity_id"] == enq_id for n in farmer_notifs)

    assert client.post(
        f"/api/v1/marketplace/enquiries/{enq_id}/negotiate",
        headers=f_hdr,
        json={"offer_price_per_quintal": 6700.0, "quantity_quintals": 12.0, "action_type": "accept"},
    ).status_code == 200

    order_res = client.post(
        "/api/v1/marketplace/orders",
        headers=b_hdr,
        json={"enquiry_id": enq_id, "delivery_location": "Gulbarga Dal Mills Gate"},
    )
    assert order_res.status_code == 201
    order_id = order_res.json()["id"]
    assert client.put(f"/api/v1/marketplace/orders/{order_id}/status", headers=f_hdr, json={"status": "confirmed"}).status_code == 200
    assert client.delete(f"/api/v1/marketplace/listings/{listing_id}", headers=f_hdr).status_code == 400

    # TEST E: Market Advisor historical freshness warning + recalculation on changed inputs
    adv1 = client.post(
        "/api/v1/markets/recommend",
        json={
            "crop_id": toor.id,
            "quantity_quintals": 25.0,
            "origin_latitude": 17.3297,
            "origin_longitude": 76.8343,
            "transport_cost_per_km_per_quintal": 2.5,
            "loading_handling_cost_inr": 600.0,
            "other_expenses_inr": 250.0,
        },
    ).json()
    assert adv1["price_freshness_status"] == "historical_archive_only"
    assert adv1["freshness_warning"] is not None and "2017" in adv1["freshness_warning"]
    assert adv1["skipped_missing_coordinates_count"] == 1
    net1 = adv1["recommendations"][0]["estimated_net_revenue_inr"]

    adv2 = client.post(
        "/api/v1/markets/recommend",
        json={
            "crop_id": toor.id,
            "quantity_quintals": 50.0,
            "origin_latitude": 17.3297,
            "origin_longitude": 76.8343,
            "transport_cost_per_km_per_quintal": 4.0,
            "loading_handling_cost_inr": 1500.0,
            "other_expenses_inr": 500.0,
        },
    ).json()
    net2 = adv2["recommendations"][0]["estimated_net_revenue_inr"]
    assert net2 != net1
    assert adv2["recommendations"][0]["expected_gross_revenue_inr"] == round(
        adv2["recommendations"][0]["latest_modal_price"] * 50.0, 2
    )

    # Prioritization test: add fresh today's price in Kalaburagi -> excludes stale 2017 Bidar market
    db_session.add(
        MarketPrice(
            crop_id=toor.id,
            market_id=m_kal.id,
            data_source_id=ds.id,
            commodity_name="Toor Dal",
            variety="Red Gram",
            state="Karnataka",
            district="Kalaburagi",
            market_name=m_kal.name,
            arrival_date=date.today(),
            min_price=6800.0,
            max_price=7200.0,
            modal_price=7050.0,
            price_unit="INR/quintal",
            price_type="mandi_modal",
            source_name="Official Fresh CSV Test",
            is_official=True,
        )
    )
    db_session.commit()

    adv3 = client.post(
        "/api/v1/markets/recommend",
        json={
            "crop_id": toor.id,
            "quantity_quintals": 20.0,
            "origin_latitude": 17.3297,
            "origin_longitude": 76.8343,
            "transport_cost_per_km_per_quintal": 2.5,
        },
    ).json()
    assert adv3["price_freshness_status"] == "recent"
    assert adv3["freshness_warning"] is None
    assert adv3["excluded_stale_markets_count"] == 2
    assert adv3["recommendations"][0]["market_name"] == "Kalaburagi APMC Audit"
    assert adv3["recommendations"][0]["latest_modal_price"] == 7050.0
