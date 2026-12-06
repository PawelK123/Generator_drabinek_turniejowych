"""Testy CORS: frontend z dozwolonego adresu może wywoływać API, obcy adres nie."""
from app.core.config import settings


def _preflight(client, origin):
    return client.options(
        "/players",
        headers={"Origin": origin, "Access-Control-Request-Method": "POST"},
    )


def test_allowed_origin_gets_cors_headers(api):
    origin = settings.CORS_ORIGINS[0]
    response = _preflight(api.client, origin)
    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == origin


def test_foreign_origin_is_not_allowed(api):
    response = _preflight(api.client, "https://obca-strona.example")
    assert "access-control-allow-origin" not in response.headers
