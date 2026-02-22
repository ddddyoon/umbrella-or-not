# Umbrella Commute App - "Umbrella-or-Not"

출근/퇴근 시간대 기준으로 집-회사 날씨를 비교해,
오늘 우산이 필요한지 알려주는 Streamlit 앱입니다.

## What This App Does

- 집 위치를 직접 검색해서 선택
- 회사 위치는 고정 주소로 조회
- 출근/퇴근 시간대 강수 여부를 각각 판단
- 최종 결론(우산 필요/불필요)과 기온 정보 표시

## Tech Stack

- Python
- Streamlit
- OpenWeather One Call API 3.0 + Geocoding API

## Project Structure

- `streamlit_app.py`: 메인 웹 앱 엔트리 포인트
- `weather.py`: OpenWeather API 호출/데이터 처리 로직
- `main.py`, `app.py`: CLI 검증용 스크립트(선택)
- `config.py`: CLI 실행 시 `.env` 값 로드/검증
- `requirements.txt`: 의존성 목록

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Environment Variables

1. `.env.example`를 복사해 `.env` 생성

```bash
cp .env.example .env
```

2. 최소 필수 값 입력

- `OWM_API_KEY`

참고:
- Streamlit 앱 실행에는 `OWM_API_KEY`만 필요합니다.
- `LAT`, `LON`, `TZ`, `CHECK_HOURS`는 CLI 검증 스크립트(`main.py`, `app.py`) 실행 시에만 사용됩니다.

## Run Streamlit (Main)

```bash
streamlit run streamlit_app.py
```

로컬에서는 `.env`의 `OWM_API_KEY`를 사용하고,
배포 환경에서는 Streamlit Secrets에 `OWM_API_KEY`를 설정하세요.

## Run CLI (Optional Validation)

아래 스크립트는 배포용이 아니라 로직 점검/재현용입니다.

```bash
python main.py
# or
python -m app
```

