from datetime import datetime

import pytest
from fastapi.testclient import TestClient

from api.database import InMemoryRepository
from api.index import app, get_repository
from api.models import SessionDraft


@pytest.fixture
def repository():
    return InMemoryRepository()


@pytest.fixture
def client(repository):
    app.dependency_overrides[get_repository] = lambda: repository
    yield TestClient(app)
    app.dependency_overrides.clear()


@pytest.fixture
def training_session(repository):
    return repository.create_session(
        SessionDraft(
            title="Beginner Jiu Jitsu",
            starts_at=datetime.fromisoformat("2026-07-20T19:00:00+09:00"),
            ends_at=datetime.fromisoformat("2026-07-20T20:30:00+09:00"),
            notes="Bring water and wear comfortable training clothes.",
        )
    )


def test_public_signup_reserves_one_of_twenty_places(client, training_session):
    response = client.post(
        f"/api/sessions/{training_session.id}/signups",
        json={"name": "Alex Kim", "phone": "010-1234-5678"},
    )

    assert response.status_code == 201
    assert response.json()["message"] == "Your spot is reserved. The admin will contact you before training."
    schedule = client.get("/api/sessions").json()
    assert schedule[0]["signup_count"] == 1
    assert schedule[0]["spots_left"] == 19
    assert "phone" not in schedule[0]


def test_full_session_rejects_the_twenty_first_signup(client, training_session):
    for number in range(20):
        response = client.post(
            f"/api/sessions/{training_session.id}/signups",
            json={"name": f"Member {number}", "phone": f"010-0000-{number:04d}"},
        )
        assert response.status_code == 201

    response = client.post(
        f"/api/sessions/{training_session.id}/signups",
        json={"name": "Late Member", "phone": "010-9999-9999"},
    )

    assert response.status_code == 409
    assert response.json()["detail"] == "This session is full. Please contact the admin for changes."


def test_same_phone_cannot_sign_up_twice_for_one_session(client, training_session):
    payload = {"name": "Alex Kim", "phone": "010 1234 5678"}
    assert client.post(f"/api/sessions/{training_session.id}/signups", json=payload).status_code == 201

    response = client.post(f"/api/sessions/{training_session.id}/signups", json=payload)

    assert response.status_code == 409
    assert response.json()["detail"] == "You are already signed up for this session."
