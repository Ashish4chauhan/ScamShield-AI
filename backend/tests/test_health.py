from app.main import health


def test_health_reports_api_and_database():
    response = health()

    assert response["status"] == "ok"
    assert response["database"] == "sqlite"

