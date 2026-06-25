"""
Configuration module for the aviation bot.
Loads settings from environment variables via .env file.
"""

import os
from dataclasses import dataclass, field

from dotenv import load_dotenv

load_dotenv()


@dataclass
class Settings:
    """Application settings loaded from environment variables."""

    # Telegram Bot
    bot_token: str = field(default_factory=lambda: os.getenv("BOT_TOKEN", ""))

    # Distance Matrix API
    distance_api_key: str = field(
        default_factory=lambda: os.getenv("DISTANCE_API_KEY", "")
    )
    distance_api_url: str = field(
        default_factory=lambda: os.getenv(
            "DISTANCE_API_URL",
            "https://api.distancematrix.ai/maps/api/distancematrix/json",
        )
    )

    # Database
    database_url: str = field(
        default_factory=lambda: os.getenv(
            "DATABASE_URL", "sqlite+aiosqlite:///./aviation.db"
        )
    )

    # Admin
    admin_chat_id: int = field(
        default_factory=lambda: int(os.getenv("ADMIN_CHAT_ID", "0"))
    )

    # Cache
    cache_ttl_seconds: int = field(
        default_factory=lambda: int(os.getenv("CACHE_TTL_SECONDS", "3600"))
    )

    # Flight speed for estimation (km/h)
    jet_speed_kmh: int = field(
        default_factory=lambda: int(os.getenv("JET_SPEED_KMH", "800"))
    )

    def validate(self) -> None:
        """Raise ValueError if required settings are missing."""
        if not self.bot_token:
            raise ValueError("BOT_TOKEN is required")


settings = Settings()
