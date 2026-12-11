import matplotlib.pyplot as plt
import numpy as np
import streamlit as st
from logic import (
    analyze_daily_gap,
    generate_tourist_briefing,
    get_current_weather,
    get_forecast_weather,
    recommend_outfit,
)

# 배포 환경(Linux) 한글 폰트 설정
plt.rcParams["font.family"] = "NanumGothic"
plt.rcParams["axes.unicode_minus"] = False

st.set_page_config(page_title="날씨 기반 옷차림 & 외출 추천 대시보드", layout="wide")


def add_space(px: int = 28):
    """섹션 간 일관된 세로 공백을 추가합니다."""
    st.markdown(f"<div style='height: {px}px;'></div>", unsafe_allow_html=True)


def add_section_divider():
    """구분선 위아래로 충분한 공백을 두어 섹션을 명확히 분리합니다."""
    add_space(16)
    st.divider()
    add_space(16)


# 전체 가독성 향상을 위한 여백 및 줄간격 스타일
st.markdown(
    """
    <style>
        .block-container {
            padding-top: 2rem;
            padding-bottom: 3rem;
        }
        .manual-box {
            line-height: 1.9;
            padding: 0.4rem 0.2rem;
        }
        .manual-box li {
            margin-bottom: 0.45rem;
        }
        div[data-testid="stMetric"] {
            background-color: rgba(240, 242, 246, 0.5);
            padding: 1rem 1.2rem;
            border-radius: 0.6rem;
        }
    </style>
    """,
    unsafe_allow_html=True
)

# 1. 메인 제목
st.markdown(
    "<h1 style='text-align: center; margin-bottom: 1.5rem;'>🌤️ 실시간 날씨 기반 옷차림 & 외출 추천 대시보드</h1>",
    unsafe_allow_html=True
)

# 2. 프로젝트 설명서
with st.expander("📘 프로젝트 설명서 보기 (클릭해 보세요)"):
    st.markdown(
        """
        <div class='manual-box'>
            <ul>
                <li><strong>프로젝트 목적:</strong> OpenWeatherMap 실시간 날씨 API와 <strong>Google Gemini AI</strong>를 결합하여, 개인 맞춤 옷차림 추천은 물론 <strong>외국인 관광객을 위한 다국어 날씨·옷차림 브리핑</strong>을 제공합니다.</li>
                <li><strong>(1) 오늘의 옷차림 & 외출 추천:</strong> 현재 기온과 개인별 체질 보정 온도, 외출 목적(출퇴근/운동/데이트)을 종합해 최적의 복장을 안내하며, 향후 24시간 일교차 경고 및 하루 기온 변화 그래프를 제공합니다.</li>
                <li><strong>(2) AI 다국어 여행자 브리핑:</strong> 생성된 한국어 날씨 요약과 옷차림·체크리스트를 영어·일본어·중국어·스페인어로 자연스럽게 번역하여 외국인 관광객에게 안내합니다.</li>
                <li><strong>(3) 시간대별 기온·강수 예보 분석:</strong> 향후 48시간(3시간 간격)의 기온·체감온도 변화와 강수확률(%)을 이중축 그래프로 시각화합니다.</li>
            </ul>
        </div>
        """,
        unsafe_allow_html=True
    )
    st.error("README.md 파일에서 더 자세한 설명서를 볼 수 있습니다. (우측 상단 깃허브 아이콘 클릭)")

add_space(32)

# 사이드바 설정 (부산 기본 선택)
CITIES = {
    "부산 (Busan)": "Busan",
    "서울 (Seoul)": "Seoul",
    "인천 (Incheon)": "Incheon",
    "대구 (Daegu)": "Daegu",
    "대전 (Daejeon)": "Daegu",
    "광주 (Gwangju)": "Gwangju",
    "제주 (Jeju)": "Jeju"
}
CITIES["대전 (Daejeon)"] = "Daejeon"

SENSITIVITY_MAP = {
    "추위를 많이 탐 (-2°C 보정)": -2.0,
    "보통 (0°C)": 0.0,
    "더위를 많이 탐 (+2°C 보정)": 2.0
}

