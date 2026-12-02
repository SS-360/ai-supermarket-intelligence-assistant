"""Product catalog, expired batch exclusion, FEFO deduction, offers, and upload security tests."""

from datetime import date, timedelta


def test_expired_batch_excluded_from_available_stock(client):
    # Aavin Green Magic Milk has 10 expired units + 40 valid units = must show 40 available!
    res = client.get("/api/products", params={"q": "Aavin Green Magic Milk"})
    assert res.status_code == 200
    items = res.json()["items"]
    assert len(items) == 1
    assert items[0]["available_quantity"] == 40


def test_expired_offer_auto_deactivated(client):
    res = client.get("/api/offers")
    assert res.status_code == 200
    titles = [o["title"] for o in res.json()]
    assert "Bread Morning Saver" in titles
    assert "Expired Rice Promo" not in titles


def test_catalog_filters_and_sorting(client):
    # Under Rs 60
    res = client.get("/api/products", params={"max_price": 60, "sort_by": "price_asc"})
    assert res.status_code == 200
    items = res.json()["items"]
    assert len(items) >= 2
    assert all(p["price"] <= 60 for p in items)
    prices = [p["price"] for p in items]
    assert prices == sorted(prices)


def test_fefo_batch_deduction_and_upload_validation(client, admin_headers):
    # Fetch Ponni Boiled Rice
    p = client.get("/api/products", params={"q": "Ponni Boiled Rice"}).json()["items"][0]
    pid = p["id"]
    today = date.today()

    # Add an earlier-expiring batch
    b_res = client.post(
        "/api/batches",
        headers=admin_headers,
        json={
            "product_id": pid,
            "batch_number": "B-RICE-EARLY",
            "quantity": 5,
            "expiry_date": (today + timedelta(days=10)).isoformat(),
        },
    )
    assert b_res.status_code == 201
    early_id = b_res.json()["id"]

    # Sell 3 units -> must deduct from B-RICE-EARLY (FEFO)
    sale_res = client.post(
        "/api/sales",
        headers=admin_headers,
        json={"items": [{"product_id": pid, "quantity": 3}], "payment_method": "Cash"},
    )
    assert sale_res.status_code == 201

    batches = client.get("/api/batches", headers=admin_headers, params={"product_id": pid}).json()
    early_batch = next(b for b in batches if b["id"] == early_id)
    assert early_batch["quantity"] == 2

    # Upload invalid file extension must fail
    bad_upload = client.post(
        f"/api/products/{pid}/image",
        headers=admin_headers,
        files={"file": ("malware.exe", b"not-an-image", "application/octet-stream")},
    )
    assert bad_upload.status_code == 400
