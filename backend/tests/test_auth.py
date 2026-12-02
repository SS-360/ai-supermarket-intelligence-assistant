"""Authentication, RBAC, and profile security tests."""


def test_register_login_and_rbac(client, customer_headers, admin_headers):
    # Register a new customer
    reg = client.post(
        "/api/auth/register",
        json={
            "full_name": "Priya Shopper",
            "email": "priya.new@example.com",
            "password": "StrongPassword99!",
            "phone": "9998887776",
        },
    )
    assert reg.status_code == 201, reg.text
    reg_data = reg.json()
    assert reg_data["user"]["role"] == "customer"
    assert "access_token" in reg_data

    # Duplicate email rejected
    dup = client.post(
        "/api/auth/register",
        json={
            "full_name": "Priya Two",
            "email": "priya.new@example.com",
            "password": "StrongPassword99!",
        },
    )
    assert dup.status_code == 409

    # Login with invalid password fails
    bad_login = client.post(
        "/api/auth/login",
        json={"email": "priya.new@example.com", "password": "WrongPassword"},
    )
    assert bad_login.status_code == 401

    # Valid login succeeds
    good_login = client.post(
        "/api/auth/login",
        json={"email": "priya.new@example.com", "password": "StrongPassword99!"},
    )
    assert good_login.status_code == 200
    token_headers = {"Authorization": f"Bearer {good_login.json()['access_token']}"}

    # Customer blocked from admin endpoints (RBAC)
    assert client.get("/api/analytics/overview", headers=token_headers).status_code == 403
    assert client.get("/api/admin/users", headers=customer_headers).status_code == 403
    assert client.get("/api/inventory", headers=customer_headers).status_code == 403

    # Admin succeeds on protected endpoints
    assert client.get("/api/analytics/overview", headers=admin_headers).status_code == 200
    assert client.get("/api/admin/users", headers=admin_headers).status_code == 200


def test_profile_update(client, customer_headers):
    res = client.put(
        "/api/auth/me",
        headers=customer_headers,
        json={"full_name": "Updated Customer", "address": "45 Market Street"},
    )
    assert res.status_code == 200
    assert res.json()["full_name"] == "Updated Customer"
    assert res.json()["address"] == "45 Market Street"
