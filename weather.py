from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List

import pytz
import requests


API_URL = "https://api.openweathermap.org/data/3.0/onecall"
GEO_URL = "https://api.openweathermap.org/geo/1.0/direct"


def fetch_onecall(api_key: str, lat: float, lon: float) -> Dict[str, Any]:
    params = {
        "lat": lat,
        "lon": lon,
        "appid": api_key,
        "units": "metric",
        "exclude": "minutely,alerts",
    }
    try:
        resp = requests.get(API_URL, params=params, timeout=10)
    except requests.RequestException as exc:
        raise RuntimeError(f"Network error: {exc}") from exc

    if resp.status_code != 200:
        detail = ""
        try:
            payload = resp.json()
            detail = payload.get("message", "")
        except ValueError:
            detail = resp.text.strip()
        msg = f"API error {resp.status_code}"
        if detail:
            msg = f"{msg}: {detail}"
        raise RuntimeError(msg)

    return resp.json()


def fetch_geocode(api_key: str, query: str, limit: int = 5) -> List[Dict[str, Any]]:
    params = {
        "q": query,
        "limit": limit,
        "appid": api_key,
    }
    try:
        resp = requests.get(GEO_URL, params=params, timeout=10)
    except requests.RequestException as exc:
        raise RuntimeError(f"Network error: {exc}") from exc

    if resp.status_code != 200:
        detail = ""
        try:
            payload = resp.json()
            detail = payload.get("message", "")
        except ValueError:
            detail = resp.text.strip()
        msg = f"API error {resp.status_code}"
        if detail:
            msg = f"{msg}: {detail}"
        raise RuntimeError(msg)

    return resp.json()


def _dt_from_ts(ts: int, tz_name: str) -> datetime:
    tz = pytz.timezone(tz_name)
    return datetime.fromtimestamp(ts, tz=tz)


def summarize(data: Dict[str, Any], tz_name: str, check_hours: int) -> Dict[str, Any]:
    current = data.get("current", {})
    daily = data.get("daily", [])
    hourly = data.get("hourly", [])

    if not daily or not hourly:
        raise RuntimeError("API response missing daily/hourly data")

    today = daily[0]
    min_temp = today.get("temp", {}).get("min")
    max_temp = today.get("temp", {}).get("max")
    feels_like = current.get("feels_like")

    if min_temp is None or max_temp is None or feels_like is None:
        raise RuntimeError("API response missing temperature fields")

    precip_times: List[str] = []
    for hour in hourly[:check_hours]:
        rain = hour.get("rain", {}).get("1h", 0) or 0
        snow = hour.get("snow", {}).get("1h", 0) or 0
        if rain > 0 or snow > 0:
            ts = hour.get("dt")
            if ts is not None:
                dt = _dt_from_ts(int(ts), tz_name)
                precip_times.append(dt.strftime("%H:%M"))
            if len(precip_times) >= 3:
                break

    is_precip = len(precip_times) > 0

    now_dt = _dt_from_ts(int(current.get("dt", 0)), tz_name)

    return {
        "now": now_dt,
        "min_temp": min_temp,
        "max_temp": max_temp,
        "feels_like": feels_like,
        "is_precip": is_precip,
        "precip_times": precip_times,
    }


def summarize_with_timezone(data: Dict[str, Any], check_hours: int) -> Dict[str, Any]:
    tz_name = data.get("timezone") or "UTC"
    summary = summarize(data, tz_name, check_hours)
    summary["timezone"] = tz_name
    return summary
