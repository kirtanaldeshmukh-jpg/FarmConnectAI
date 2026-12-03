from io import BytesIO
from PIL import Image
from app.core.security import hash_password
from app.models.catalogue import Crop, CropCategory
from app.models.user import User


def _make_jpeg_bytes(color=(34, 139, 34)) -> bytes:
    buf = BytesIO()
    Image.new("RGB", (200, 150), color=color).save(buf, format="JPEG")
    return buf.getvalue()


def test_catalogue_categories_search_sort_details_and_admin_image_upload(client, db_session):
    # Ensure all 6 agricultural categories exist in the test session
    cats = [
        ("Cereals and Millets", "cereals-and-millets", 1),
        ("Vegetables", "vegetables", 2),
        ("Fruits", "fruits", 3),
        ("Pulses", "pulses", 4),
        ("Spices", "spices", 5),
        ("Commercial and Oilseed Crops", "commercial-and-oilseed-crops", 6),
    ]
    cat_objs = {}
    for name, slug, order in cats:
        existing = db_session.query(CropCategory).filter(CropCategory.name == name).first()
        if existing:
            cat_objs[slug] = existing
        else:
            c = CropCategory(name=name, slug=slug, display_order=order)
            db_session.add(c)
            db_session.flush()
            cat_objs[slug] = c

    # Seed representative crops in all 6 categories (idempotent across shared test DB)
    seed_crops = [
        ("cereals-and-millets", "Ragi", "ರಾಗಿ", "ragi-cat", "GPU-28", "Finger millet staple"),
        ("vegetables", "Brinjal", "ಬದನೆಕಾಯಿ", "brinjal-cat", "Mattu Gulla", "Purple culinary brinjal"),
        ("fruits", "Sapota", "ಸಪೋಟ", "sapota-cat", "Cricket Ball", "Sweet chikoo orchard fruit"),
        ("pulses", "Toor Dal", "ತೊಗರಿ ಬೇಳೆ", "toor-cat", "TS-3R", "Kalaburagi red gram"),
        ("spices", "Turmeric", "ಅರಿಶಿನ", "turmeric-cat", "Salem", "High curcumin spice"),
        ("commercial-and-oilseed-crops", "Groundnut", "ಶೇಂಗಾ", "groundnut-cat", "TMV-2", "Oilseed crop"),
    ]
    created_crops = {}
    for slug, name, name_kn, c_slug, variety, desc in seed_crops:
        existing_crop = db_session.query(Crop).filter(Crop.name == name).first()
        if existing_crop:
            created_crops[c_slug] = existing_crop
        else:
            crop = Crop(
                category_id=cat_objs[slug].id,
                name=name,
                name_kn=name_kn,
                slug=c_slug,
                variety=variety,
                description=desc,
                season="Kharif",
                harvest_months="Oct - Dec",
            )
            db_session.add(crop)
            db_session.flush()
            created_crops[c_slug] = crop

    admin = db_session.query(User).filter(User.email == "catadmin@krishisetu.in").first()
    if not admin:
        admin = User(
            email="catadmin@krishisetu.in",
            mobile_number="9000000777",
            password_hash=hash_password("CatAdmin@123"),
            full_name="Catalogue Admin",
            role="admin",
            is_active=True,
            is_verified=True,
            preferred_language="en",
        )
        db_session.add(admin)

    farmer = db_session.query(User).filter(User.email == "catfarmer@krishisetu.in").first()
    if not farmer:
        farmer = User(
            email="catfarmer@krishisetu.in",
            mobile_number="9000000778",
            password_hash=hash_password("CatFarmer@123"),
            full_name="Catalogue Farmer",
            role="farmer",
            is_active=True,
            is_verified=True,
            preferred_language="en",
        )
        db_session.add(farmer)

    db_session.commit()

    admin_tok = client.post(
        "/api/v1/auth/login",
        json={"identifier": "catadmin@krishisetu.in", "password": "CatAdmin@123"},
    ).json()["access_token"]
    farmer_tok = client.post(
        "/api/v1/auth/login",
        json={"identifier": "catfarmer@krishisetu.in", "password": "CatFarmer@123"},
    ).json()["access_token"]

    # 1. Categories endpoint returns all 6 required categories
    cat_res = client.get("/api/v1/catalogue/categories")
    assert cat_res.status_code == 200
    cat_names = {c["name"] for c in cat_res.json()}
    for req_cat, _, _ in cats:
        assert req_cat in cat_names

    # 2. Search by English name, Kannada name, and description keyword ('chikoo' -> Sapota)
    assert client.get("/api/v1/catalogue/crops", params={"search": "chikoo"}).json()[0]["name"] == "Sapota"
    assert client.get("/api/v1/catalogue/crops", params={"search": "ರಾಗಿ"}).json()[0]["name"] == "Ragi"

    # 3. Category filter
    spices_res = client.get("/api/v1/catalogue/crops", params={"category_slug": "spices"})
    assert spices_res.status_code == 200
    assert "Turmeric" in [c["name"] for c in spices_res.json()]

    # 4. Alphabetical sorting A-Z and Z-A
    az = [c["name"] for c in client.get("/api/v1/catalogue/crops", params={"sort": "name_asc"}).json()]
    za = [c["name"] for c in client.get("/api/v1/catalogue/crops", params={"sort": "name_desc"}).json()]
    assert az.index("Brinjal") < az.index("Turmeric")
    assert za.index("Turmeric") < za.index("Brinjal")

    # 5. Product details + fallback image when no photo uploaded yet
    sapota_id = created_crops["sapota-cat"].id
    det = client.get(f"/api/v1/catalogue/crops/{sapota_id}")
    assert det.status_code == 200
    assert det.json()["primary_image_url"] == "/uploads/crops/fallback-crop.svg"
    assert det.json()["variety"] == "Cricket Ball"
    assert det.json()["season"] == "Kharif"

    assert client.get("/api/v1/catalogue/crops/999999").status_code == 404

    # 6. Admin adds a new crop without modifying source code
    new_crop_res = client.post(
        "/api/v1/catalogue/crops",
        headers={"Authorization": f"Bearer {admin_tok}"},
        json={
            "category_id": cat_objs["fruits"].id,
            "name": "Pomegranate",
            "name_kn": "ದಾಳಿಂಬೆ",
            "slug": "pomegranate-cat",
            "agmarknet_commodity_name": "Pomegranate",
            "variety": "Bhagwa",
            "description": "Export quality Koppal Bhagwa pomegranate",
            "season": "Year-round",
            "harvest_months": "Aug - Dec",
        },
    )
    assert new_crop_res.status_code == 201
    new_crop_id = new_crop_res.json()["id"]

    # 7. RBAC: farmer cannot upload catalogue image; admin can upload WebP-optimized photo
    forbid = client.post(
        f"/api/v1/catalogue/crops/{new_crop_id}/images",
        headers={"Authorization": f"Bearer {farmer_tok}"},
        files={"file": ("pom.jpg", _make_jpeg_bytes((180, 30, 45)), "image/jpeg")},
    )
    assert forbid.status_code == 403

    bad_ext = client.post(
        f"/api/v1/catalogue/crops/{new_crop_id}/images",
        headers={"Authorization": f"Bearer {admin_tok}"},
        files={"file": ("notes.txt", b"not an image", "text/plain")},
    )
    assert bad_ext.status_code == 400

    img_up = client.post(
        f"/api/v1/catalogue/crops/{new_crop_id}/images",
        headers={"Authorization": f"Bearer {admin_tok}"},
        files={"file": ("pom.jpg", _make_jpeg_bytes((180, 30, 45)), "image/jpeg")},
        data={
            "alt_text": "Koppal Bhagwa Pomegranate",
            "source_attribution": "Admin Field Photo",
            "license_info": "Platform Asset",
            "is_primary": "true",
        },
    )
    assert img_up.status_code == 201
    assert img_up.json()["image_url"].endswith(".webp")
    assert img_up.json()["source_attribution"] == "Admin Field Photo"

    # Verify detail endpoint now serves the uploaded primary image
    det_after = client.get(f"/api/v1/catalogue/crops/{new_crop_id}")
    assert det_after.status_code == 200
    assert det_after.json()["primary_image_url"] == img_up.json()["image_url"]
