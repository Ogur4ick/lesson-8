from decimal import Decimal
import pytest

from app.repositories import UserRepository


@pytest.mark.integration
class TestOrdersEndpoint:
    def test_create_order_201_and_sends_notification(
        self, api_client, db_session, monkeypatch
    ):
        calls: list[tuple[str, str]] = []
        monkeypatch.setattr(
            "app.api.notify_user",
            lambda email, text: calls.append((email, text)),
        )

        user = UserRepository(db_session).create(
            email="charlie@shop.local", balance=Decimal("500.00")
        )
        db_session.flush()

        resp = api_client.post(
            "/orders", json={"user_id": user.id, "amount": "99.95"}
        )

        assert resp.status_code == 201
        data = resp.json()
        assert data["user_id"] == user.id
        assert Decimal(data["amount"]) == Decimal("99.95")
        assert data["status"] == "pending"
        assert len(calls) == 1
        assert calls[0][0] == "charlie@shop.local"

    def test_create_order_400_when_balance_too_low(
        self, api_client, db_session, monkeypatch
    ):
        monkeypatch.setattr("app.api.notify_user", lambda email, text: None)

        user = UserRepository(db_session).create(
            email="dave@shop.local", balance=Decimal("5.00")
        )
        db_session.flush()

        resp = api_client.post(
            "/orders", json={"user_id": user.id, "amount": "50.00"}
        )
        assert resp.status_code == 400

    def test_create_order_404_when_user_absent(self, api_client, monkeypatch):
        monkeypatch.setattr("app.api.notify_user", lambda email, text: None)

        resp = api_client.post(
            "/orders", json={"user_id": 123456, "amount": "15.00"}
        )
        assert resp.status_code == 404