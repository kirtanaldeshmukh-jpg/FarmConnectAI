from datetime import date
from io import BytesIO
from PIL import Image
from app.models.catalogue import Crop, CropCategory


def _png(color=(30, 140, 50)) -> bytes:
    buf = BytesIO()
    Image.new("RGB", (160, 120), color=color).save(buf, format="PNG")
    return buf.getvalue()


def test_farmer_buyer_marketplace_end_to_end_postgresql(client, db_session):
    # Ensure category + crop exist
    cat = db_session.query(CropCategory).filter(CropCategory.slug == "mkt-e2e-veg").first()
    if not cat:
        cat = CropCategory(name="Mkt E2E Vegetables", slug="mkt-e2e-veg", display_order=10)
        db_session.add(cat)
        db_session.flush()

    crop = db_session.query(Crop).filter(Crop.slug == "mkt-e2e-onion").first()
    if not crop:
        crop = Crop(
            category_id=cat.id,
            name="Mkt E2E Onion",
            slug="mkt-e2e-onion",
            variety="Bellary Red",
            description="Red bulb onion for E2E test",
        )
        db_session.add(crop)
        db_session.commit()

    # Register Farmer 1, Farmer 2, Buyer 1, Buyer 2
    f1 = client.post(
        "/api/v1/auth/register/farmer",
        json={
            "full_name": "E2E Farmer One",
            "mobile_number": "9700000001",
            "email": "e2e_f1@farm.in",
            "password": "Password@123",
            "district": "Chitradurga",
            "village": "Hiriyur",
            "farm_location": "NH-48 Hiriyur",
            "farm_size_acres": 4.0,
        },
    ).json()
    f2 = client.post(
        "/api/v1/auth/register/farmer",
        json={
            "full_name": "E2E Farmer Two",
            "mobile_number": "9700000002",
            "email": "e2e_f2@farm.in",
            "password": "Password@123",
            "district": "Gadag",
            "village": "Mulgund",
            "farm_location": "Gadag Road",
            "farm_size_acres": 3.0,
        },
    ).json()
    b1 = client.post(
        "/api/v1/auth/register/buyer",
        json={
            "full_name": "E2E Buyer One",
            "business_name": "Karnataka Agro Mart",
            "mobile_number": "9700000003",
            "email": "e2e_b1@buyer.in",
            "password": "Password@123",
            "business_location": "Yeshwanthpur APMC, Bengaluru",
            "district": "Bengaluru Urban",
            "buyer_type": "wholesaler",
        },
    ).json()
    b2 = client.post(
        "/api/v1/auth/register/buyer",
        json={
            "full_name": "E2E Buyer Two",
            "business_name": "Retail Fresh",
            "mobile_number": "9700000004",
            "email": "e2e_b2@buyer.in",
            "password": "Password@123",
            "business_location": "Mysuru Bandipalya",
            "district": "Mysuru",
            "buyer_type": "retailer",
        },
    ).json()

    f1_hdr = {"Authorization": f"Bearer {f1['access_token']}"}
    f2_hdr = {"Authorization": f"Bearer {f2['access_token']}"}
    b1_hdr = {"Authorization": f"Bearer {b1['access_token']}"}
    b2_hdr = {"Authorization": f"Bearer {b2['access_token']}"}

    # 1. Farmer 1 creates a listing + uploads 2 photos
    lst = client.post(
        "/api/v1/marketplace/listings",
        headers=f1_hdr,
        json={
            "crop_id": crop.id,
            "variety": "Bellary Red",
            "quantity_quintals": 30,
            "expected_price_per_quintal": 2500,
            "quality_grade": "Grade A",
            "harvest_date": date.today().isoformat(),
            "district": "Chitradurga",
            "location_text": "Hiriyur Farm Gate",
            "description": "Cured dry red onions",
        },
    )
    assert lst.status_code == 201
    listing_id = lst.json()["id"]
    assert lst.json()["traceability"]["trace_code"].startswith("KS-TRACE-")

    img1 = client.post(
        f"/api/v1/marketplace/listings/{listing_id}/images",
        headers=f1_hdr,
        files={"file": ("onion1.png", _png((160, 40, 60)), "image/png")},
    )
    img2 = client.post(
        f"/api/v1/marketplace/listings/{listing_id}/images",
        headers=f1_hdr,
        files={"file": ("onion2.png", _png((180, 50, 70)), "image/png")},
    )
    assert img1.status_code == 201 and img2.status_code == 201

    # Buyer cannot upload photo to farmer listing
    assert (
        client.post(
            f"/api/v1/marketplace/listings/{listing_id}/images",
            headers=b1_hdr,
            files={"file": ("hack.png", _png(), "image/png")},
        ).status_code
        == 403
    )

    # 2. Buyer search & filtering (district, category, min_quantity, max_price)
    search_res = client.get(
        "/api/v1/marketplace/listings",
        params={
            "search": "Onion",
            "category_id": cat.id,
            "district": "Chitradurga",
            "min_quantity": 20,
            "max_price": 2600,
        },
    )
    assert search_res.status_code == 200
    assert any(item["id"] == listing_id for item in search_res.json())
    assert len(client.get(f"/api/v1/marketplace/listings/{listing_id}").json()["images"]) == 2

    # 3. Buyer 1 sends enquiry -> Farmer 1 gets notification
    enq = client.post(
        "/api/v1/marketplace/enquiries",
        headers=b1_hdr,
        json={
            "listing_id": listing_id,
            "requested_quantity_quintals": 15,
            "proposed_price_per_quintal": 2200,
            "message": "Interested in 15 qtl at 2200/qtl",
        },
    )
    assert enq.status_code == 201
    enq_id = enq.json()["id"]

    f1_notifs = client.get("/api/v1/engagement/notifications", headers=f1_hdr).json()
    assert any(not n["is_read"] and n["notification_type"] == "enquiry" for n in f1_notifs)

    # Privacy: Farmer 2 & Buyer 2 cannot view or negotiate Farmer 1 / Buyer 1's enquiry
    assert client.get("/api/v1/marketplace/enquiries", headers=f2_hdr).json() == []
    assert (
        client.post(
            f"/api/v1/marketplace/enquiries/{enq_id}/negotiate",
            headers=f2_hdr,
            json={
                "offer_price_per_quintal": 1000,
                "quantity_quintals": 15,
                "action_type": "counteroffer",
            },
        ).status_code
        == 403
    )

    # 4. Multi-round negotiation: Farmer counteroffers 2400 -> Buyer counteroffers 2350 -> Farmer accepts
    c1 = client.post(
        f"/api/v1/marketplace/enquiries/{enq_id}/negotiate",
        headers=f1_hdr,
        json={
            "offer_price_per_quintal": 2400,
            "quantity_quintals": 15,
            "action_type": "counteroffer",
            "message": "Best price 2400",
        },
    )
    assert c1.status_code == 200 and c1.json()["status"] == "negotiating"

    b1_notifs = client.get("/api/v1/engagement/notifications", headers=b1_hdr).json()
    assert any(not n["is_read"] and n["notification_type"] == "negotiation" for n in b1_notifs)

    c2 = client.post(
        f"/api/v1/marketplace/enquiries/{enq_id}/negotiate",
        headers=b1_hdr,
        json={
            "offer_price_per_quintal": 2350,
            "quantity_quintals": 15,
            "action_type": "counteroffer",
            "message": "Meet at 2350",
        },
    )
    assert c2.status_code == 200

    acc = client.post(
        f"/api/v1/marketplace/enquiries/{enq_id}/negotiate",
        headers=f1_hdr,
        json={
            "offer_price_per_quintal": 2350,
            "quantity_quintals": 15,
            "action_type": "accept",
            "message": "Deal accepted at 2350",
        },
    )
    assert acc.status_code == 200 and acc.json()["status"] == "accepted"
    assert len(acc.json()["negotiations"]) == 4

    # 5. Order lifecycle: Buyer 2 cannot convert Buyer 1's enquiry; Buyer 1 creates order -> Farmer confirms -> in_transit -> delivered -> Buyer completes
    assert (
        client.post(
            "/api/v1/marketplace/orders",
            headers=b2_hdr,
            json={"enquiry_id": enq_id, "delivery_location": "Mysuru"},
        ).status_code
        == 403
    )

    ord_res = client.post(
        "/api/v1/marketplace/orders",
        headers=b1_hdr,
        json={"enquiry_id": enq_id, "delivery_location": "Yeshwanthpur APMC, Bengaluru"},
    )
    assert ord_res.status_code == 201
    order_id = ord_res.json()["id"]
    assert ord_res.json()["total_amount_inr"] == 15 * 2350
    assert ord_res.json()["status"] == "pending_farmer_confirmation"

    # Buyer cannot mark order confirmed or in_transit
    assert (
        client.put(
            f"/api/v1/marketplace/orders/{order_id}/status",
            headers=b1_hdr,
            json={"status": "confirmed"},
        ).status_code
        == 403
    )

    conf = client.put(
        f"/api/v1/marketplace/orders/{order_id}/status",
        headers=f1_hdr,
        json={"status": "confirmed"},
    )
    assert conf.status_code == 200 and conf.json()["status"] == "confirmed"

    # Listing available quantity deducted 30 -> 15 and status partially_sold
    lst_after = client.get(f"/api/v1/marketplace/listings/{listing_id}").json()
    assert lst_after["available_quantity_quintals"] == 15.0
    assert lst_after["status"] == "partially_sold"

    # Farmer cannot mark order completed
    assert (
        client.put(
            f"/api/v1/marketplace/orders/{order_id}/status",
            headers=f1_hdr,
            json={"status": "completed"},
        ).status_code
        == 403
    )

    assert (
        client.put(
            f"/api/v1/marketplace/orders/{order_id}/status",
            headers=f1_hdr,
            json={"status": "in_transit"},
        ).status_code
        == 200
    )
    assert (
        client.put(
            f"/api/v1/marketplace/orders/{order_id}/status",
            headers=f1_hdr,
            json={"status": "delivered"},
        ).status_code
        == 200
    )
    comp = client.put(
        f"/api/v1/marketplace/orders/{order_id}/status",
        headers=b1_hdr,
        json={"status": "completed"},
    )
    assert comp.status_code == 200 and comp.json()["status"] == "completed"

    # Reviews & mark notifications read
    assert (
        client.post(
            "/api/v1/marketplace/reviews",
            headers=b1_hdr,
            json={"order_id": order_id, "rating": 5, "comment": "Prompt delivery"},
        ).status_code
        == 201
    )
    assert client.post("/api/v1/engagement/notifications/read-all", headers=f1_hdr).status_code == 200
    assert client.post("/api/v1/engagement/notifications/read-all", headers=b1_hdr).status_code == 200

    # 6. Second order cancelled after confirmation restores listing stock 15 -> 15
    enq2 = client.post(
        "/api/v1/marketplace/enquiries",
        headers=b2_hdr,
        json={
            "listing_id": listing_id,
            "requested_quantity_quintals": 15,
            "proposed_price_per_quintal": 2500,
            "message": "Buy remaining 15 qtl",
        },
    ).json()
    client.post(
        f"/api/v1/marketplace/enquiries/{enq2['id']}/negotiate",
        headers=f1_hdr,
        json={"offer_price_per_quintal": 2500, "quantity_quintals": 15, "action_type": "accept"},
    )
    ord2 = client.post(
        "/api/v1/marketplace/orders",
        headers=b2_hdr,
        json={"enquiry_id": enq2["id"], "delivery_location": "Mysuru"},
    ).json()
    client.put(
        f"/api/v1/marketplace/orders/{ord2['id']}/status",
        headers=f1_hdr,
        json={"status": "confirmed"},
    )
    assert client.get(f"/api/v1/marketplace/listings/{listing_id}").json()["status"] == "sold"

    client.put(
        f"/api/v1/marketplace/orders/{ord2['id']}/status",
        headers=b2_hdr,
        json={"status": "cancelled"},
    )
    restored = client.get(f"/api/v1/marketplace/listings/{listing_id}").json()
    assert restored["available_quantity_quintals"] == 15.0
    assert restored["status"] == "active"
