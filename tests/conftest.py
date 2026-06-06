"""Test fixtures: an isolated in-memory DB and a TestClient with the session
dependency overridden. No real database file, no network."""

from __future__ import annotations

from collections.abc import Callable

import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session, SQLModel, create_engine
from sqlmodel.pool import StaticPool

from linkvault.db import get_session
from linkvault.main import app


@pytest.fixture
def session():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,  # one shared in-memory DB across connections
    )
    SQLModel.metadata.create_all(engine)
    with Session(engine) as session:
        yield session


@pytest.fixture
def client(session):
    # Not using `with TestClient(app)` so the app lifespan (which would touch the
    # real DB) does not run; the override below supplies the test session instead.
    app.dependency_overrides[get_session] = lambda: session
    yield TestClient(app)
    app.dependency_overrides.clear()


@pytest.fixture
def register_login(client) -> Callable[..., dict[str, str]]:
    """Register + log in a user; return an Authorization header dict."""

    def _make(email: str, password: str = "password123") -> dict[str, str]:
        client.post("/auth/register", json={"email": email, "password": password})
        token = client.post(
            "/auth/login", data={"username": email, "password": password}
        ).json()["access_token"]
        return {"Authorization": f"Bearer {token}"}

    return _make
