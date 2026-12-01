"""
날씨 및 미세먼지 수집 및 아침 브리핑 생성 모듈 (Open-Meteo 기반)
외부 라이브러리 없이 Python 기본 표준 라이브러리(urllib)만으로 동작합니다.
"""

import json
import os
import sys
import urllib.request
import urllib.parse
from datetime import datetime

# Windows 콘솔 인코딩 대응 (UTF-8)
if sys.platform == "win32" and sys.stdout.encoding and sys.stdout.encoding.lower() != "utf-8":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except Exception:
        pass

# WMO 기상 코드 한국어 매핑
WMO_WEATHER_CODES = {
    0: ("맑음", "☀️"),
    1: ("대체로 맑음", "🌤️"),
    2: ("구름 조금", "⛅"),
    3: ("흐림", "☁️"),
    45: ("안개", "🌫️"),
    48: ("서리 안개", "🌫️"),
    51: ("가벼운 이슬비", "🌧️"),
    53: ("보통 이슬비", "🌧️"),
    55: ("짙은 이슬비", "🌧️"),
    56: ("가벼운 어는 이슬비", "🌨️"),
    57: ("짙은 어는 이슬비", "🌨️"),
    61: ("약한 비", "🌧️"),
    63: ("보통 비", "🌧️"),
    65: ("강한 비", "🌧️"),
    66: ("어는 비", "🌨️"),
    67: ("강한 어는 비", "🌨️"),
    71: ("약한 눈", "❄️"),
    73: ("보통 눈", "❄️"),
    75: ("강한 눈", "❄️"),
    77: ("싸락눈", "❄️"),
    80: ("약한 소나기", "🌦️"),
    81: ("보통 소나기", "🌦️"),
    82: ("강한 소나기", "🌦️"),
    85: ("약한 눈 소나기", "🌨️"),
    86: ("강한 눈 소나기", "🌨️"),
    95: ("천둥번개", "⛈️"),
    96: ("천둥번개를 동반한 약한 우박", "⛈️"),
    99: ("천둥번개를 동반한 강한 우박", "⛈️"),
}

WEEKDAYS_KO = ["월요일", "화요일", "수요일", "목요일", "금요일", "토요일", "일요일"]


def get_weather_desc(code: int):
    return WMO_WEATHER_CODES.get(code, ("맑음/구름", "🌤️"))


def get_pm10_grade(val: float):
    if val is None:
        return "-", "⚪"
    if val <= 30:
        return "좋음", "🔵"
    elif val <= 80:
        return "보통", "🟢"
    elif val <= 150:
        return "나쁨", "🟡"
    else:
        return "매우나쁨", "🔴"


def get_pm25_grade(val: float):
    if val is None:
        return "-", "⚪"
    if val <= 15:
        return "좋음", "🔵"
    elif val <= 35:
        return "보통", "🟢"
    elif val <= 75:
        return "나쁨", "🟡"
    else:
        return "매우나쁨", "🔴"


def get_outfit_advice(avg_temp: float, min_temp: float, max_temp: float) -> str:
    # 기온별 추천 옷차림
    if avg_temp >= 28:
        base = "민소매, 반팔, 반바지, 린넨 등 통풍이 잘되는 옷차림이 좋습니다."
    elif avg_temp >= 23:
        base = "반팔, 얇은 셔츠, 얇은 면바지 차림을 추천합니다."
    elif avg_temp >= 20:
        base = "블라우스, 긴팔 티셔츠, 슬랙스, 얇은 카디건이 적절합니다."
    elif avg_temp >= 17:
        base = "맨투맨, 얇은 니트, 가디건, 청바지 차림이 좋습니다."
    elif avg_temp >= 12:
        base = "자켓, 셔츠, 가디건, 야상 점퍼를 챙기세요."
    elif avg_temp >= 9:
        base = "트렌치코트, 야상, 도톰한 니트, 기모바지가 어울립니다."
    elif avg_temp >= 5:
        base = "울 코트, 히트텍, 가죽 자켓, 두꺼운 니트 차림을 추천합니다."
    else:
        base = "패딩, 두꺼운 코트, 목도리 등 보온 방한용품을 꼭 챙기세요!"

    # 일교차 체크
    temp_diff = max_temp - min_temp
    if temp_diff >= 10:
        base += f"\n• ⚠️ 일교차가 {temp_diff:.1f}°C로 매우 큽니다. 입고 벗기 편한 겉옷을 꼭 준비하세요."
    return base


def fetch_weather(lat: float, lon: float) -> dict:
    url = (
        f"https://api.open-meteo.com/v1/forecast"
        f"?latitude={lat}&longitude={lon}"
        f"&daily=weather_code,temperature_2m_max,temperature_2m_min,precipitation_probability_max"
        f"&hourly=temperature_2m,apparent_temperature,precipitation_probability,weather_code"
        f"&current=temperature_2m,apparent_temperature,relative_humidity_2m,weather_code"
        f"&timezone=Asia%2FSeoul&forecast_days=1"
    )
    req = urllib.request.Request(url, headers={"User-Agent": "WeatherBriefingBot/1.0"})
    with urllib.request.urlopen(req, timeout=10) as resp:
        return json.loads(resp.read().decode("utf-8"))


