"""End-to-end integration tests across Admin, Customer, Stock Alerts, and AI Chatbot."""


def test_end_to_end_admin_product_stock_alert_chatbot_flow(client, admin_headers):
    # 1. Admin creates a new product
    cats = client.get("/api/categories").json()
    cat_id = cats[0]["id"]
    create_res = client.post(
        "/api/products",
        headers=admin_headers,
        json={
            "sku": "INT-GHEE-99",
            "name": "Nandini Pure Cow Ghee",
            "brand": "Nandini",
            "category_id": cat_id,
            "unit": "500 ml",
            "price": 310.00,
            "aisle_location": "Aisle 3 - Ghee Bay",
            "reorder_level": 15,
            "initial_stock": 25,
            "data_source": "real",
        },
    )
    assert create_res.status_code == 201
    prod_id = create_res.json()["id"]

    # 2. Customer searches for the newly created product
    search_res = client.get("/api/products", params={"q": "Nandini"})
    assert search_res.status_code == 200
    assert search_res.json()["items"][0]["available_quantity"] == 25

    # 3. Admin updates stock down to 6 (below reorder_level 15)
    upd_res = client.put(
        f"/api/inventory/{prod_id}",
        headers=admin_headers,
        json={"available_quantity": 6, "reference_note": "Integration test stock check"},
    )
    assert upd_res.status_code == 200
    assert upd_res.json()["is_low_stock"] is True

    # 4. Chatbot retrieves the exact updated stock (6) and price (310)
    chat_res = client.post(
        "/api/chatbot/ask",
        json={"message": "Is Nandini Pure Cow Ghee available and what is the price?"},
    )
    assert chat_res.status_code == 200
    chat_data = chat_res.json()
    assert chat_data["products"][0]["available_quantity"] == 6
    assert "310.00" in chat_data["reply"]
    assert "6 units" in chat_data["reply"]

    # 5. Low-stock alert is active for this product
    alerts = client.get("/api/alerts", headers=admin_headers, params={"alert_type": "low_stock"}).json()
    assert any(a["product_id"] == prod_id and a["status"] == "active" for a in alerts)
