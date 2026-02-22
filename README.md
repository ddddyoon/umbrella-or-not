# WeatherApp

OpenWeather API 기반으로 날씨를 조회하는 작은 앱입니다.

- CLI: 현재 시각/강수 여부/기온 요약 출력
- Streamlit: 출근/퇴근 시간대 기준 우산 필요 여부 확인

## Project Files

- `streamlit_app.py`: Streamlit UI 엔트리 포인트
- `main.py`: CLI 엔트리 포인트
- `app.py`: CLI 실행용 래퍼 (`python -m app`)
- `weather.py`: OpenWeather API 호출 + 요약 로직
- `config.py`: `.env` 로드 및 검증

## Setup

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Environment Variables

`.env.example`를 복사해서 `.env`를 만든 뒤 값 입력:

```bash
cp .env.example .env
```

필수 값:

- `OWM_API_KEY`
- `LAT`
- `LON`
- `TZ`

선택 값:

- `CHECK_HOURS` (기본값: `12`)

## Run CLI

```bash
python main.py
# or
python -m app
```

## Run Streamlit

```bash
streamlit run streamlit_app.py
```

로컬에서는 `.env`의 `OWM_API_KEY`를 사용하고,
배포 환경에서는 Streamlit Secrets에 `OWM_API_KEY`를 설정합니다.
