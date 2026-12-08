from decimal import Decimal
from typing import Generator

from fastapi import Depends, FastAPI, HTTPException, status
from pydantic import BaseModel, ConfigDict
from sqlalchemy.orm import Session

from app.db import SessionLocal
from app.notifications import notify_user
from app.repositories import UserRepository
from app.service import checkout_order

app = FastAPI(title="Orders Service")


class CreateOrderPayload(BaseModel):
    user_id: int
    amount: Decimal


class OrderOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    amount: Decimal
    status: str


def get_session() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@app.post("/orders", response_model=OrderOut, status_code=status.HTTP_201_CREATED)
def post_order(
    payload: CreateOrderPayload,
    session: Session = Depends(get_session),
) -> OrderOut:
    try:
        order = checkout_order(
            session=session,
            user_id=payload.user_id,
            amount=payload.amount,
        )
    except LookupError as err:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail=str(err)
        ) from err
    except ValueError as err:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail=str(err)
        ) from err

    user = UserRepository(session).get_by_id(order.user_id)
    if user is not None:
        notify_user(user.email, f"Создан заказ #{order.id} на {order.amount}")

    return OrderOut.model_validate(order)