def fetch_air_quality(lat: float, lon: float) -> dict:
    try:
        url = (
            f"https://air-quality-api.open-meteo.com/v1/air-quality"
            f"?latitude={lat}&longitude={lon}"
            f"&current=pm10,pm2_5"
            f"&timezone=Asia%2FSeoul"
        )
        req = urllib.request.Request(url, headers={"User-Agent": "WeatherBriefingBot/1.0"})
        with urllib.request.urlopen(req, timeout=10) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except Exception as e:
        print(f"[경고] 미세먼지 정보를 가져오지 못했습니다: {e}")
        return {}


def generate_briefing(lat: float = 37.58685, lon: float = 127.02755, location_name: str = "서울 성북구 안암동 5가") -> str:
    """날씨와 대기질 데이터를 종합하여 카카오톡에 최적화된 아침 브리핑 텍스트를 생성합니다."""
    weather_data = fetch_weather(lat, lon)
    air_data = fetch_air_quality(lat, lon)

    now = datetime.now()
    weekday_str = WEEKDAYS_KO[now.weekday()]
    date_str = now.strftime(f"%Y년 %m월 %d일 {weekday_str}")

    # 현재 날씨
    current = weather_data.get("current", {})
    curr_temp = current.get("temperature_2m", 0)
    curr_feel = current.get("apparent_temperature", curr_temp)
    curr_humidity = current.get("relative_humidity_2m", 0)
    curr_code = current.get("weather_code", 0)
    curr_desc, curr_emoji = get_weather_desc(curr_code)

    # 일일 예보
    daily = weather_data.get("daily", {})
    max_temp = daily.get("temperature_2m_max", [curr_temp])[0]
    min_temp = daily.get("temperature_2m_min", [curr_temp])[0]
    precip_prob_max = daily.get("precipitation_probability_max", [0])[0]
    daily_code = daily.get("weather_code", [curr_code])[0]
    daily_desc, daily_emoji = get_weather_desc(daily_code)

    # 미세먼지
    air_current = air_data.get("current", {})
    pm10 = air_current.get("pm10")
    pm25 = air_current.get("pm2_5")
    pm10_grade, pm10_icon = get_pm10_grade(pm10)
    pm25_grade, pm25_icon = get_pm25_grade(pm25)

    # 우산 가이드
    is_rainy = precip_prob_max >= 50 or (51 <= daily_code <= 67) or (80 <= daily_code <= 82)
    if is_rainy:
        umbrella_text = f"☔ 강수확률 {precip_prob_max}%! 비 소식이 있으니 우산을 꼭 챙기세요."
    elif precip_prob_max >= 30:
        umbrella_text = f"🌂 강수확률 {precip_prob_max}%입니다. 혹시 모르니 작은 접이식 우산을 챙기세요."
    else:
        umbrella_text = f"☀️ 강수확률 {precip_prob_max}%로 비 소식이 없어 우산은 필요 없습니다."

    # 옷차림 추천
    outfit_text = get_outfit_advice(curr_temp, min_temp, max_temp)

    # 미세먼지 권고
    mask_notice = ""
    if (pm10 and pm10 > 80) or (pm25 and pm25 > 35):
        mask_notice = "\n• 😷 미세먼지가 '나쁨' 수준입니다. 외출 시 마스크를 꼭 착용하세요!"

    # 브리핑 메시지 조합
    briefing = (
        f"[☀️ 오늘의 아침 날씨 브리핑]\n"
        f"📅 {date_str}\n"
        f"📍 기준: {location_name}\n\n"
        f"🌡️ 기온 & 체감\n"
        f"• 현재 기온: {curr_temp:.1f}°C (체감 {curr_feel:.1f}°C)\n"
        f"• 오늘 기온: 최저 {min_temp:.1f}°C / 최고 {max_temp:.1f}°C\n"
        f"• 습도: {curr_humidity}%\n\n"
        f"{daily_emoji} 하늘 & 강수\n"
        f"• 오늘 날씨: {daily_desc}\n"
        f"• {umbrella_text}\n\n"
        f"🌫️ 미세먼지 현황\n"
        f"• 미세먼지(PM10): {pm10:.1f}㎍/㎥ ({pm10_grade} {pm10_icon})\n"
        f"• 초미세먼지(PM2.5): {pm25:.1f}㎍/㎥ ({pm25_grade} {pm25_icon})"
        f"{mask_notice}\n\n"
        f"💡 오늘의 옷차림 팁\n"
        f"• {outfit_text}\n\n"
        f"오늘도 활기차고 기분 좋은 하루 보내세요! 💪"
    )

    return briefing


if __name__ == "__main__":
    print(generate_briefing())
