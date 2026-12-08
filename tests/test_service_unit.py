from decimal import Decimal
import pytest

from app.service import (
    ERR_INSUFFICIENT_FUNDS,
    ERR_INVALID_AMOUNT,
    ERR_USER_NOT_FOUND,
    create_order,
)


@pytest.mark.unit
class TestCreateOrderRules:
    def test_valid_order_debits_balance_and_stores_pending_order(
        self, default_user, user_repo, order_repo
    ):
        order = create_order(
            user_id=default_user.id,
            amount=Decimal("75.25"),
            user_repo=user_repo,
            order_repo=order_repo,
        )

        assert default_user.balance == Decimal("174.75")
        assert len(order_repo.items) == 1
        assert order_repo.items[0] is order
        assert order.user_id == default_user.id
        assert order.amount == Decimal("75.25")
        assert order.status == "pending"

    @pytest.mark.parametrize(
        ("amount", "remaining"),
        [
            pytest.param(Decimal("50.00"), Decimal("200.00"), id="normal_order"),
            pytest.param(Decimal("250.00"), Decimal("0.00"), id="all_balance"),
            pytest.param(Decimal("0.01"), Decimal("249.99"), id="min_cent"),
        ],
    )
    def test_amount_boundaries(
        self, amount, remaining, default_user, user_repo, order_repo
    ):
        order = create_order(
            user_id=default_user.id,
            amount=amount,
            user_repo=user_repo,
            order_repo=order_repo,
        )

        assert default_user.balance == remaining
        assert len(order_repo.items) == 1
        assert order.amount == amount
        assert order.status == "pending"

    def test_amount_exceeding_balance_raises_and_preserves_state(
        self, default_user, user_repo, order_repo
    ):
        before = user_repo.snapshot()

        with pytest.raises(ValueError, match=f"^{ERR_INSUFFICIENT_FUNDS}$"):
            create_order(
                user_id=default_user.id,
                amount=Decimal("250.01"),
                user_repo=user_repo,
                order_repo=order_repo,
            )

        assert user_repo.snapshot() == before
        assert order_repo.items == []

    @pytest.mark.parametrize(
        "bad_amount",
        [
            pytest.param(Decimal("0.00"), id="zero"),
            pytest.param(Decimal("-10.00"), id="negative"),
        ],
    )
    def test_non_positive_amount_raises_and_preserves_state(
        self, bad_amount, default_user, user_repo, order_repo
    ):
        before = user_repo.snapshot()

        with pytest.raises(ValueError, match=f"^{ERR_INVALID_AMOUNT}$"):
            create_order(
                user_id=default_user.id,
                amount=bad_amount,
                user_repo=user_repo,
                order_repo=order_repo,
            )

        assert user_repo.snapshot() == before
        assert order_repo.items == []

    def test_unknown_user_raises_lookup_error_and_preserves_state(
        self, user_repo, order_repo
    ):
        before = user_repo.snapshot()

        with pytest.raises(LookupError, match=f"^{ERR_USER_NOT_FOUND}$"):
            create_order(
                user_id=777,
                amount=Decimal("10.00"),
                user_repo=user_repo,
                order_repo=order_repo,
            )

        assert user_repo.snapshot() == before
        assert order_repo.items == []