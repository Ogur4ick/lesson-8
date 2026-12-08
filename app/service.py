from decimal import Decimal
from sqlalchemy.orm import Session

from app.models import Order
from app.repositories import (
    OrderRepoProtocol,
    OrderRepository,
    UserRepoProtocol,
    UserRepository,
)

ERR_INVALID_AMOUNT = "Сумма заказа должна быть больше нуля"
ERR_USER_NOT_FOUND = "Пользователь не найден"
ERR_INSUFFICIENT_FUNDS = "Недостаточно средств на балансе"
ERR_ORDER_NOT_FOUND = "Заказ не найден"


def create_order(
    user_id: int,
    amount: Decimal,
    user_repo: UserRepoProtocol,
    order_repo: OrderRepoProtocol,
) -> Order:
    if amount <= Decimal("0.00"):
        raise ValueError(ERR_INVALID_AMOUNT)

    user = user_repo.get_by_id(user_id)
    if user is None:
        raise LookupError(ERR_USER_NOT_FOUND)

    if user.balance < amount:
        raise ValueError(ERR_INSUFFICIENT_FUNDS)

    user.balance = user.balance - amount
    order = Order(user_id=user.id, amount=amount, status="pending")
    return order_repo.add(order)


def checkout_order(session: Session, user_id: int, amount: Decimal) -> Order:
    order = create_order(
        user_id=user_id,
        amount=amount,
        user_repo=UserRepository(session),
        order_repo=OrderRepository(session),
    )
    session.commit()
    session.refresh(order)
    return order


def cancel_order(session: Session, order_id: int) -> Order:
    order_repo = OrderRepository(session)
    order = order_repo.get_by_id(order_id)
    if order is None:
        session.rollback()
        raise LookupError(ERR_ORDER_NOT_FOUND)

    order.status = "cancelled"
    if order.user is not None:
        order.user.balance = order.user.balance + order.amount
    session.commit()
    session.refresh(order)
    return order