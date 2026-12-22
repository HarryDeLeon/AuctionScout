from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import inspect

from app.api.auth import router as auth_router
from app.api.comparables import router as comparables_router
from app.api.debug import router as debug_router
from app.api.ebay_webhooks import router as ebay_webhooks_router
from app.api.events import router as events_router
from app.api.lots import router as lots_router
from app.api.searches import router as searches_router
from app.api.system import router as system_router
from app.auth import hash_password
from app.config import settings
from app.db import engine, SessionLocal
from app.models import Base, User
from sqlalchemy.sql import select


def _ensure_search_columns(sync_conn) -> None:
    inspector = inspect(sync_conn)
    columns = {col["name"] for col in inspector.get_columns("searches")}
    if "name" not in columns:
        sync_conn.exec_driver_sql("ALTER TABLE searches ADD COLUMN name VARCHAR(160)")
    if "price_sort_order" not in columns:
        sync_conn.exec_driver_sql("ALTER TABLE searches ADD COLUMN price_sort_order VARCHAR(4) DEFAULT 'asc'")
    if "include_sold_items" not in columns:
        sync_conn.exec_driver_sql("ALTER TABLE searches ADD COLUMN include_sold_items INTEGER DEFAULT 0")


def _ensure_comparable_columns(sync_conn) -> None:
    inspector = inspect(sync_conn)
    columns = {col["name"] for col in inspector.get_columns("comparables")}
    if "price_type" not in columns:
        sync_conn.exec_driver_sql("ALTER TABLE comparables ADD COLUMN price_type VARCHAR(30) DEFAULT 'unknown'")
    if "original_price" not in columns:
        sync_conn.exec_driver_sql("ALTER TABLE comparables ADD COLUMN original_price FLOAT")
    if "original_currency" not in columns:
        sync_conn.exec_driver_sql("ALTER TABLE comparables ADD COLUMN original_currency VARCHAR(5)")
    if "normalized_price_cad" not in columns:
        sync_conn.exec_driver_sql("ALTER TABLE comparables ADD COLUMN normalized_price_cad FLOAT")
    if "fx_rate" not in columns:
        sync_conn.exec_driver_sql("ALTER TABLE comparables ADD COLUMN fx_rate FLOAT")
    if "fx_rate_source" not in columns:
        sync_conn.exec_driver_sql("ALTER TABLE comparables ADD COLUMN fx_rate_source VARCHAR(80)")
    if "fx_rate_timestamp" not in columns:
        sync_conn.exec_driver_sql("ALTER TABLE comparables ADD COLUMN fx_rate_timestamp VARCHAR(80)")
    if "match_score" not in columns:
        sync_conn.exec_driver_sql("ALTER TABLE comparables ADD COLUMN match_score FLOAT")
    if "match_decision" not in columns:
        sync_conn.exec_driver_sql("ALTER TABLE comparables ADD COLUMN match_decision VARCHAR(30) DEFAULT 'pending'")
    if "match_reasons" not in columns:
        sync_conn.exec_driver_sql("ALTER TABLE comparables ADD COLUMN match_reasons JSON")
    if "conflict_reasons" not in columns:
        sync_conn.exec_driver_sql("ALTER TABLE comparables ADD COLUMN conflict_reasons JSON")
    if "user_decision" not in columns:
        sync_conn.exec_driver_sql("ALTER TABLE comparables ADD COLUMN user_decision VARCHAR(20) DEFAULT 'pending'")
    if "user_decision_note" not in columns:
        sync_conn.exec_driver_sql("ALTER TABLE comparables ADD COLUMN user_decision_note TEXT")
    if "user_decision_at" not in columns:
        sync_conn.exec_driver_sql("ALTER TABLE comparables ADD COLUMN user_decision_at VARCHAR(80)")


async def _create_default_users(session) -> None:
    stmt = select(User).where(User.username.in_(["user1", "user2"]))
    result = await session.execute(stmt)
    existing = result.scalars().all()

    for user in existing:
        await session.delete(user)

    if existing:
        await session.commit()

    user1 = User(
        username="user1",
        hashed_password=hash_password("langley001"),
    )
    user2 = User(
        username="user2",
        hashed_password=hash_password("langley002"),
    )
    session.add(user1)
    session.add(user2)
    await session.commit()


@asynccontextmanager
async def lifespan(_: FastAPI):
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
        await conn.run_sync(_ensure_search_columns)
        await conn.run_sync(_ensure_comparable_columns)

    async with SessionLocal() as session:
        await _create_default_users(session)

    yield


app = FastAPI(title=settings.app_name, lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in settings.allowed_origins.split(",") if o.strip()] or ["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router)
app.include_router(debug_router)
app.include_router(ebay_webhooks_router)
app.include_router(system_router)
app.include_router(searches_router)
app.include_router(lots_router)
app.include_router(events_router)
app.include_router(comparables_router)
