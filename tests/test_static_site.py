from fastapi.testclient import TestClient

from api.index import app


def test_fastapi_serves_the_built_solid_site_at_the_root() -> None:
    response = TestClient(app).get("/")

    assert response.status_code == 200
    assert "2ID Jiu Jitsu" in response.text
