from app.core.security import hash_password
from app.models.catalogue import CropCategory
from app.models.user import User


def test_phase2_registration_login_refresh_and_rbac_matrix(client, db_session):
    """Exhaustive Phase 2 verification for Farmer, Buyer, Admin auth, RBAC, and profile workflows."""
    # Seed an admin user for RBAC checks
    admin_user = User(
        email="phase2admin@krishisetu.in",
        mobile_number="9000011223",
        password_hash=hash_password("AdminStrong@123"),
        full_name="Phase 2 Admin",
        role="admin",
        is_active=True,
        is_verified=True,
        preferred_language="en",
    )
    db_session.add(admin_user)
    db_session.flush()

    # 1. Farmer Registration with all required fields
    farmer_payload = {
        "full_name": "Basavaraj Patil",
        "mobile_number": "9845123456",
        "email": "basavaraj@farm.in",
        "password": "FarmerStrong@123",
        "state": "Karnataka",
        "district": "Dharwad",
        "village": "Kalghatgi",
        "farm_location": "NH-63 Kalghatgi Road",
        "farm_size_acres": 5.5,
        "preferred_language": "kn",
        "primary_crops": "Maize, Groundnut",
    }
    f_reg = client.post("/api/v1/auth/register/farmer", json=farmer_payload)
    assert f_reg.status_code == 201
    f_data = f_reg.json()
    assert f_data["user"]["role"] == "farmer"
    assert f_data["user"]["preferred_language"] == "kn"
    assert f_data["user"]["farmer_profile"]["district"] == "Dharwad"
    assert f_data["user"]["farmer_profile"]["farm_size_acres"] == 5.5
    farmer_access = f_data["access_token"]
    farmer_refresh = f_data["refresh_token"]

    # Verify password is never stored in plaintext
    stored_farmer = db_session.query(User).filter(User.email == "basavaraj@farm.in").first()
    assert stored_farmer.password_hash != "FarmerStrong@123"
    assert stored_farmer.password_hash.startswith("$argon2")

    # 2. Buyer Registration with all required fields + invalid buyer_type validation
    bad_buyer = client.post(
        "/api/v1/auth/register/buyer",
        json={
            "full_name": "Invalid Buyer",
            "business_name": "Bad Biz",
            "mobile_number": "9880112233",
            "email": "badbuyer@biz.in",
            "password": "BuyerStrong@123",
            "business_location": "Hubballi",
            "buyer_type": "invalid_type",
        },
    )
    assert bad_buyer.status_code == 422

    buyer_payload = {
        "full_name": "Kiran Shetty",
        "business_name": "Shetty Agro Processors",
        "mobile_number": "9880123456",
        "email": "kiran@shettyagro.in",
        "password": "BuyerStrong@123",
        "business_location": "APMC Yard, Hubballi",
        "state": "Karnataka",
        "district": "Dharwad",
        "buyer_type": "processor",
        "gst_or_license_no": "29AABCS9999K1Z1",
        "preferred_language": "en",
    }
    b_reg = client.post("/api/v1/auth/register/buyer", json=buyer_payload)
    assert b_reg.status_code == 201
    b_data = b_reg.json()
    assert b_data["user"]["role"] == "buyer"
    assert b_data["user"]["buyer_profile"]["buyer_type"] == "processor"
    buyer_access = b_data["access_token"]

    # 3. Login via mobile number AND email
    login_mobile = client.post(
        "/api/v1/auth/login",
        json={"identifier": "9845123456", "password": "FarmerStrong@123"},
    )
    assert login_mobile.status_code == 200
    assert login_mobile.json()["user"]["email"] == "basavaraj@farm.in"

    admin_login = client.post(
        "/api/v1/auth/login",
        json={"identifier": "phase2admin@krishisetu.in", "password": "AdminStrong@123"},
    )
    assert admin_login.status_code == 200
    admin_access = admin_login.json()["access_token"]

    # 4. Token type enforcement: access token cannot be used as refresh token, refresh cannot access /me
    assert (
        client.post("/api/v1/auth/refresh", json={"refresh_token": farmer_access}).status_code == 401
    )
    assert (
        client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {farmer_refresh}"}).status_code
        == 401
    )
    ref_ok = client.post("/api/v1/auth/refresh", json={"refresh_token": farmer_refresh})
    assert ref_ok.status_code == 200
    assert ref_ok.json()["access_token"]

    # 5. Unauthenticated requests blocked with 401
    for path in ("/api/v1/auth/me", "/api/v1/admin/stats", "/api/v1/marketplace/listings/my"):
        assert client.get(path).status_code == 401

    # 6. Strict Role-Based Access Control Matrix
    # Farmer cannot access admin or buyer-only routes
    assert (
        client.get("/api/v1/admin/stats", headers={"Authorization": f"Bearer {farmer_access}"}).status_code
        == 403
    )
    assert (
        client.get("/api/v1/admin/users", headers={"Authorization": f"Bearer {farmer_access}"}).status_code
        == 403
    )
    assert (
        client.put(
            "/api/v1/auth/me/buyer",
            headers={"Authorization": f"Bearer {farmer_access}"},
            json={"business_name": "Hack"},
        ).status_code
        == 403
    )
    assert (
        client.post(
            "/api/v1/catalogue/categories",
            headers={"Authorization": f"Bearer {farmer_access}"},
            json={"name": "Unauthorized", "slug": "unauth"},
        ).status_code
        == 403
    )

    # Buyer cannot access admin or farmer-only routes
    assert (
        client.get("/api/v1/admin/stats", headers={"Authorization": f"Bearer {buyer_access}"}).status_code
        == 403
    )
    assert (
        client.get(
            "/api/v1/marketplace/listings/my", headers={"Authorization": f"Bearer {buyer_access}"}
        ).status_code
        == 403
    )
    assert (
        client.put(
            "/api/v1/auth/me/farmer",
            headers={"Authorization": f"Bearer {buyer_access}"},
            json={"village": "Hack"},
        ).status_code
        == 403
    )

    # 7. Profile updates for Farmer & Buyer dashboards
    f_upd = client.put(
        "/api/v1/auth/me/farmer",
        headers={"Authorization": f"Bearer {farmer_access}"},
        json={"farm_size_acres": 7.25, "village": "Kalghatgi North"},
    )
    assert f_upd.status_code == 200
    assert f_upd.json()["farmer_profile"]["farm_size_acres"] == 7.25

    b_upd = client.put(
        "/api/v1/auth/me/buyer",
        headers={"Authorization": f"Bearer {buyer_access}"},
        json={"business_name": "Shetty Agro Exports Ltd", "buyer_type": "wholesaler"},
    )
    assert b_upd.status_code == 200
    assert b_upd.json()["buyer_profile"]["business_name"] == "Shetty Agro Exports Ltd"
    assert b_upd.json()["buyer_profile"]["buyer_type"] == "wholesaler"

    # 8. Admin management: list users, deactivate & block login, reactivate, create category
    users_res = client.get("/api/v1/admin/users", headers={"Authorization": f"Bearer {admin_access}"})
    assert users_res.status_code == 200
    assert len(users_res.json()) >= 3

    farmer_id = f_data["user"]["id"]
    deact = client.put(
        f"/api/v1/admin/users/{farmer_id}/verify",
        headers={"Authorization": f"Bearer {admin_access}"},
        json={"verification_status": "verified", "is_active": False},
    )
    assert deact.status_code == 200
    assert deact.json()["is_active"] is False

    blocked_login = client.post(
        "/api/v1/auth/login",
        json={"identifier": "basavaraj@farm.in", "password": "FarmerStrong@123"},
    )
    assert blocked_login.status_code == 403

    react = client.put(
        f"/api/v1/admin/users/{farmer_id}/verify",
        headers={"Authorization": f"Bearer {admin_access}"},
        json={"verification_status": "verified", "is_active": True},
    )
    assert react.status_code == 200
    assert react.json()["is_active"] is True

    cat_res = client.post(
        "/api/v1/catalogue/categories",
        headers={"Authorization": f"Bearer {admin_access}"},
        json={"name": "Plantation Crops", "slug": "plantation-crops-p2", "description": "Admin created"},
    )
    assert cat_res.status_code == 201
    assert db_session.query(CropCategory).filter(CropCategory.slug == "plantation-crops-p2").first()
