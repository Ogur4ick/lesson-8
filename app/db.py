import os
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

DEFAULT_DB_URL = "postgresql+psycopg2://postgres:postgres@localhost:5432/orders_db"


class Base(DeclarativeBase):
    pass


engine = create_engine(os.getenv("DATABASE_URL", DEFAULT_DB_URL), future=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)