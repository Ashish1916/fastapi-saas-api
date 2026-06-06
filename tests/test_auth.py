def test_register_returns_free_user(client):
    r = client.post("/auth/register", json={"email": "a@b.com", "password": "password123"})
    assert r.status_code == 201
    body = r.json()
    assert body["email"] == "a@b.com"
    assert body["plan"] == "free"
    assert "hashed_password" not in body  # never leak the hash


def test_duplicate_email_rejected(client):
    client.post("/auth/register", json={"email": "a@b.com", "password": "password123"})
    r = client.post("/auth/register", json={"email": "a@b.com", "password": "password123"})
    assert r.status_code == 409


def test_login_and_me(client):
    client.post("/auth/register", json={"email": "a@b.com", "password": "password123"})
    r = client.post("/auth/login", data={"username": "a@b.com", "password": "password123"})
    assert r.status_code == 200
    token = r.json()["access_token"]
    me = client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    assert me.json()["email"] == "a@b.com"


def test_login_wrong_password(client):
    client.post("/auth/register", json={"email": "a@b.com", "password": "password123"})
    r = client.post("/auth/login", data={"username": "a@b.com", "password": "nope"})
    assert r.status_code == 401


def test_protected_route_requires_token(client):
    assert client.get("/bookmarks").status_code == 401
    assert client.get("/auth/me").status_code == 401


def test_garbage_token_rejected(client):
    r = client.get("/bookmarks", headers={"Authorization": "Bearer not-a-jwt"})
    assert r.status_code == 401
