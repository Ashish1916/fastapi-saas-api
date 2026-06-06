import stripe

from linkvault.config import settings


def test_checkout_requires_configuration(client, register_login):
    headers = register_login("a@example.com")
    # default settings have no Stripe keys -> billing unavailable
    assert client.post("/billing/checkout", headers=headers).status_code == 503


def test_checkout_returns_url(client, register_login, monkeypatch):
    monkeypatch.setattr(settings, "stripe_api_key", "sk_test_123")
    monkeypatch.setattr(settings, "stripe_price_id", "price_123")

    class _Checkout:
        url = "https://checkout.stripe.test/session/abc"

    monkeypatch.setattr(
        stripe.checkout.Session, "create", staticmethod(lambda **kwargs: _Checkout())
    )

    headers = register_login("b@example.com")
    r = client.post("/billing/checkout", headers=headers)
    assert r.status_code == 200
    assert r.json()["checkout_url"].startswith("https://checkout.stripe.test")


def _fake_event(monkeypatch, event):
    monkeypatch.setattr(
        stripe.Webhook, "construct_event", staticmethod(lambda payload, sig, secret: event)
    )


def test_webhook_upgrades_then_downgrades(client, register_login, monkeypatch):
    headers = register_login("c@example.com")
    uid = client.get("/auth/me", headers=headers).json()["id"]
    assert client.get("/auth/me", headers=headers).json()["plan"] == "free"

    _fake_event(monkeypatch, {
        "type": "checkout.session.completed",
        "data": {"object": {
            "client_reference_id": str(uid), "customer": "cus_1", "subscription": "sub_1",
        }},
    })
    assert client.post("/billing/webhook", content=b"{}",
                       headers={"stripe-signature": "sig"}).status_code == 200
    assert client.get("/auth/me", headers=headers).json()["plan"] == "pro"

    _fake_event(monkeypatch, {
        "type": "customer.subscription.deleted",
        "data": {"object": {"id": "sub_1"}},
    })
    assert client.post("/billing/webhook", content=b"{}",
                       headers={"stripe-signature": "sig"}).status_code == 200
    assert client.get("/auth/me", headers=headers).json()["plan"] == "free"


def test_pro_user_bypasses_free_limit(client, register_login, monkeypatch):
    monkeypatch.setattr(settings, "free_tier_bookmark_limit", 1)
    headers = register_login("d@example.com")
    uid = client.get("/auth/me", headers=headers).json()["id"]

    _fake_event(monkeypatch, {
        "type": "checkout.session.completed",
        "data": {"object": {
            "client_reference_id": str(uid), "customer": "c", "subscription": "s",
        }},
    })
    client.post("/billing/webhook", content=b"{}", headers={"stripe-signature": "x"})

    # pro user can exceed the (now 1) free-tier limit
    for i in range(3):
        assert client.post("/bookmarks", json={"url": f"https://p{i}.com"},
                           headers=headers).status_code == 201
