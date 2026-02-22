import os
from datetime import datetime, time, timedelta
from typing import Any, Dict, List, Optional

import pytz
import streamlit as st
from dotenv import load_dotenv
from streamlit.errors import StreamlitSecretNotFoundError

from weather import fetch_geocode, fetch_onecall

OFFICE_ADDRESS = "고덕2동, 강동구, 서울"

APP_CSS = """
<style>
:root {
  --bg: #f6f5f2;
  --fg: #1f2937;
  --muted: #6b7280;
  --card: #ffffff;
  --accent: #ff8fab;
  --accent-2: #34d399;
  --danger: #fb7185;
  --safe: #34d399;
  --border: rgba(31, 41, 55, 0.08);
}
.stApp {
  background: radial-gradient(circle at 15% 0%, #fff1f2, #f6f5f2 55%);
  color: var(--fg);
}
h1, h2, h3, p, label, span, div { color: var(--fg); }
.subtle { color: var(--muted); font-size: 14px; margin-top: 4px; }

.result-card {
  background: var(--card);
  border: 2px solid var(--border);
  border-radius: 16px;
  padding: 24px;
  margin: 16px 0;
  text-align: center;
  box-shadow: 0 10px 30px rgba(0,0,0,0.08);
}
.result-card.danger { border-color: rgba(251, 113, 133, 0.5); }
.result-card.safe { border-color: rgba(52, 211, 153, 0.5); }

.result-icon { font-size: 48px; margin-bottom: 12px; }
.result-title { font-size: 18px; font-weight: 600; color: var(--muted); margin-bottom: 8px; }
.result-label { font-size: 24px; font-weight: 700; margin-bottom: 12px; }
.result-label { color: var(--danger); }
.result-card.safe .result-label { color: var(--safe); }
.result-details { font-size: 14px; color: var(--muted); line-height: 1.6; }

.temp-card {
  background: var(--card);
  border: 1px solid var(--border);
  border-radius: 8px;
  padding: 10px 12px;
  text-align: center;
  box-shadow: 0 2px 8px rgba(0,0,0,0.04);
}
.temp-label { font-size: 11px; color: var(--muted); letter-spacing: 0.3px; margin-bottom: 2px; }
.temp-value { font-size: 16px; font-weight: 600; color: var(--fg); }

.conclusion-box {
  background: linear-gradient(135deg, rgba(255,139,171,0.15), rgba(52,211,153,0.15));
  border: 2px solid var(--border);
  border-radius: 16px;
  padding: 24px;
  text-align: center;
  margin: 20px 0;
}
.conclusion-box h3 { margin: 0; font-size: 28px; }

.info-box {
  background: rgba(255,255,255,0.6);
  border: 1px solid var(--border);
  border-radius: 12px;
  padding: 12px 16px;
  margin: 12px 0;
  font-size: 14px;
}

.stTextInput input, .stSelectbox select, .stTimeInput input {
  background: #ffffff !important;
  color: var(--fg) !important;
  border: 1px solid var(--border) !important;
}
.stSelectbox div[data-baseweb="select"] {
  background: #ffffff !important;
  border: 1px solid var(--border) !important;
}
.stButton button {
  background: var(--accent) !important;
  color: #1f2937 !important;
  border: none !important;
  border-radius: 999px !important;
  padding: 0.6rem 1.5rem !important;
  font-weight: 700 !important;
  font-size: 16px !important;
}
.stButton button:hover {
  filter: brightness(0.96);
}
label { color: var(--fg) !important; font-weight: 600; }
</style>
"""


def _load_api_key() -> Optional[str]:
    load_dotenv()
    try:
        if "OWM_API_KEY" in st.secrets:
            return st.secrets.get("OWM_API_KEY")
    except StreamlitSecretNotFoundError:
        pass
    return os.getenv("OWM_API_KEY")


def _format_place(item: Dict[str, Any]) -> str:
    name = item.get("name", "")
    state = item.get("state", "")
    country = item.get("country", "")
    parts = [name]
    if state:
        parts.append(state)
    if country:
        parts.append(country)
    return ", ".join(parts)


