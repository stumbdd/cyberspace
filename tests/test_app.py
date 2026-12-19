from unittest.mock import Mock

from fastapi.testclient import TestClient
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session

from database import get_session
from main import app
from models import Tariff

client = TestClient(app)


def test_home(monkeypatch):
    session = Mock(spec=Session)
    tariff = Tariff(id=1, name="VIP", price_per_hour=150, description="Зал VIP")
    session.scalars.return_value.all.return_value = [tariff]
    monkeypatch.setitem(app.dependency_overrides, get_session, lambda: session)

    response = client.get("/")
    assert response.status_code == 200
    assert "Компьютерный клуб" in response.text
    assert "Зал VIP" in response.text
    assert "150 ₽" in response.text


def test_css():
    response = client.get("/static/style.css")
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/css")


def test_status(monkeypatch):
    session = Mock(spec=Session)
    monkeypatch.setitem(app.dependency_overrides, get_session, lambda: session)
    response = client.get("/api/status")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
    session.execute.assert_called_once()


def test_db_error(monkeypatch):
    session = Mock(spec=Session)
    session.execute.side_effect = OperationalError(None, None, Exception())
    monkeypatch.setitem(app.dependency_overrides, get_session, lambda: session)
    response = client.get("/api/status")
    assert response.status_code == 503
    assert response.json()["detail"] == "База данных недоступна"
