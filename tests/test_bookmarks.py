from linkvault.config import settings


def test_create_and_list_bookmark(client, register_login):
    headers = register_login("u@example.com")
    r = client.post(
        "/bookmarks", json={"url": "https://example.com", "title": "Example"}, headers=headers
    )
    assert r.status_code == 201
    assert r.json()["title"] == "Example"

    listed = client.get("/bookmarks", headers=headers).json()
    assert len(listed) == 1
    assert listed[0]["url"] == "https://example.com/"


def test_tenant_isolation(client, register_login):
    alice = register_login("alice@example.com")
    bob = register_login("bob@example.com")

    created = client.post("/bookmarks", json={"url": "https://a.com"}, headers=alice)
    bookmark_id = created.json()["id"]

    # bob sees none of alice's bookmarks
    assert client.get("/bookmarks", headers=bob).json() == []
    # bob cannot delete alice's bookmark (404, not 403 — don't reveal existence)
    assert client.delete(f"/bookmarks/{bookmark_id}", headers=bob).status_code == 404
    # alice can
    assert client.delete(f"/bookmarks/{bookmark_id}", headers=alice).status_code == 204
    assert client.get("/bookmarks", headers=alice).json() == []


def test_free_tier_limit_enforced(client, register_login, monkeypatch):
    monkeypatch.setattr(settings, "free_tier_bookmark_limit", 2)
    headers = register_login("c@example.com")

    for i in range(2):
        assert (
            client.post("/bookmarks", json={"url": f"https://x{i}.com"}, headers=headers).status_code
            == 201
        )
    blocked = client.post("/bookmarks", json={"url": "https://x3.com"}, headers=headers)
    assert blocked.status_code == 402


def test_invalid_url_rejected(client, register_login):
    headers = register_login("d@example.com")
    r = client.post("/bookmarks", json={"url": "not-a-url"}, headers=headers)
    assert r.status_code == 422
