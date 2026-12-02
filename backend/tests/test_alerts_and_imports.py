"""Low-stock & expiry alerts, deduplication, resolution, and CSV import tests."""


def test_alert_generation_no_duplicates_and_resolve(client, admin_headers):
    # Sync alerts twice to confirm no duplicates are generated
    client.post("/api/alerts/sync", headers=admin_headers)
    client.post("/api/alerts/sync", headers=admin_headers)

    alerts = client.get("/api/alerts", headers=admin_headers, params={"status": "active"}).json()
    keys = [(a["product_id"], a["batch_id"], a["alert_type"]) for a in alerts]
    assert len(keys) == len(set(keys)), "Duplicate active alerts detected!"

    types = {a["alert_type"] for a in alerts}
    assert "low_stock" in types  # Butter has 8 < 15 reorder level
    assert "expiring_soon" in types  # Milk fresh batch expires in 5 days
    assert "expired" in types  # Milk expired batch

    # Resolve one alert
    target_id = alerts[0]["id"]
    res = client.post(f"/api/alerts/{target_id}/resolve", headers=admin_headers)
    assert res.status_code == 200
    assert res.json()["status"] == "resolved"


def test_csv_imports_real_data_separation(client, admin_headers):
    prod_csv = (
        "sku,name,brand,category,unit,price,aisle_location,reorder_level,initial_stock\n"
        "REAL-TEST-101,Tata Salt Lite,Tata,Cooking Oils & Masalas,1 kg,35.00,Aisle 3,10,50\n"
        "REAL-TEST-101,Duplicate Row,Tata,Cooking Oils & Masalas,1 kg,35.00,Aisle 3,10,50\n"
        "REAL-BAD-102,,Tata,Cooking Oils & Masalas,1 kg,-5.00,Aisle 3,10,50\n"
    ).encode("utf-8")

    res = client.post(
        "/api/imports/products",
        headers=admin_headers,
        files={"file": ("real_products.csv", prod_csv, "text/csv")},
    )
    assert res.status_code == 200
    rep = res.json()
    assert rep["total_rows"] == 3
    assert rep["inserted_rows"] == 1
    assert rep["skipped_duplicates"] == 1
    assert rep["invalid_rows"] == 1
    assert rep["data_source"] == "real"

    # Confirm real product appears with data_source == "real"
    p_check = client.get("/api/products", params={"q": "REAL-TEST-101"}).json()["items"][0]
    assert p_check["data_source"] == "real"
    assert p_check["available_quantity"] == 50

    # Sales CSV import
    sales_csv = (
        "transaction_code,sale_date,sku,quantity,unit_price,discount_amount,payment_method,channel\n"
        "REAL-POS-001,2026-12-01 11:00:00,REAL-TEST-101,2,35.00,0.00,UPI,in_store_pos\n"
        "REAL-POS-002,2026-12-01 12:00:00,UNKNOWN-SKU-999,1,20.00,0.00,Cash,in_store_pos\n"
    ).encode("utf-8")
    s_res = client.post(
        "/api/imports/sales",
        headers=admin_headers,
        files={"file": ("real_sales.csv", sales_csv, "text/csv")},
    )
    assert s_res.status_code == 200
    s_rep = s_res.json()
    assert s_rep["inserted_rows"] == 1
    assert s_rep["invalid_rows"] == 1
