import requests
import pandas as pd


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
        temp = item["main"]["temp"]
        feels_like = item["main"]["feels_like"]
        humidity = item["main"]["humidity"]
        pop = round(item.get("pop", 0) * 100)  # 강수확률(%)
        weather_desc = item["weather"][0]["description"]
        records.append({
            "시간": dt_txt,
            "기온(°C)": temp,
            "체감온도(°C)": feels_like,
            "습도(%)": humidity,
            "강수확률(%)": pop,
            "날씨": weather_desc
        })

    return pd.DataFrame(records), None


def recommend_outfit(feels_like: float, weather_main: str, wind_speed: float):
    """체감온도, 날씨 상태, 풍속을 바탕으로 옷차림과 외출 준비물을 추천합니다."""
    if feels_like >= 28:
        category = "한여름 복장"
        clothes = "민소매, 반팔 티셔츠, 반바지, 린넨 소재 의류"
        tip = "자외선이 강하고 무덥습니다. 선크림과 양산, 시원한 물을 챙기세요."
    elif feels_like >= 23:
        category = "초여름 / 더운 봄·가을 복장"
        clothes = "반팔 티셔츠, 얇은 셔츠, 면바지"
        tip = "낮에는 덥지만 실내 냉방에 대비해 얇은 겉옷을 챙기면 좋습니다."
    elif feels_like >= 17:
        category = "쾌적한 간절기 복장"
        clothes = "얇은 가디건, 긴팔 티셔츠, 맨투맨, 청바지"
        tip = "활동하기 가장 좋은 날씨입니다. 가벼운 산책이나 야외 활동을 추천합니다."
    elif feels_like >= 10:
        category = "쌀쌀한 봄·가을 복장"
        clothes = "자켓, 트렌치코트, 니트, 셔츠 레이어드"
        tip = "일교차가 크므로 겹쳐 입기(레이어드) 좋은 옷차림이 유리합니다."
    elif feels_like >= 5:
        category = "초겨울 보온 복장"
        clothes = "울 코트, 경량 패딩, 히트텍, 니트, 기모 바지"
        tip = "바람이 차갑습니다. 목을 감싸는 머플러나 따뜻한 아우터를 착용하세요."
    else:
        category = "한겨울 방한 복장"
        clothes = "두꺼운 롱패딩, 헤비 아우터, 목도리, 장갑, 방한화"
        tip = "매우 춥습니다. 체온 유지를 위해 방한용품을 반드시 착용하고 장시간 야외 활동을 자제하세요."

    # 강수 및 강풍 추가 안내
    extras = []
    if any(k in weather_main.lower() for k in ["rain", "drizzle", "thunderstorm"]):
        extras.append("☔ 비 예보가 있습니다. 우산과 방수 신발을 챙기세요.")
    elif "snow" in weather_main.lower():
        extras.append("❄️ 눈 예보가 있습니다. 미끄럼 방지 신발과 우산을 준비하세요.")
    else:
        extras.append("🌂 현재 강수 소식은 없습니다.")

    if wind_speed >= 7.0:
        extras.append("💨 바람이 강하게 붑니다. 실제 기온보다 더 춥게 느껴질 수 있습니다.")

    return {
        "category": category,
        "clothes": clothes,
        "tip": tip,
        "extras": extras
    }
