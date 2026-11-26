import os
from collections.abc import Generator

from sqlalchemy import create_engine, event, inspect, text
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker
from sqlalchemy.pool import StaticPool


DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./opsbridge.sqlite3")
if DATABASE_URL.startswith("postgres://"):
    DATABASE_URL = DATABASE_URL.replace("postgres://", "postgresql+psycopg://", 1)
elif DATABASE_URL.startswith("postgresql://"):
    DATABASE_URL = DATABASE_URL.replace("postgresql://", "postgresql+psycopg://", 1)
engine_options = {"connect_args": {"check_same_thread": False}} if DATABASE_URL.startswith("sqlite") else {}
if DATABASE_URL.startswith("sqlite") and (":memory:" in DATABASE_URL or DATABASE_URL in {"sqlite://", "sqlite:///:memory:"}):
    engine_options["poolclass"] = StaticPool
engine = create_engine(DATABASE_URL, **engine_options)
if DATABASE_URL.startswith("sqlite"):
    @event.listens_for(engine, "connect")
    def enable_sqlite_foreign_keys(connection, _record) -> None:
        cursor = connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db() -> None:
    from app import models  # noqa: F401

    Base.metadata.create_all(bind=engine)
    existing_columns = {column["name"] for column in inspect(engine).get_columns("exceptions")}
    with engine.begin() as connection:
        if "rule_id" not in existing_columns:
            connection.execute(
                text("ALTER TABLE exceptions ADD COLUMN rule_id VARCHAR(80) NOT NULL DEFAULT 'unclassified'")
            )
        if "updated_at" not in existing_columns:
            timestamp_type = "TIMESTAMP WITH TIME ZONE" if engine.dialect.name == "postgresql" else "TIMESTAMP"
            connection.execute(
                text(f"ALTER TABLE exceptions ADD COLUMN updated_at {timestamp_type} NOT NULL DEFAULT CURRENT_TIMESTAMP")
            )
        connection.execute(
            text(
                "UPDATE exceptions SET rule_id = CASE exception_type "
                "WHEN 'STOCK_SHORTAGE' THEN 'stock_shortage.v1' "
                "WHEN 'SUPPLIER_DELAY' THEN 'supplier_delay.v1' "
                "WHEN 'INVOICE_MISMATCH' THEN 'invoice_mismatch.v1' "
                "ELSE 'unclassified' END WHERE rule_id = 'unclassified'"
            )
        )
