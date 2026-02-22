import sys

from config import load_config
from weather import fetch_onecall, summarize


def main() -> int:
    try:
        cfg = load_config()
    except Exception as exc:
        print(f"Config error: {exc}")
        return 1

    try:
        data = fetch_onecall(cfg.api_key, cfg.lat, cfg.lon)
        summary = summarize(data, cfg.tz, cfg.check_hours)
    except Exception as exc:
        print(str(exc))
        return 1

    now = summary["now"]
    print(f"Now ({cfg.tz}): {now.strftime('%Y-%m-%d %H:%M')}")

    if summary["is_precip"]:
        times = ", ".join(summary["precip_times"])
        print("Umbrella: YES")
        print(f"Precip within {cfg.check_hours}h: {times}")
    else:
        print("Umbrella: NO")
        print(f"Precip within {cfg.check_hours}h: none")

    print(
        f"Today min/max: {summary['min_temp']:.1f}°C / {summary['max_temp']:.1f}°C"
    )
    print(f"Feels like: {summary['feels_like']:.1f}°C")

    return 0


if __name__ == "__main__":
    sys.exit(main())
