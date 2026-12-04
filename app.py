import matplotlib.pyplot as plt
import numpy as np
import streamlit as st
from logic import get_current_weather, get_forecast_weather, recommend_outfit

# 배포 환경(Linux) 한글 폰트 설정
plt.rcParams["font.family"] = "NanumGothic"
plt.rcParams["axes.unicode_minus"] = False

st.set_page_config(page_title="날씨 기반 옷차림 & 외출 추천 대시보드", layout="wide")

st.markdown(
    """
    <style>
        .block-container { padding-top: 1.5rem; }
        .manual-box { line-height: 1.8; }
    </style>
    """,
    unsafe_allow_html=True
)

st.markdown(
    "<h1 style='text-align: center; margin-bottom: 0.8rem;'>🌤️ 실시간 날씨 기반 옷차림 & 외출 추천 대시보드</h1>",
    unsafe_allow_html=True
)

with st.expander("📘 프로젝트 설명서 보기 (클릭해 보세요)"):
    st.markdown(
        """
        <div class='manual-box'>
            <ul>
                <li><strong>프로젝트 목적:</strong> OpenWeatherMap 실시간 날씨 API를 활용하여 단순 기온 정보를 넘어 <strong>체감온도 기반 옷차림과 외출 준비물</strong>을 추천합니다.</li>
                <li><strong>(1) 오늘의 옷차림 & 외출 가이드:</strong> 현재 기온, 체감온도, 습도, 풍속, 날씨 상태를 종합해 단계별 복장과 우산·방한용품 지참 여부를 안내합니다.</li>
                <li><strong>(2) 시간대별 기온·강수 예보 추이:</strong> 향후 48시간(3시간 간격)의 기온·체감온도 변화와 강수확률(%)을 이중축 그래프로 시각화하여 귀가 시간대 복장 계획을 돕습니다.</li>
                <li><strong>안전한 API 키 관리:</strong> Streamlit Secrets를 기본 지원하며, 인증키가 누락된 경우 사이드바에서 직접 입력할 수 있습니다.</li>
            </ul>
        </div>
        """,
        unsafe_allow_html=True
    )
    st.error("README.md 파일에서 더 자세한 설명서를 볼 수 있습니다. (우측 상단 깃허브 아이콘 클릭)")

# 사이드바 설정
CITIES = {
    "서울 (Seoul)": "Seoul",
    "부산 (Busan)": "Busan",
    "인천 (Incheon)": "Incheon",
    "대구 (Daegu)": "Daegu",
    "대전 (Daejeon)": "Daejeon",
    "광주 (Gwangju)": "Gwangju",
    "제주 (Jeju)": "Jeju"
}

with st.sidebar:
    st.header("🔍 조회 조건 설정")
    default_key = st.secrets.get("weatherkey", "")
    api_key = st.text_input("OpenWeatherMap API 키", value=default_key, type="password")

    st.divider()

    selected_city_label = st.selectbox("도시를 선택하세요", list(CITIES.keys()))
    city_en = CITIES[selected_city_label]

    st.divider()

    menu = st.radio(
        "분석 메뉴 선택",
        ["(1) 오늘의 옷차림 & 외출 추천", "(2) 시간대별 기온·강수 예보 분석"]
    )

if not api_key or api_key.strip() == "":
    st.warning("⚠️ API 인증키가 누락되었습니다. 사이드바에 OpenWeatherMap API 키를 입력해 주세요.")
    st.stop()

