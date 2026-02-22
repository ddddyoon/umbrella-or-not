import os
from dataclasses import dataclass

from dotenv import load_dotenv


@dataclass(frozen=True)
class Config:
    api_key: str
    lat: float
    lon: float
    tz: str
    check_hours: int


def _require(name: str) -> str:
    value = os.getenv(name)
    if value is None or value.strip() == "":
        raise ValueError(f"Missing required env: {name}")
    return value.strip()


def load_config() -> Config:
    load_dotenv()

    api_key = _require("OWM_API_KEY")
    lat = float(_require("LAT"))
    lon = float(_require("LON"))
    tz = _require("TZ")
    check_hours_raw = os.getenv("CHECK_HOURS", "12").strip()

    try:
        check_hours = int(check_hours_raw)
    except ValueError as exc:
        raise ValueError("CHECK_HOURS must be an integer") from exc

    if check_hours <= 0:
        raise ValueError("CHECK_HOURS must be > 0")

    return Config(
        api_key=api_key,
        lat=lat,
        lon=lon,
        tz=tz,
        check_hours=check_hours,
    )
