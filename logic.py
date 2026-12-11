import requests
import pandas as pd
from google import genai


def get_current_weather(city: str, api_key: str):
    """선택한 도시의 현재 날씨 데이터를 조회합니다."""
    url = f"https://api.openweathermap.org/data/2.5/weather?q={city}&appid={api_key}&units=metric&lang=kr"
    res = requests.get(url, timeout=10)
    return res.json()


def get_forecast_weather(city: str, api_key: str):
    """선택한 도시의 5일(3시간 간격) 예보 데이터를 조회해 DataFrame으로 반환합니다."""
    url = f"https://api.openweathermap.org/data/2.5/forecast?q={city}&appid={api_key}&units=metric&lang=kr"
    res = requests.get(url, timeout=10)
    data = res.json()

    if str(data.get("cod")) != "200":
        return None, data.get("message", "데이터를 불러오지 못했습니다.")

    records = []
    for item in data["list"][:16]:  # 향후 48시간(3시간 x 16개) 예보
        dt_txt = item["dt_txt"][5:16]  # MM-DD HH:MM
        hour_int = int(item["dt_txt"][11:13])
        temp = item["main"]["temp"]
        feels_like = item["main"]["feels_like"]
        humidity = item["main"]["humidity"]
        pop = round(item.get("pop", 0) * 100)
        weather_desc = item["weather"][0]["description"]
        records.append({
            "시간": dt_txt,
            "시각_숫자": hour_int,
            "기온(°C)": temp,
            "체감온도(°C)": feels_like,
            "습도(%)": humidity,
            "강수확률(%)": pop,
            "날씨": weather_desc
        })

    return pd.DataFrame(records), None


def analyze_daily_gap(df_forecast: pd.DataFrame):
    """향후 24시간(8개 구간) 예보에서 일교차와 저녁·밤 시간대 기온 하락을 분석합니다."""
    if df_forecast is None or df_forecast.empty:
        return None

    next_24h = df_forecast.head(8)
    max_temp = next_24h["기온(°C)"].max()
    min_temp = next_24h["기온(°C)"].min()
    temp_gap = round(max_temp - min_temp, 1)

    night_df = next_24h[next_24h["시각_숫자"].isin([18, 21, 0])]
    night_min_temp = night_df["기온(°C)"].min() if not night_df.empty else min_temp

    return {
        "max_temp": max_temp,
        "min_temp": min_temp,
        "temp_gap": temp_gap,
        "night_min_temp": night_min_temp
    }


