from decimal import Decimal
import pytest

from app.models import User
from app.service import create_order
from tests.conftest import InMemoryOrderRepo, InMemoryUserRepo


@pytest.mark.unit
def test_isolated_case_one():
    user = User(id=1, email="u1@shop.local", balance=Decimal("60.00"))
    order = create_order(
        user_id=user.id,
        amount=Decimal("15.00"),
        user_repo=InMemoryUserRepo([user]),
        order_repo=InMemoryOrderRepo(),
    )
    assert order.amount == Decimal("15.00")
    assert user.balance == Decimal("45.00")


@pytest.mark.unit
def test_isolated_case_two():
    user = User(id=2, email="u2@shop.local", balance=Decimal("90.00"))
    order = create_order(
        user_id=user.id,
        amount=Decimal("40.00"),
        user_repo=InMemoryUserRepo([user]),
        order_repo=InMemoryOrderRepo(),
    )
    assert order.amount == Decimal("40.00")
    assert user.balance == Decimal("50.00")