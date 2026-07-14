from datetime import datetime

import pytest
from fastapi.testclient import TestClient

from api.database import InMemoryRepository, TrainingSession, hour_periods
from api.index import app, get_repository
from api.models import SessionDraft, SignupRequest


@pytest.fixture
def repository():
    return InMemoryRepository()


@pytest.fixture
def client(repository, monkeypatch):
    monkeypatch.setenv("ADMIN_USERNAME", "2idsbdeumt")
    monkeypatch.setenv("ADMIN_PASSWORD", "1q2w3e4r!!")
    monkeypatch.setenv("JWT_SECRET", "test-only-secret")
    app.dependency_overrides[get_repository] = lambda: repository
    yield TestClient(app)
    app.dependency_overrides.clear()


@pytest.fixture
def admin_token(client):
    response = client.post("/api/admin/login", json={"username": "2idsbdeumt", "password": "1q2w3e4r!!"})
    assert response.status_code == 200
    return response.json()["access_token"]


def auth(token):
    return {"Authorization": f"Bearer {token}"}


def test_admin_login_rejects_the_wrong_password(client):
    response = client.post("/api/admin/login", json={"username": "2idsbdeumt", "password": "wrong-password"})

    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid administrator credentials."


def test_admin_can_create_list_update_and_delete_a_training_session(client, admin_token):
    draft = {
        "title": "Open Mat",
        "starts_at": "2026-07-20T19:00:00+09:00",
        "ends_at": "2026-07-20T20:30:00+09:00",
        "notes": "All levels welcome.",
    }
    created = client.post("/api/admin/sessions", json=draft, headers=auth(admin_token))

    assert created.status_code == 201
    session_id = created.json()["id"]
    assert client.get(f"/api/admin/sessions/{session_id}/signups").status_code == 401
    updated = client.patch(f"/api/admin/sessions/{session_id}", json={"title": "Open Mat + Drills"}, headers=auth(admin_token))
    assert updated.status_code == 200
    assert updated.json()["title"] == "Open Mat + Drills"
    deleted = client.delete(f"/api/admin/sessions/{session_id}", headers=auth(admin_token))
    assert deleted.status_code == 204


def test_admin_sees_phone_numbers_and_marks_real_attendance(client, repository, admin_token):
    session = repository.create_session(
        SessionDraft(
            title="Fundamentals",
            starts_at=datetime.fromisoformat("2026-07-10T19:00:00+09:00"),
            ends_at=datetime.fromisoformat("2026-07-10T20:00:00+09:00"),
        )
    )
    signup = repository.add_signup(session.id, SignupRequest(name="Alex Kim", phone="010-1234-5678"))

    attendees = client.get(f"/api/admin/sessions/{session.id}/signups", headers=auth(admin_token))
    assert attendees.status_code == 200
    assert attendees.json()[0]["phone"] == "010-1234-5678"
    marked = client.patch(f"/api/admin/signups/{signup.id}", json={"attended": True}, headers=auth(admin_token))
    assert marked.status_code == 200
    assert marked.json()["attended"] is True


def test_stats_keep_signup_and_attendance_totals_separate(client, repository, admin_token, monkeypatch):
    monkeypatch.setattr("api.database.now_in_seoul", lambda: datetime.fromisoformat("2026-07-13T12:00:00+09:00"))
    week_session = repository.create_session(
        SessionDraft(title="Week training", starts_at=datetime.fromisoformat("2026-07-13T08:00:00+09:00"), ends_at=datetime.fromisoformat("2026-07-13T09:00:00+09:00"))
    )
    month_session = repository.create_session(
        SessionDraft(title="Month training", starts_at=datetime.fromisoformat("2026-07-01T18:00:00+09:00"), ends_at=datetime.fromisoformat("2026-07-01T20:00:00+09:00"))
    )
    old_session = repository.create_session(
        SessionDraft(title="Previous year", starts_at=datetime.fromisoformat("2025-12-31T18:00:00+09:00"), ends_at=datetime.fromisoformat("2025-12-31T19:00:00+09:00"))
    )
    first = repository.add_signup(week_session.id, SignupRequest(name="Member One", phone="010-1111-1111"))
    repository.add_signup(month_session.id, SignupRequest(name="Member One", phone="010-1111-1111"))
    repository.add_signup(old_session.id, SignupRequest(name="Member Two", phone="010-2222-2222"))
    repository.set_attendance(first.id, True)

    response = client.get("/api/admin/stats", headers=auth(admin_token))

    assert response.status_code == 200
    member = next(item for item in response.json()["members"] if item["name"] == "Member One")
    assert member["signups"] == 2
    assert member["attendances"] == 1
    assert response.json()["hours"] == {"week": 1.0, "month": 3.0, "quarter": 3.0, "year": 3.0, "all_time": 4.0}


def test_held_hour_totals_exclude_future_sessions(monkeypatch):
    monkeypatch.setattr("api.database.now_in_seoul", lambda: datetime.fromisoformat("2026-07-13T12:00:00+09:00"))
    sessions = [
        TrainingSession(1, "Completed", datetime.fromisoformat("2026-07-13T08:00:00+09:00"), datetime.fromisoformat("2026-07-13T09:00:00+09:00"), ""),
        TrainingSession(2, "Upcoming", datetime.fromisoformat("2026-07-14T18:00:00+09:00"), datetime.fromisoformat("2026-07-14T20:00:00+09:00"), ""),
    ]

    assert hour_periods(sessions) == {"week": 1.0, "month": 1.0, "quarter": 1.0, "year": 1.0, "all_time": 1.0}


def test_week_hours_handle_a_sunday_at_the_start_of_a_month(monkeypatch):
    monkeypatch.setattr("api.database.now_in_seoul", lambda: datetime.fromisoformat("2026-08-02T12:00:00+09:00"))
    sessions = [
        TrainingSession(1, "Monday training", datetime.fromisoformat("2026-07-27T18:00:00+09:00"), datetime.fromisoformat("2026-07-27T19:00:00+09:00"), ""),
    ]

    assert hour_periods(sessions)["week"] == 1.0
