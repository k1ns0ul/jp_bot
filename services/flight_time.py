"""
Flight time estimation service.

Fetches distance between two cities via distancematrix.ai API
and estimates flight duration based on business jet cruising speed.
Results are cached for 1 hour to reduce API calls.
"""

import logging
from dataclasses import dataclass
from typing import Optional

import aiohttp

from config import settings
from utils.cache import distance_cache

logger = logging.getLogger(__name__)

# Fallback straight-line multiplier when routing data is unavailable
STRAIGHT_LINE_FACTOR = 1.2


@dataclass
class FlightEstimate:
    """Result of a flight time estimation."""

    from_city: str
    to_city: str
    distance_km: Optional[float]
    flight_hours: Optional[float]
    flight_minutes: Optional[int]
    is_estimated: bool  # True if calculated from straight-line distance
    error: Optional[str] = None

    def formatted_duration(self) -> str:
        """Return human-readable flight duration string."""
        if self.flight_hours is None:
            return "не удалось рассчитать"

        hours = int(self.flight_hours)
        minutes = self.flight_minutes or 0

        if hours == 0:
            return f"~{minutes} мин"
        if minutes == 0:
            return f"~{hours} ч"
        return f"~{hours} ч {minutes} мин"

    def formatted_distance(self) -> str:
        """Return human-readable distance string."""
        if self.distance_km is None:
            return "неизвестно"
        return f"~{self.distance_km:,.0f} км".replace(",", " ")


async def get_distance(from_city: str, to_city: str) -> Optional[float]:
    """
    Get road/flight distance between two cities in kilometres.

    First checks the in-memory TTL cache. On miss, queries distancematrix.ai.
    Falls back to None on any API error.

    Args:
        from_city: Departure city name.
        to_city: Destination city name.

    Returns:
        Distance in kilometres, or None if unavailable.
    """
    cache_key = f"dist:{from_city.lower()}:{to_city.lower()}"
    cached = await distance_cache.get(cache_key)
    if cached is not None:
        logger.info("Distance cache hit: %s → %s = %.0f km", from_city, to_city, cached)
        return cached

    if not settings.distance_api_key:
        logger.warning("DISTANCE_API_KEY not set — skipping API call")
        return None

    url = settings.distance_api_url
    params = {
        "origins": from_city,
        "destinations": to_city,
        "key": settings.distance_api_key,
    }

    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(url, params=params, timeout=aiohttp.ClientTimeout(total=10)) as resp:
                if resp.status != 200:
                    logger.error("Distance API HTTP %d for %s → %s", resp.status, from_city, to_city)
                    return None

                data = await resp.json()

        status = data.get("status", "UNKNOWN")
        if status != "OK":
            logger.warning("Distance API status '%s' for %s → %s", status, from_city, to_city)
            return None

        rows = data.get("rows", [])
        if not rows:
            return None

        elements = rows[0].get("elements", [])
        if not elements:
            return None

        element = elements[0]
        el_status = element.get("status", "UNKNOWN")
        if el_status != "OK":
            logger.warning("Element status '%s' for %s → %s", el_status, from_city, to_city)
            return None

        distance_m = element.get("distance", {}).get("value")
        if distance_m is None:
            return None

        distance_km = distance_m / 1000.0
        await distance_cache.set(cache_key, distance_km)
        logger.info("Distance fetched: %s → %s = %.0f km", from_city, to_city, distance_km)
        return distance_km

    except aiohttp.ClientError as exc:
        logger.error("Distance API connection error: %s", exc)
        return None
    except Exception as exc:
        logger.exception("Unexpected error fetching distance: %s", exc)
        return None


def estimate_flight_time(distance_km: float) -> tuple[float, int]:
    """
    Estimate flight duration given a distance.

    Uses configured jet speed (default 800 km/h).

    Args:
        distance_km: Distance in kilometres.

    Returns:
        Tuple of (total_hours: float, remaining_minutes: int).
    """
    speed = settings.jet_speed_kmh
    total_hours = distance_km / speed
    full_hours = int(total_hours)
    minutes = round((total_hours - full_hours) * 60)
    return total_hours, minutes


async def get_flight_estimate(from_city: str, to_city: str) -> FlightEstimate:
    """
    High-level function: get full flight estimate between two cities.

    Tries the distance API first. If unavailable, returns an error estimate.

    Args:
        from_city: Departure city name.
        to_city: Destination city name.

    Returns:
        FlightEstimate dataclass with all computed fields.
    """
    distance_km = await get_distance(from_city, to_city)

    if distance_km is None:
        return FlightEstimate(
            from_city=from_city,
            to_city=to_city,
            distance_km=None,
            flight_hours=None,
            flight_minutes=None,
            is_estimated=False,
            error="Не удалось рассчитать расстояние. Менеджер уточнит детали.",
        )

    total_hours, minutes = estimate_flight_time(distance_km)
    return FlightEstimate(
        from_city=from_city,
        to_city=to_city,
        distance_km=distance_km,
        flight_hours=total_hours,
        flight_minutes=minutes,
        is_estimated=False,
    )
