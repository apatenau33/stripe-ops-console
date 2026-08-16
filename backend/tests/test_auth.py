def test_register_login_me_flow(client):
    resp = client.post(
        "/auth/register",
        json={"email": "test@example.com", "password": "password123"},
    )
    assert resp.status_code == 201
    token = resp.json()["access_token"]
    assert token

    resp = client.post(
        "/auth/register",
        json={"email": "test@example.com", "password": "password123"},
    )
    assert resp.status_code == 400

    resp = client.post(
        "/auth/login",
        json={"email": "test@example.com", "password": "wrong-password"},
    )
    assert resp.status_code == 401

    resp = client.post(
        "/auth/login",
        json={"email": "test@example.com", "password": "password123"},
    )
    assert resp.status_code == 200
    token = resp.json()["access_token"]

    resp = client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert resp.status_code == 200
    assert resp.json()["email"] == "test@example.com"

    resp = client.get("/auth/me")
    assert resp.status_code == 401


def test_payments_are_scoped_to_owner(client):
    client.post("/auth/register", json={"email": "a@example.com", "password": "password123"})
    token_a = client.post(
        "/auth/login", json={"email": "a@example.com", "password": "password123"}
    ).json()["access_token"]

    client.post("/auth/register", json={"email": "b@example.com", "password": "password123"})
    token_b = client.post(
        "/auth/login", json={"email": "b@example.com", "password": "password123"}
    ).json()["access_token"]

    client.post("/demo/simulate-payment", headers={"Authorization": f"Bearer {token_a}"})

    resp = client.get("/payments", headers={"Authorization": f"Bearer {token_a}"})
    assert len(resp.json()) == 1

    resp = client.get("/payments", headers={"Authorization": f"Bearer {token_b}"})
    assert len(resp.json()) == 0