def recommend_outfit(feels_like: float, weather_main: str, wind_speed: float, sensitivity_offset: float = 0.0, purpose: str = "출퇴근/등교"):
    """체감온도(개인 체질 보정 포함), 외출 목적, 날씨 상태, 풍속을 바탕으로 맞춤 옷차림을 추천합니다."""
    adjusted_temp = feels_like + sensitivity_offset

    if adjusted_temp >= 28:
        category = "한여름 복장"
        if purpose == "야외 운동/러닝":
            clothes = "기능성 쿨링 반팔티, 러닝 쇼츠, 스포츠 양말, 통기성 러닝화"
        elif purpose == "데이트/나들이":
            clothes = "린넨 반팔 셔츠, 얇은 원피스/슬랙스, 샌들 또는 가벼운 스니커즈"
        else:
            clothes = "통기성 좋은 반팔 셔츠/블라우스, 얇은 면바지·슬랙스"
        tip = "무더운 날씨입니다. 땀 흡수가 잘되는 소재를 고르고 수분을 충분히 섭취하세요."

    elif adjusted_temp >= 23:
        category = "초여름 / 더운 봄·가을 복장"
        if purpose == "야외 운동/러닝":
            clothes = "반팔 기능성 티셔츠, 가벼운 트레이닝 팬츠, 얇은 바람막이(휴대용)"
        elif purpose == "데이트/나들이":
            clothes = "얇은 셔츠 레이어드, 반팔 니트, 코튼 팬츠, 로퍼/스니커즈"
        else:
            clothes = "반팔 티셔츠 + 얇은 셔츠(냉방 대비), 면바지 또는 슬랙스"
        tip = "낮에는 덥지만 실내 에어컨이나 해 진 뒤 선선함에 대비해 얇은 겉옷을 챙기세요."

    elif adjusted_temp >= 17:
        category = "쾌적한 간절기 복장"
        if purpose == "야외 운동/러닝":
            clothes = "긴팔 기능성 티셔츠, 경량 바람막이, 조거 팬츠/레깅스"
        elif purpose == "데이트/나들이":
            clothes = "가디건, 얇은 니트, 셔츠 + 청바지·롱스커트"
        else:
            clothes = "긴팔 셔츠, 맨투맨, 얇은 가디건, 슬랙스·청바지"
        tip = "야외 활동하기 가장 쾌적한 기온입니다. 가벼운 겉옷 하나로 체온을 조절하기 좋습니다."

    elif adjusted_temp >= 10:
        category = "쌀쌀한 봄·가을 복장"
        if purpose == "야외 운동/러닝":
            clothes = "기모 없는 긴팔 티셔츠 + 방풍 바람막이, 긴 트레이닝 바지"
        elif purpose == "데이트/나들이":
            clothes = "트렌치코트, 가죽/스웨이드 자켓, 니트 + 슬랙스·부츠"
        else:
            clothes = "자켓, 블레이저, 트렌치코트, 니트·셔츠 레이어드"
        tip = "아침저녁으로 쌀쌀합니다. 벗고 입기 편한 아우터를 겹쳐 입으세요."

    elif adjusted_temp >= 5:
        category = "초겨울 보온 복장"
        if purpose == "야외 운동/러닝":
            clothes = "보온 기능성 이너 + 경량 패딩 조끼/방풍 자켓, 기모 레깅스·팬츠"
        elif purpose == "데이트/나들이":
            clothes = "울 코트, 무스탕, 두꺼운 니트, 목도리 포인트 코디"
        else:
            clothes = "울 코트, 경량 패딩, 히트텍 + 니트, 기모 슬랙스"
        tip = "바람이 차갑습니다. 목을 감싸는 머플러나 보온 이너웨어를 함께 착용하세요."

    else:
        category = "한겨울 방한 복장"
        if purpose == "야외 운동/러닝":
            clothes = "기모 방한 이너 + 방풍 패딩 자켓, 기모 트레이닝 팬츠, 넥워머·장갑"
        elif purpose == "데이트/나들이":
            clothes = "롱패딩 또는 두꺼운 더플/울 코트, 캐시미어 니트, 머플러·장갑"
        else:
            clothes = "두꺼운 롱패딩, 헤비 아우터, 히트텍, 기모 바지, 방한용품"
        tip = "매우 춥습니다. 목도리·장갑으로 체온 손실을 막고 보온에 신경 쓰세요."

    extras = []
    if any(k in weather_main.lower() for k in ["rain", "drizzle", "thunderstorm"]):
        extras.append("☔ 비 예보가 있습니다. 우산과 방수 신발을 꼭 챙기세요.")
    elif "snow" in weather_main.lower():
        extras.append("❄️ 눈 예보가 있습니다. 미끄럼 방지 신발과 우산을 준비하세요.")
    else:
        extras.append("🌂 현재 강수 소식은 없습니다.")

    if wind_speed >= 7.0:
        extras.append("💨 바람이 강하게 붑니다. 실제 기온보다 더 춥게 느껴질 수 있습니다.")

    return {
        "adjusted_temp": adjusted_temp,
        "category": category,
        "clothes": clothes,
        "tip": tip,
        "extras": extras
    }


def generate_tourist_briefing(
    gemini_api_key: str,
    target_lang: str,
    city_label: str,
    temp: float,
    adjusted_temp: float,
    weather_desc: str,
    clothes: str,
    tip: str,
    extras: list
):
    """Gemini AI를 활용하여 외국인 관광객용 다국어 날씨·옷차림 브리핑을 생성합니다."""
    client = genai.Client(api_key=gemini_api_key)

    extras_text = "\n".join(extras)
    prompt = f"""
당신은 한국을 방문한 외국인 관광객을 돕는 친절한 AI 여행 날씨 가이드입니다.
아래 한국어 날씨 및 추천 옷차림 정보를 바탕으로, **{target_lang}**로 자연스럽고 친근하게 번역·작성된 '오늘의 여행자 날씨 & 옷차림 브리핑'을 만들어 주세요.

[입력 데이터]
- 여행 도시: {city_label}
- 현재 날씨: {weather_desc}, 기온 {temp:.1f}°C (체감온도 {adjusted_temp:.1f}°C)
- 추천 옷차림: {clothes}
- 코디 및 외출 팁: {tip}
- 필수 준비물 체크리스트:
{extras_text}

[작성 규칙]
1. 반드시 **{target_lang}**로만 작성하세요. (한국어 원문 반복 불필요)
2. 관광객이 한눈에 보기 쉽도록 이모지와 불릿 포인트(•)를 활용해 ① 오늘의 날씨 요약, ② 추천 여행 복장, ③ 외출 필수 체크리스트 3가지 항목으로 깔끔하게 정리하세요.
3. 마지막 줄에는 해당 도시({city_label}) 여행을 응원하는 짧은 환영 인사 한 문장을 덧붙여 주세요.
"""
    response = client.models.generate_content(
        model="gemini-3.5-flash",
        contents=prompt
    )
    return response.text
