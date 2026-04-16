"""진단입력 페이지 — 48문항 설문 위저드."""
from __future__ import annotations

import streamlit as st

from app.core.config import AREA_KEY_TO_KR, AREAS
from app.core.schema import SurveyAnswer, SurveyInput
from app.core.survey_items import INDUSTRIES, ITEMS, REVENUE_BANDS, items_by_area
from app.ui.theme import inject_theme

st.set_page_config(page_title="진단입력", page_icon="📝", layout="wide")
inject_theme()

st.title("📝 경영진단 설문")
st.caption("8개 영역 × 48문항 · 약 5분 소요")

st.markdown("### 1) 기업 기본 정보")
col1, col2, col3 = st.columns(3)
with col1:
    industry = st.selectbox("업종", INDUSTRIES, index=0)
with col2:
    region = st.text_input("지역(선택)", value="")
with col3:
    employees = st.number_input("직원 수 (대표 포함)", min_value=1, max_value=10000, value=3)

col1, col2 = st.columns(2)
with col1:
    revenue_band = st.selectbox("연 매출 구간", REVENUE_BANDS, index=1)
with col2:
    main_channel = st.text_input("주력 유입/판매 채널", value="", placeholder="예: 네이버 검색, 인스타, 지역 소개")

st.markdown("### 2) 보강 지표")
c1, c2, c3 = st.columns(3)
with c1:
    revenue_trend_3m = st.radio("최근 3개월 매출 추이", ("증가", "정체", "감소"), horizontal=True)
with c2:
    owner_dependency = st.radio("대표 의존도", ("매우높음", "높음", "보통", "낮음"), horizontal=True, index=1)
with c3:
    pnl_monthly_checked = st.checkbox("월 손익을 정기 확인", value=False)

c1, c2, c3 = st.columns(3)
with c1:
    cost_structure_known = st.checkbox("원가 구조를 정확히 파악", value=False)
with c2:
    repeat_rate_known = st.checkbox("재구매율/재방문율을 알고 있음", value=False)
with c3:
    repeat_rate_pct = st.number_input(
        "재구매율(%)", min_value=0, max_value=100, value=0, disabled=not repeat_rate_known
    )

st.markdown("### 3) 사업 소개 (최소 50자)")
free_text = st.text_area(
    "어떤 고객에게 무엇을 제공하며, 현재 가장 막히는 지점이 무엇인지 써주세요.",
    height=160,
    placeholder="예: 역세권 카페. 주 고객은 20-30대 직장인. 테이크아웃 비중이 70%. 최근 신규 고객이 줄고 있어 마케팅 채널 다각화를 고민 중.",
)

st.markdown("### 4) 8영역 × 48문항 (1=전혀 아니다 ~ 5=매우 그렇다)")

answers: dict[str, int] = {}
for area_kr in AREAS:
    area_key = next(k for k, v in AREA_KEY_TO_KR.items() if v == area_kr)
    with st.expander(f"▶ {area_kr} ({len(items_by_area(area_key))}문항)", expanded=False):
        for item in items_by_area(area_key):
            answers[item.qid] = st.slider(
                f"{item.qid}. {item.text}",
                min_value=1,
                max_value=5,
                value=3,
                key=f"ans_{item.qid}",
            )

st.divider()

if st.button("🚀 진단 시작", type="primary", use_container_width=True):
    if len(answers) < 48:
        st.error(f"문항 응답이 부족합니다. ({len(answers)}/48)")
        st.stop()
    if len(free_text.strip()) < 50:
        st.error("사업 소개는 최소 50자 이상 작성해 주세요.")
        st.stop()

    try:
        survey = SurveyInput(
            industry=industry,
            region=region,
            employees=int(employees),
            revenue_band=revenue_band,
            answers=[
                SurveyAnswer(
                    question_id=it.qid,
                    area_key=it.area_key,
                    score=int(answers.get(it.qid, 3)),
                )
                for it in ITEMS
            ],
            free_text=free_text.strip(),
            revenue_trend_3m=revenue_trend_3m,
            repeat_rate_known=repeat_rate_known,
            repeat_rate_pct=int(repeat_rate_pct) if repeat_rate_known else None,
            owner_dependency=owner_dependency,
            pnl_monthly_checked=pnl_monthly_checked,
            cost_structure_known=cost_structure_known,
            main_channel=main_channel,
        )
    except Exception as e:
        st.error(f"입력 검증 실패: {e}")
        st.stop()

    st.session_state["pending_survey"] = survey.model_dump()
    st.success("설문이 준비되었습니다. 사이드바에서 **2_진단결과** 페이지로 이동하세요.")
    st.page_link("pages/2_진단결과.py", label="👉 진단결과 페이지로 이동", icon="➡️")
