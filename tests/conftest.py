import os
from decimal import Decimal
from typing import Generator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session

from app.api import app, get_session
from app.db import Base
from app.models import Order, User


class InMemoryUserRepo:
    def __init__(self, initial_users: list[User] | None = None) -> None:
        self._storage: dict[int, User] = {u.id: u for u in (initial_users or [])}

    def get_by_id(self, user_id: int) -> User | None:
        return self._storage.get(user_id)

    def get_by_email(self, email: str) -> User | None:
        return next((u for u in self._storage.values() if u.email == email), None)

    def snapshot(self) -> dict[int, Decimal]:
        return {uid: user.balance for uid, user in self._storage.items()}


class InMemoryOrderRepo:
    def __init__(self) -> None:
        self._seq = 1
        self.items: list[Order] = []

    def add(self, order: Order) -> Order:
        if order.id is None:
            order.id = self._seq
            self._seq += 1
        self.items.append(order)
        return order

    def get_by_id(self, order_id: int) -> Order | None:
        return next((o for o in self.items if o.id == order_id), None)


@pytest.fixture
def default_user() -> User:
    return User(id=10, email="alice@shop.local", balance=Decimal("250.00"))


@pytest.fixture
def user_repo(default_user: User) -> InMemoryUserRepo:
    return InMemoryUserRepo([default_user])


@pytest.fixture
def order_repo() -> InMemoryOrderRepo:
    return InMemoryOrderRepo()


@pytest.fixture(scope="session")
def test_engine() -> Generator[Engine, None, None]:
    url = os.getenv("TEST_DATABASE_URL")
    if not url:
        pytest.fail("Не задана переменная TEST_DATABASE_URL для тестовой БД PostgreSQL.")

    eng = create_engine(url, future=True)
    Base.metadata.create_all(eng)
    try:
        yield eng
    finally:
        Base.metadata.drop_all(eng)
        eng.dispose()


@pytest.fixture
def db_session(test_engine: Engine) -> Generator[Session, None, None]:
    conn = test_engine.connect()
    outer_tx = conn.begin()
    session = Session(bind=conn, join_transaction_mode="create_savepoint")
    try:
        yield session
    finally:
        session.close()
        outer_tx.rollback()
        conn.close()


@pytest.fixture
def api_client(db_session: Session) -> Generator[TestClient, None, None]:
    def _override_session() -> Generator[Session, None, None]:
        yield db_session

    app.dependency_overrides[get_session] = _override_session
    try:
        with TestClient(app) as client:
            yield client
    finally:
        app.dependency_overrides.clear()