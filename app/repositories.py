from decimal import Decimal
from typing import Protocol
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Order, User


class UserRepoProtocol(Protocol):
    def get_by_id(self, user_id: int) -> User | None: ...
    def get_by_email(self, email: str) -> User | None: ...


class OrderRepoProtocol(Protocol):
    def add(self, order: Order) -> Order: ...
    def get_by_id(self, order_id: int) -> Order | None: ...


class UserRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def create(self, email: str, balance: Decimal = Decimal("0.00")) -> User:
        entity = User(email=email, balance=balance)
        self._session.add(entity)
        return entity

    def get_by_id(self, user_id: int) -> User | None:
        return self._session.get(User, user_id)

    def get_by_email(self, email: str) -> User | None:
        stmt = select(User).where(User.email == email)
        return self._session.scalar(stmt)


class OrderRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def add(self, order: Order) -> Order:
        self._session.add(order)
        return order

    def get_by_id(self, order_id: int) -> Order | None:
        return self._session.get(Order, order_id)

    def list_by_user(self, user_id: int) -> list[Order]:
        stmt = select(Order).where(Order.user_id == user_id)
        return list(self._session.scalars(stmt).all())