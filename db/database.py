"""
Async database connection and helper functions.

Uses SQLAlchemy 2.x async engine backed by aiosqlite.
"""

import logging
from contextlib import asynccontextmanager
from typing import AsyncGenerator

from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from config import settings
from db.models import Base, Request, User

logger = logging.getLogger(__name__)

# Module-level engine and session factory (initialised in init_db)
_engine: AsyncEngine | None = None
_async_session: async_sessionmaker[AsyncSession] | None = None


async def init_db() -> None:
    """
    Initialise the database engine and create all tables.

    Must be called once at application startup before any DB access.
    """
    global _engine, _async_session

    _engine = create_async_engine(
        settings.database_url,
        echo=False,
        connect_args={"check_same_thread": False},
    )

    _async_session = async_sessionmaker(
        bind=_engine,
        class_=AsyncSession,
        expire_on_commit=False,
    )

    async with _engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    logger.info("Database initialised: %s", settings.database_url)


@asynccontextmanager
async def get_session() -> AsyncGenerator[AsyncSession, None]:
    """
    Async generator that yields a database session.

    Usage::

        async with get_session() as session:
            ...

    Yields:
        AsyncSession instance.
    """
    if _async_session is None:
        raise RuntimeError("Database not initialised. Call init_db() first.")

    async with _async_session() as session:
        try:
            yield session
        except Exception:
            await session.rollback()
            raise


async def get_or_create_user(
    session: AsyncSession,
    telegram_id: int,
    username: str | None = None,
    first_name: str | None = None,
    last_name: str | None = None,
) -> User:
    """
    Return existing user or create a new one.

    Args:
        session: Active async database session.
        telegram_id: Telegram user ID.
        username: Telegram @username (without @).
        first_name: User's first name.
        last_name: User's last name.

    Returns:
        User ORM instance.
    """
    from sqlalchemy import select

    result = await session.execute(
        select(User).where(User.telegram_id == telegram_id)
    )
    user = result.scalar_one_or_none()

    if user is None:
        user = User(
            telegram_id=telegram_id,
            username=username,
            first_name=first_name,
            last_name=last_name,
        )
        session.add(user)
        await session.flush()
        logger.info("New user created: telegram_id=%d username=%s", telegram_id, username)
    else:
        # Update changeable fields
        if username and user.username != username:
            user.username = username
        if first_name and user.first_name != first_name:
            user.first_name = first_name

    await session.commit()
    return user


async def save_request(session: AsyncSession, user: User, data: dict) -> Request:
    """
    Persist a booking request to the database.

    Args:
        session: Active async database session.
        user: User ORM instance (owner of the request).
        data: Dictionary of request fields from FSM state data.

    Returns:
        Saved Request ORM instance.
    """
    adults = data.get("adults", 1)
    children = data.get("children", 0)

    request = Request(
        user_id=user.id,
        from_city=data.get("from_city", ""),
        to_city=data.get("to_city", ""),
        flight_type=data.get("flight_type"),
        geography=data.get("geography"),
        date=data.get("date"),
        flight_time=data.get("flight_time"),
        urgency=data.get("urgency"),
        adults=adults,
        children=children,
        has_animals=data.get("has_animals", False),
        services=", ".join(data.get("services", [])),
        special_wishes=data.get("special_wishes"),
        phone=data.get("phone"),
        contact_username=data.get("contact_username"),
        passengers=(adults or 0) + (children or 0),
        distance_km=data.get("distance_km"),
        estimated_flight_hours=data.get("estimated_flight_hours"),
        request_type=data.get("request_type", "full"),
    )

    session.add(request)
    await session.commit()
    logger.info(
        "Request saved: id=%d user_id=%d %s→%s",
        request.id, user.id, request.from_city, request.to_city,
    )
    return request