def _dt_from_ts(ts: int, tz_name: str) -> datetime:
    tz = pytz.timezone(tz_name)
    return datetime.fromtimestamp(ts, tz=tz)


def _init_session_state() -> None:
    if "home_geocode" not in st.session_state:
        st.session_state.home_geocode = []
    if "office_geocode" not in st.session_state:
        st.session_state.office_geocode = []


def _check_precip_in_timerange(
    hourly: List[Dict[str, Any]],
    tz_name: str,
    target_time: time,
    duration_hours: int,
) -> tuple[bool, List[str], float, float]:
    precip_times: List[str] = []
    temps: List[float] = []

    now = datetime.now(pytz.timezone(tz_name))
    target_dt = datetime.combine(
        now.date(),
        target_time,
        tzinfo=pytz.timezone(tz_name),
    )
    if target_dt < now:
        target_dt += timedelta(days=1)

    end_dt = target_dt + timedelta(hours=duration_hours)

    for hour_data in hourly:
        ts = hour_data.get("dt")
        if ts is None:
            continue

        hour_dt = _dt_from_ts(int(ts), tz_name)
        if target_dt <= hour_dt <= end_dt:
            temps.append(hour_data.get("temp", 0))

            rain = hour_data.get("rain", {}).get("1h", 0) or 0
            snow = hour_data.get("snow", {}).get("1h", 0) or 0
            if rain > 0 or snow > 0:
                precip_times.append(hour_dt.strftime("%H:%M"))

    is_precip = len(precip_times) > 0
    min_temp = min(temps) if temps else 0
    max_temp = max(temps) if temps else 0
    return is_precip, precip_times, min_temp, max_temp


def _render_result_card(title: str, is_precip: bool, details: List[str]) -> None:
    if is_precip:
        icon = "☔"
        label = "우산 필요"
        cls = "result-card danger"
    else:
        icon = "☀️"
        label = "우산 불필요"
        cls = "result-card safe"

    detail_text = "<br>".join(details) if details else "강수 없음"
    st.markdown(
        f"""
        <div class='{cls}'>
            <div class='result-icon'>{icon}</div>
            <div class='result-title'>{title}</div>
            <div class='result-label'>{label}</div>
            <div class='result-details'>{detail_text}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def _render_temp_cards(home_weather: Dict[str, Any], office_weather: Dict[str, Any]) -> None:
    home_current = home_weather.get("current", {})
    home_daily = home_weather.get("daily", [{}])[0]
    office_daily = office_weather.get("daily", [{}])[0]

    min_temp = min(
        home_daily.get("temp", {}).get("min", 999),
        office_daily.get("temp", {}).get("min", 999),
    )
    max_temp = max(
        home_daily.get("temp", {}).get("max", -999),
        office_daily.get("temp", {}).get("max", -999),
    )
    feels_like = home_current.get("feels_like", 0)

    cols = st.columns(3)
    cards = [
        ("최저", f"{min_temp:.1f}°C"),
        ("최고", f"{max_temp:.1f}°C"),
        ("체감", f"{feels_like:.1f}°C"),
    ]
    for col, (label, value) in zip(cols, cards):
        with col:
            st.markdown(
                f"""
                <div class='temp-card'>
                    <div class='temp-label'>{label}</div>
                    <div class='temp-value'>{value}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )


def _render_header() -> None:
    st.markdown("# 우산 챙길까? ☔")
    st.markdown(
        "<div class='subtle'>출퇴근할 때 집이랑 회사 날씨, 한눈에 확인하고 나가자!</div>",
        unsafe_allow_html=True,
    )