# ==============================================================================
# 메뉴 (1) 오늘의 옷차림 & 외출 추천
# ==============================================================================
if menu == "(1) 오늘의 옷차림 & 외출 추천":
    try:
        data = get_current_weather(city_en, api_key.strip())
    except Exception:
        st.error("날씨 서버와 통신하는 중 오류가 발생했습니다. 네트워크 또는 인증키를 확인해 주세요.")
        st.stop()

    if str(data.get("cod")) != "200":
        st.warning(f"데이터 조회에 실패했습니다. 인증키를 확인해 주세요. (메시지: {data.get('message', '')})")
        st.stop()

    temp = data["main"]["temp"]
    feels_like = data["main"]["feels_like"]
    humidity = data["main"]["humidity"]
    wind_speed = data["wind"]["speed"]
    weather_desc = data["weather"][0]["description"]
    weather_main = data["weather"][0]["main"]

    st.subheader(f"📍 {selected_city_label} 실시간 날씨 요약 ({weather_desc})")
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("현재 기온", f"{temp:.1f} °C")
    col2.metric("체감 온도", f"{feels_like:.1f} °C", delta=f"{feels_like - temp:+.1f} °C")
    col3.metric("습도", f"{humidity} %")
    col4.metric("풍속", f"{wind_speed:.1f} m/s")

    st.divider()

    # 옷차림 & 외출 추천 결과 출력
    rec = recommend_outfit(feels_like, weather_main, wind_speed)
    st.subheader(f"👔 추천 옷차림 단계 : {rec['category']}")

    c1, c2 = st.columns(2)
    with c1:
        st.info(f"**👕 추천 복장**\n\n{rec['clothes']}")
    with c2:
        st.success(f"**💡 외출 코디 팁**\n\n{rec['tip']}")

    st.subheader("🎒 외출 전 필수 체크리스트")
    for item in rec["extras"]:
        st.write(f"- {item}")

# ==============================================================================
# 메뉴 (2) 시간대별 기온·강수 예보 분석
# ==============================================================================
else:
    try:
        df_forecast, err_msg = get_forecast_weather(city_en, api_key.strip())
    except Exception:
        st.error("예보 데이터를 불러오는 중 오류가 발생했습니다.")
        st.stop()

    if df_forecast is None:
        st.warning(f"예보 데이터를 조회할 수 없습니다: {err_msg}")
        st.stop()

    st.subheader(f"📈 {selected_city_label} 향후 48시간 기온 및 강수확률 추이")

    m1, m2, m3 = st.columns(3)
    m1.metric("예보 최고 기온", f"{df_forecast['기온(°C)'].max():.1f} °C")
    m2.metric("예보 최저 기온", f"{df_forecast['기온(°C)'].min():.1f} °C")
    m3.metric("최대 강수확률", f"{df_forecast['강수확률(%)'].max()} %")

    st.divider()

    fig, ax1 = plt.subplots(figsize=(14, 6))
    x = np.arange(len(df_forecast))

    # 선그래프: 기온 및 체감온도
    l1 = ax1.plot(x, df_forecast["기온(°C)"], marker="o", color="tomato", linewidth=2, label="기온(°C)")
    l2 = ax1.plot(x, df_forecast["체감온도(°C)"], marker="s", linestyle="--", color="orange", linewidth=2, label="체감온도(°C)")
    ax1.set_ylabel("기온 (°C)")
    ax1.set_xticks(x)
    ax1.set_xticklabels(df_forecast["시간"], rotation=45, ha="right")
    ax1.yaxis.grid(True, linestyle="--", alpha=0.6)

    # 이중축 막대그래프: 강수확률(%)
    ax2 = ax1.twinx()
    bars = ax2.bar(x, df_forecast["강수확률(%)"], width=0.5, color="skyblue", alpha=0.45, label="강수확률(%)")
    ax2.set_ylabel("강수확률 (%)")
    ax2.set_ylim(0, 110)

    handles1, labels1 = ax1.get_legend_handles_labels()
    handles2, labels2 = ax2.get_legend_handles_labels()
    ax1.legend(handles1 + handles2, labels1 + labels2, loc="upper right")
    ax1.set_title(f"{selected_city_label} 시간대별 기온·체감온도 변화 및 강수확률")

    plt.tight_layout()
    st.pyplot(fig)

    with st.expander("시간대별 예보 상세 데이터 표 보기"):
        st.dataframe(df_forecast, use_container_width=True)
