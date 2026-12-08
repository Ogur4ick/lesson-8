from decimal import Decimal
import pytest
from sqlalchemy import select

from app.models import Order, User
from app.repositories import OrderRepository, UserRepository
from app.service import cancel_order, create_order


@pytest.mark.integration
class TestOrderPersistence:
    def test_create_order_saves_order_and_updates_balance_in_postgres(self, db_session):
        u_repo = UserRepository(db_session)
        o_repo = OrderRepository(db_session)

        user = u_repo.create(email="bob@shop.local", balance=Decimal("300.00"))
        db_session.flush()

        order = create_order(
            user_id=user.id,
            amount=Decimal("120.50"),
            user_repo=u_repo,
            order_repo=o_repo,
        )
        db_session.flush()

        stored_order = db_session.scalar(select(Order).where(Order.id == order.id))
        stored_user = db_session.get(User, user.id)

        assert stored_order is not None
        assert stored_order.amount == Decimal("120.50")
        assert stored_order.status == "pending"
        assert stored_user is not None
        assert stored_user.balance == Decimal("179.50")

    def test_cancel_missing_order_preserves_outer_transaction(self, db_session):
        with pytest.raises(LookupError, match="^Заказ не найден$"):
            cancel_order(db_session, order_id=888888)

        assert db_session.get_bind().in_transaction()