def _render_location_form() -> tuple[bool, str, time, time, int]:
    with st.form("location_form"):
        st.markdown("### 📍 어디 사는데?")
        home_query = st.text_input(
            "집 위치",
            placeholder="예: 잠원동, 서초구 / 역삼동 / 강남구",
            help="동 이름이나 구 이름을 입력하세요 (도로명 주소는 검색 안 돼요)",
        )

        st.markdown(f"**회사 위치**: {OFFICE_ADDRESS.split(',')[0]} (고정)")

        st.markdown("### ⏰ 몇 시에 출퇴근해?")
        col1, col2 = st.columns(2)
        with col1:
            commute_time = st.time_input("출근", value=time(9, 0))
        with col2:
            leaving_time = st.time_input("퇴근", value=time(18, 0))

        leaving_duration = st.slider(
            "퇴근 후 몇 시간까지 볼까?",
            min_value=1,
            max_value=6,
            value=2,
            help="야근이나 회식 고려해서 좀 더 길게 볼 수도 있어요",
        )

        submitted = st.form_submit_button("날씨 보기", use_container_width=True)

    return submitted, home_query, commute_time, leaving_time, leaving_duration


def _fetch_locations(api_key: str, home_query: str) -> Optional[str]:
    if not home_query.strip():
        return "어디 사는지 알려줘야 날씨를 볼 수 있어요!"

    with st.spinner("위치 찾는 중..."):
        try:
            st.session_state.home_geocode = fetch_geocode(api_key, home_query.strip(), limit=5)
            st.session_state.office_geocode = fetch_geocode(api_key, OFFICE_ADDRESS, limit=1)
        except Exception as exc:
            st.error(f"앗, 위치를 찾을 수 없어요: {exc}")
            return None

    if not st.session_state.home_geocode:
        return "검색 결과가 없어요. '동 이름'이나 '구 이름'으로 다시 검색해보세요! (예: 역삼동, 강남구)"
    if not st.session_state.office_geocode:
        st.error("회사 위치를 못 찾았어요. 관리자에게 문의하세요.")
        return None

    return ""


