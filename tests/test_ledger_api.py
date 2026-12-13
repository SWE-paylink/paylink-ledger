import uuid


def _register(client, phone="01012345678"):
    return client.post("/api/accounts/register", json={"name": "Youssef", "phone_number": phone}).json()


def test_card_top_up_balance_and_history(client):
    wallet = _register(client)["wallet_id"]
    response = client.post(
        f"/api/wallets/{wallet}/top-up",
        json={"amount": "250.50", "method": "CARD", "card_token": "tok_visa"},
    )
    assert response.status_code == 201
    assert response.json()["status"] == "SUCCESS"

    balance = client.get(f"/api/wallets/{wallet}/balance").json()
    assert balance == {"wallet_id": wallet, "currency": "EGP", "available": "250.50", "held": "0.00"}

    history = client.get(f"/api/wallets/{wallet}/history").json()
    assert len(history) == 1
    assert history[0]["entry_type"] == "TOP_UP"
    assert history[0]["amount"] == "250.50"


def test_declined_card_returns_402_with_reason(client):
    wallet = _register(client)["wallet_id"]
    response = client.post(
        f"/api/wallets/{wallet}/top-up",
        json={"amount": 100, "method": "CARD", "card_token": "tok_declined"},
    )
    assert response.status_code == 402
    assert response.json()["failure_reason"] == "Card declined by the issuing bank"
    assert client.get(f"/api/wallets/{wallet}/balance").json()["available"] == "0.00"


def test_cash_top_up_through_agent(client):
    wallet = _register(client)["wallet_id"]
    agent = client.post(
        "/api/agents", json={"name": "Hassan Kiosk", "contact_number": "01099998888", "actor_id": "admin"}
    ).json()
    response = client.post(
        f"/api/wallets/{wallet}/top-up",
        json={"amount": "75", "method": "CASH", "agent_id": agent["agent_id"]},
    )
    assert response.status_code == 201
    assert "Hassan Kiosk" in client.get(f"/api/wallets/{wallet}/history").json()[0]["description"]


def test_validation_and_not_found(client):
    wallet = _register(client)["wallet_id"]
    url = f"/api/wallets/{wallet}/top-up"
    assert client.post(url, json={"amount": 0, "method": "CARD", "card_token": "t"}).status_code == 422
    assert client.post(url, json={"amount": "1.234", "method": "CARD", "card_token": "t"}).status_code == 422
    assert client.post(url, json={"amount": 10, "method": "CARD"}).status_code == 422
    assert client.post(url, json={"amount": 10, "method": "CASH"}).status_code == 422
    unknown_agent = {"amount": 10, "method": "CASH", "agent_id": str(uuid.uuid4())}
    assert client.post(url, json=unknown_agent).status_code == 404
    assert client.get(f"/api/wallets/{uuid.uuid4()}/balance").status_code == 404
    assert client.get(f"/api/wallets/{uuid.uuid4()}/history").status_code == 404
