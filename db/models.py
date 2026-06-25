"""
SQLAlchemy ORM models for the aviation bot database.

Tables:
    users   — registered Telegram users
    requests — flight booking requests
"""

from datetime import datetime

from sqlalchemy import (
    BigInteger,
    Boolean,
    Column,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    func,
)
from sqlalchemy.orm import DeclarativeBase, relationship


class Base(DeclarativeBase):
    """Base class for all ORM models."""
    pass


class User(Base):
    """Telegram user record."""

    __tablename__ = "users"

    id = Column(Integer, primary_key=True, autoincrement=True)
    telegram_id = Column(BigInteger, unique=True, nullable=False, index=True)
    username = Column(String(64), nullable=True)
    phone = Column(String(32), nullable=True)
    first_name = Column(String(64), nullable=True)
    last_name = Column(String(64), nullable=True)
    created_at = Column(DateTime, server_default=func.now(), nullable=False)
    updated_at = Column(DateTime, onupdate=func.now(), nullable=True)

    requests = relationship("Request", back_populates="user", lazy="select")

    def __repr__(self) -> str:
        return f"<User id={self.id} telegram_id={self.telegram_id} username={self.username!r}>"


class Request(Base):
    """Flight booking request submitted by a user."""

    __tablename__ = "requests"

    id = Column(Integer, primary_key=True, autoincrement=True)

    # Foreign key to users table
    user_id = Column(
        Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )

    # Route
    from_city = Column(String(100), nullable=False)
    to_city = Column(String(100), nullable=False)

    # Flight details
    flight_type = Column(String(64), nullable=True)      # e.g. "Бизнес-джет"
    geography = Column(String(64), nullable=True)         # e.g. "Европа"
    date = Column(String(20), nullable=True)              # YYYY-MM-DD
    flight_time = Column(String(20), nullable=True)       # HH:MM or "как можно скорее"
    urgency = Column(String(32), nullable=True)

    # Passengers
    adults = Column(Integer, nullable=True, default=1)
    children = Column(Integer, nullable=True, default=0)
    has_animals = Column(Boolean, nullable=True, default=False)

    # Additional services (comma-separated)
    services = Column(Text, nullable=True)
    special_wishes = Column(Text, nullable=True)

    # Contact
    phone = Column(String(32), nullable=True)
    contact_username = Column(String(64), nullable=True)

    # Computed
    passengers = Column(Integer, nullable=True)           # adults + children
    distance_km = Column(Integer, nullable=True)
    estimated_flight_hours = Column(String(20), nullable=True)

    # Meta
    request_type = Column(String(20), nullable=False, default="full")  # full | quick
    created_at = Column(DateTime, server_default=func.now(), nullable=False)

    user = relationship("User", back_populates="requests")

    def __repr__(self) -> str:
        return (
            f"<Request id={self.id} {self.from_city!r}→{self.to_city!r} "
            f"date={self.date!r} type={self.flight_type!r}>"
        )