def _render_weather_result(
    api_key: str,
    home_location: Dict[str, Any],
    office_location: Dict[str, Any],
    commute_time: time,
    leaving_time: time,
    leaving_duration: int,
) -> None:
    with st.spinner("날씨 확인 중..."):
        try:
            home_weather = fetch_onecall(
                api_key,
                float(home_location["lat"]),
                float(home_location["lon"]),
            )
            office_weather = fetch_onecall(
                api_key,
                float(office_location["lat"]),
                float(office_location["lon"]),
            )
        except Exception as exc:
            st.error(f"날씨 정보를 못 가져왔어요: {exc}")
            return

    tz_name = home_weather.get("timezone", "UTC")

    home_commute_precip, home_commute_times, home_commute_min, home_commute_max = _check_precip_in_timerange(
        home_weather.get("hourly", []),
        tz_name,
        commute_time,
        2,
    )
    office_commute_precip, office_commute_times, office_commute_min, office_commute_max = _check_precip_in_timerange(
        office_weather.get("hourly", []),
        tz_name,
        commute_time,
        2,
    )
    commute_needs_umbrella = home_commute_precip or office_commute_precip

    home_leaving_precip, home_leaving_times, home_leaving_min, home_leaving_max = _check_precip_in_timerange(
        home_weather.get("hourly", []),
        tz_name,
        leaving_time,
        leaving_duration,
    )
    office_leaving_precip, office_leaving_times, office_leaving_min, office_leaving_max = _check_precip_in_timerange(
        office_weather.get("hourly", []),
        tz_name,
        leaving_time,
        leaving_duration,
    )
    leaving_needs_umbrella = home_leaving_precip or office_leaving_precip

    st.markdown("---")
    if commute_needs_umbrella or leaving_needs_umbrella:
        st.markdown(
            "<div class='conclusion-box'><h3>🌂 오늘은 우산 챙기자!</h3></div>",
            unsafe_allow_html=True,
        )
    else:
        st.markdown(
            "<div class='conclusion-box'><h3>☀️ 우산 안 챙겨도 돼!</h3></div>",
            unsafe_allow_html=True,
        )

    st.markdown(
        "<div style='text-align: center; color: var(--muted); font-size: 13px; margin: 8px 0 12px 0;'>오늘 하루 기온</div>",
        unsafe_allow_html=True,
    )
    _render_temp_cards(home_weather, office_weather)

    st.markdown("---")
    col1, col2 = st.columns(2)

    with col1:
        st.markdown("### 🌅 출근할 때")
        st.markdown(
            f"<div class='info-box'>📅 {commute_time.strftime('%H:%M')} ~ {(datetime.combine(datetime.today(), commute_time) + timedelta(hours=2)).strftime('%H:%M')}</div>",
            unsafe_allow_html=True,
        )

        commute_details: List[str] = []
        if home_commute_precip:
            commute_details.append(f"🏠 집: {', '.join(home_commute_times[:3])}")
        if office_commute_precip:
            commute_details.append(f"🏢 회사: {', '.join(office_commute_times[:3])}")
        if not commute_needs_umbrella:
            commute_details.append(f"🏠 집: {home_commute_min:.1f}°C ~ {home_commute_max:.1f}°C")
            commute_details.append(f"🏢 회사: {office_commute_min:.1f}°C ~ {office_commute_max:.1f}°C")

        _render_result_card("출근", commute_needs_umbrella, commute_details)

    with col2:
        st.markdown("### 🌆 퇴근할 때")
        leaving_end = (
            datetime.combine(datetime.today(), leaving_time) + timedelta(hours=leaving_duration)
        ).strftime("%H:%M")
        st.markdown(
            f"<div class='info-box'>📅 {leaving_time.strftime('%H:%M')} ~ {leaving_end}</div>",
            unsafe_allow_html=True,
        )

        leaving_details: List[str] = []
        if home_leaving_precip:
            leaving_details.append(f"🏠 집: {', '.join(home_leaving_times[:3])}")
        if office_leaving_precip:
            leaving_details.append(f"🏢 회사: {', '.join(office_leaving_times[:3])}")
        if not leaving_needs_umbrella:
            leaving_details.append(f"🏠 집: {home_leaving_min:.1f}°C ~ {home_leaving_max:.1f}°C")
            leaving_details.append(f"🏢 회사: {office_leaving_min:.1f}°C ~ {office_leaving_max:.1f}°C")

        _render_result_card("퇴근", leaving_needs_umbrella, leaving_details)

    now = datetime.now(pytz.timezone(tz_name))
    st.markdown(
        f"<div class='subtle' style='text-align: center; margin-top: 20px;'>업데이트: {now.strftime('%Y-%m-%d %H:%M')} ({tz_name})</div>",
        unsafe_allow_html=True,
    )


def main() -> None:
    st.set_page_config(page_title="오늘 우산 챙길까?", page_icon="☔", layout="centered")
    st.markdown(APP_CSS, unsafe_allow_html=True)

    _render_header()

    api_key = _load_api_key()
    if not api_key:
        st.error("OWM_API_KEY가 필요합니다. 로컬은 .env, 배포는 Streamlit Secrets에 추가하세요.")
        return

    _init_session_state()

    submitted, home_query, commute_time, leaving_time, leaving_duration = _render_location_form()
    if submitted:
        fetch_result = _fetch_locations(api_key, home_query)
        if fetch_result is None:
            return
        if fetch_result:
            st.warning(fetch_result)
            return

    if st.session_state.home_geocode:
        st.markdown("### 🏠 여기 맞아?")
        home_options = [_format_place(item) for item in st.session_state.home_geocode]
        home_selected = st.selectbox("검색된 곳 중에 골라봐", home_options)
        home_idx = home_options.index(home_selected)
        home_location = st.session_state.home_geocode[home_idx]

        office_location = st.session_state.office_geocode[0]
        st.markdown(f"**회사 위치**: {_format_place(office_location)}")

        if st.button("✨ 우산 챙겨야 할까?", use_container_width=True):
            _render_weather_result(
                api_key,
                home_location,
                office_location,
                commute_time,
                leaving_time,
                leaving_duration,
            )


if __name__ == "__main__":
    main()
