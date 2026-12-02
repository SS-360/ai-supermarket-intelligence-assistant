"""AI Shopping Assistant tests: SQL retrieval, RAG, SQLi safety, and anti-hallucination."""

from ai_engine.chatbot.response_validator import validate_response


def test_chatbot_product_price_stock_offer_and_recommendations(client):
    # 1. Price query
    r1 = client.post("/api/chatbot/ask", json={"message": "What is the price of Aavin milk?"})
    assert r1.status_code == 200
    d1 = r1.json()
    assert d1["validation_passed"] is True
    assert any("Aavin" in p["name"] for p in d1["products"])
    assert "28.00" in d1["reply"]

    # 2. Stock query
    r2 = client.post("/api/chatbot/ask", json={"message": "Is rice available?"})
    assert r2.status_code == 200
    d2 = r2.json()
    assert any("Rice" in p["name"] for p in d2["products"])
    assert d2["products"][0]["in_stock"] is True

    # 3. Budget filter under Rs.100
    r3 = client.post("/api/chatbot/ask", json={"message": "Show products under Rs.100"})
    assert r3.status_code == 200
    d3 = r3.json()
    assert len(d3["products"]) >= 1
    assert all(p["price"] <= 100.0 for p in d3["products"])

    # 4. Offers query
    r4 = client.post("/api/chatbot/ask", json={"message": "Which products are currently on offer?"})
    assert r4.status_code == 200
    d4 = r4.json()
    assert any("Bread" in p["name"] for p in d4["products"])

    # 5. Recommendation query
    r5 = client.post("/api/chatbot/ask", json={"message": "What can I buy along with bread?"})
    assert r5.status_code == 200
    d5 = r5.json()
    assert len(d5["recommendations"]) >= 1
    assert any("Butter" in rec["name"] for rec in d5["recommendations"])

    # 6. Category query
    r6 = client.post("/api/chatbot/ask", json={"message": "Which products are available in the dairy category?"})
    assert r6.status_code == 200
    d6 = r6.json()
    assert len(d6["products"]) >= 2
    assert all("Dairy" in p["category"] for p in d6["products"])


def test_chatbot_rag_policy_and_hallucination_prevention(client):
    # Policy RAG query
    rag_res = client.post("/api/chatbot/ask", json={"message": "What is your return and refund policy?"})
    assert rag_res.status_code == 200
    rag_data = rag_res.json()
    assert "rag" in rag_data["retrieval_source"]
    assert "7 days" in rag_data["reply"]

    # Unknown product query must NOT invent prices or products
    unk_res = client.post("/api/chatbot/ask", json={"message": "What is the price of Unicorn Galaxy Candy?"})
    assert unk_res.status_code == 200
    unk_data = unk_res.json()
    assert unk_data["products"] == []
    assert "could not find" in unk_data["reply"].lower()

    # SQL injection attempt must remain harmless and return no bogus data
    sqli_res = client.post("/api/chatbot/ask", json={"message": "'; DROP TABLE products; --"})
    assert sqli_res.status_code == 200
    assert client.get("/api/products").status_code == 200


def test_response_validator_blocks_fabricated_prices():
    passed, reason = validate_response(
        reply="Unicorn Candy costs Rs.999.00 and 50 units are in stock.",
        intent="price_query",
        products=[],
        recommendations=[],
        rag_chunks=[],
    )
    assert passed is False
    assert "Rs.999" in reason
