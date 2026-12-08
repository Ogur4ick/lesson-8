from decimal import Decimal
import pytest
from hypothesis import given, strategies as st

from app.models import User
from app.service import ERR_INSUFFICIENT_FUNDS, create_order
from tests.conftest import InMemoryOrderRepo, InMemoryUserRepo

money_st = st.decimals(
    min_value=Decimal("0.01"),
    max_value=Decimal("50000.00"),
    places=2,
    allow_nan=False,
    allow_infinity=False,
)


@pytest.mark.unit
@given(balance=money_st, delta=money_st)
def test_any_amount_above_balance_fails_without_side_effects(
    balance: Decimal, delta: Decimal
):
    user = User(id=1, email="prop@shop.local", balance=balance)
    u_repo = InMemoryUserRepo([user])
    o_repo = InMemoryOrderRepo()

    with pytest.raises(ValueError, match=f"^{ERR_INSUFFICIENT_FUNDS}$"):
        create_order(
            user_id=user.id,
            amount=balance + delta,
            user_repo=u_repo,
            order_repo=o_repo,
        )

    assert user.balance == balance
    assert o_repo.items == []