with st.sidebar:
    st.header("🔍 조회 조건 설정")
    default_weather_key = st.secrets.get("weatherkey", "")
    api_key = st.text_input("OpenWeatherMap API 키", value=default_weather_key, type="password")

    default_gemini_key = st.secrets.get("geminikey", "")
    gemini_key = st.text_input("Google Gemini API 키", value=default_gemini_key, type="password")

    st.divider()

    selected_city_label = st.selectbox("도시를 선택하세요", list(CITIES.keys()), index=0)
    city_en = CITIES[selected_city_label]

    add_space(8)

    menu = st.radio(
        "분석 메뉴 선택",
        ["(1) 오늘의 옷차림 & 외출 추천", "(2) 시간대별 기온·강수 예보 분석"]
    )

    st.divider()
    st.subheader("🧍 개인 맞춤 설정")
    sensitivity_label = st.radio(
        "추위/더위 민감도",
        list(SENSITIVITY_MAP.keys()),
        index=1
    )
    sensitivity_offset = SENSITIVITY_MAP[sensitivity_label]

    add_space(8)

    purpose = st.selectbox(
        "외출 목적",
        ["출퇴근/등교", "야외 운동/러닝", "데이트/나들이"]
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

    # 개인 체질 및 목적 반영 추천 계산
    rec = recommend_outfit(feels_like, weather_main, wind_speed, sensitivity_offset, purpose)

    # [섹션 A] 실시간 날씨 요약
    st.subheader(f"📍 {selected_city_label} 실시간 날씨 요약 ({weather_desc})")
    add_space(10)

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("현재 기온", f"{temp:.1f} °C")
    col2.metric(
        "내 맞춤 체감온도",
        f"{rec['adjusted_temp']:.1f} °C",
        delta=f"체질 보정 {sensitivity_offset:+.0f}°C" if sensitivity_offset != 0 else "기본 체감온도"
    )
    col3.metric("습도", f"{humidity} %")
    col4.metric("풍속", f"{wind_speed:.1f} m/s")

    # 향후 24시간 예보 기반 일교차 경고 및 귀가 시간대 복장 팁
    df_forecast, _ = get_forecast_weather(city_en, api_key.strip())
    gap_info = analyze_daily_gap(df_forecast)

    if gap_info is not None:
        if gap_info["temp_gap"] >= 10.0:
            add_space(16)
            st.warning(
                f"⚠️ 오늘은 일교차가 10°C 이상 큽니다! (향후 24시간 최고 {gap_info['max_temp']:.1f}°C / 최저 {gap_info['min_temp']:.1f}°C, 일교차 {gap_info['temp_gap']:.1f}°C) "
                "얇은 옷을 여러 겹 겹쳐 입으세요!"
            )

        night_drop = round(temp - gap_info["night_min_temp"], 1)
        if night_drop >= 5.0:
            add_space(12)
            st.info(
                f"🌙 **귀가 시간대 복장 팁:** 밤(18시~24시)에는 기온이 **{gap_info['night_min_temp']:.1f}°C**까지 떨어집니다 "
                f"(현재보다 {night_drop:.1f}°C 하락). 늦게 귀가하신다면 보온용 겉옷을 꼭 챙기세요."
            )

    add_section_divider()

    # [섹션 B] 맞춤 추천 옷차림
    st.subheader(f"👔 [{purpose}] 추천 옷차림 : {rec['category']}")
    add_space(10)

    c1, c2 = st.columns(2)
    with c1:
        st.info(f"**👕 맞춤 추천 복장 ({sensitivity_label})**\n\n{rec['clothes']}")
    with c2:
        st.success(f"**💡 외출 코디 팁**\n\n{rec['tip']}")

    add_section_divider()

    # [섹션 C] 외출 전 필수 체크리스트
    st.subheader("🎒 외출 전 필수 체크리스트")
    add_space(8)
    for item in rec["extras"]:
        st.markdown(f"- {item}")

    add_section_divider()

    # [섹션 D] 외국인 관광객을 위한 다국어 날씨·옷차림 브리핑 (Gemini AI)
    st.subheader("🌐 외국인 관광객을 위한 다국어 날씨·옷차림 브리핑 (Gemini AI)")
    st.caption("한국을 방문한 외국인 여행객에게 현재 도시의 날씨와 추천 옷차림을 원하는 언어로 안내합니다.")
    add_space(10)

    lang_col1, lang_col2 = st.columns([2, 1])
    with lang_col1:
        target_lang = st.selectbox(
            "번역할 언어를 선택하세요",
            ["영어 (English)", "일본어 (日本語)", "중국어 (中文)", "스페인어 (Español)"],
            label_visibility="collapsed"
        )
    with lang_col2:
        translate_btn = st.button("✨ AI 다국어 브리핑 생성하기", use_container_width=True)

    if translate_btn:
        add_space(14)
        if not gemini_key or gemini_key.strip() == "":
            st.warning("⚠️ Google Gemini API 키가 누락되었습니다. 왼쪽 사이드바에 Gemini API 키를 입력해 주세요.")
        else:
            with st.spinner(f"Gemini AI가 {target_lang} 여행자 가이드를 작성 중입니다..."):
                try:
                    briefing_text = generate_tourist_briefing(
                        gemini_api_key=gemini_key.strip(),
                        target_lang=target_lang,
                        city_label=selected_city_label,
                        temp=temp,
                        adjusted_temp=rec["adjusted_temp"],
                        weather_desc=weather_desc,
                        clothes=rec["clothes"],
                        tip=rec["tip"],
                        extras=rec["extras"]
                    )
                    st.success(f"**🗣️ {target_lang} 여행객용 날씨·옷차림 브리핑 ({selected_city_label})**")
                    add_space(8)
                    st.markdown(briefing_text)
                except Exception as e:
                    st.error(f"AI 브리핑 생성 중 오류가 발생했습니다. Gemini API 키를 확인해 주세요. ({e})")

    # [섹션 E] 하루 동안(향후 24시간) 기온 변화 그래프
    if df_forecast is not None and not df_forecast.empty:
        add_section_divider()

        st.subheader(f"🌡️ {selected_city_label} 하루 동안(향후 24시간) 기온 변화 추이")
        add_space(10)

        df_24h = df_forecast.head(8)
        fig, ax = plt.subplots(figsize=(12, 4.5))
        x = np.arange(len(df_24h))

        ax.plot(x, df_24h["기온(°C)"], marker="o", color="tomato", linewidth=2.5, label="예상 기온(°C)")
        ax.plot(x, df_24h["체감온도(°C)"], marker="s", linestyle="--", color="orange", linewidth=2, label="체감 온도(°C)")
        ax.fill_between(x, df_24h["기온(°C)"], alpha=0.12, color="tomato")

        for idx, val in enumerate(df_24h["기온(°C)"]):
            ax.text(idx, val + 0.4, f"{val:.1f}°", ha="center", va="bottom", fontsize=9, fontweight="bold", color="darkred")

        ax.set_xticks(x)
        ax.set_xticklabels(df_24h["시간"])
        ax.set_ylabel("기온 (°C)")
        ax.set_ylim(df_24h[["기온(°C)", "체감온도(°C)"]].min().min() - 2, df_24h[["기온(°C)", "체감온도(°C)"]].max().max() + 2.5)
        ax.yaxis.grid(True, linestyle="--", alpha=0.6)
        ax.legend(loc="upper right")
        ax.set_title(f"{selected_city_label} 향후 24시간 기온 및 체감온도 변화 (3시간 간격)")

        plt.tight_layout()
        st.pyplot(fig)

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
    add_space(10)

    m1, m2, m3 = st.columns(3)
    m1.metric("예보 최고 기온", f"{df_forecast['기온(°C)'].max():.1f} °C")
    m2.metric("예보 최저 기온", f"{df_forecast['기온(°C)'].min():.1f} °C")
    m3.metric("최대 강수확률", f"{df_forecast['강수확률(%)'].max()} %")

    add_section_divider()

    st.subheader("📊 시간대별 기온·체감온도 및 강수확률 상세 그래프")
    add_space(10)

    fig, ax1 = plt.subplots(figsize=(14, 6))
    x = np.arange(len(df_forecast))

    l1 = ax1.plot(x, df_forecast["기온(°C)"], marker="o", color="tomato", linewidth=2, label="기온(°C)")
    l2 = ax1.plot(x, df_forecast["체감온도(°C)"], marker="s", linestyle="--", color="orange", linewidth=2, label="체감온도(°C)")
    ax1.set_ylabel("기온 (°C)")
    ax1.set_xticks(x)
    ax1.set_xticklabels(df_forecast["시간"], rotation=45, ha="right")
    ax1.yaxis.grid(True, linestyle="--", alpha=0.6)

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

    add_section_divider()

    with st.expander("📋 시간대별 예보 상세 데이터 표 보기"):
        display_df = df_forecast.drop(columns=["시각_숫자"])
        st.dataframe(display_df, use_container_width=True)
