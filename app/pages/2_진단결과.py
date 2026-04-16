"""진단결과 페이지 — 병목→BM→점수(벤치마크 오버레이)→처방→CTA."""
from __future__ import annotations

import streamlit as st

from app.agents.coordinator import orchestrate
from app.core.config import AREA_KEY_TO_KR
from app.core.schema import SurveyInput
from app.data.repo_diagnosis import save_diagnosis
from app.data.repo_survey import save_survey
from app.services.gov_program import match_programs
from app.ui.components import (
    bm_card,
    bottleneck_card,
    critic_banner,
    diagnosis_detail,
    monetization_cta,
    prescription_tabs,
    radar_chart,
    score_table,
)
from app.ui.theme import inject_theme

st.set_page_config(page_title="진단결과", page_icon="📊", layout="wide")
inject_theme()
st.title("📊 경영진단 결과")

pending = st.session_state.get("pending_survey")
if not pending:
    st.warning("설문 데이터가 없습니다. **1_진단입력** 페이지에서 먼저 설문을 완료해 주세요.")
    st.page_link("pages/1_진단입력.py", label="→ 진단입력으로 이동", icon="📝")
    st.stop()

survey = SurveyInput.model_validate(pending)

cache_key = f"result_{hash(str(pending))}"
if cache_key in st.session_state:
    result, trace = st.session_state[cache_key]
else:
    with st.status("멀티에이전트 진단 실행 중…", expanded=True) as s:
        s.update(label="1/5 설문 저장")
        try:
            survey_id = save_survey(survey)
        except Exception as e:
            st.error(f"DB 저장 실패: {e}")
            st.stop()

        s.update(label="2/5 진단 + 3/5 비판 + 4/5 BM + 5/5 처방 에이전트 실행")
        try:
            result, trace = orchestrate(survey)
        except Exception as e:
            st.error(f"진단 실행 실패: {e}")
            st.info("API 키(GEMINI_API_KEY / OPENAI_API_KEY)가 .env에 설정되었는지 확인하세요.")
            st.stop()

        s.update(label="진단 결과 저장")
        try:
            save_diagnosis(survey_id, result, total_cost_krw=trace.total_cost_krw)
        except Exception as e:
            st.warning(f"DB 저장 중 오류(결과는 표시됨): {e}")

        s.update(label=f"완료 ✅ · 비용 ≈ ₩{trace.total_cost_krw:.0f}", state="complete")
        st.session_state[cache_key] = (result, trace)

critic_banner(result)

# 1) 핵심 병목
bottleneck_card(result.bottleneck)

# 2) BM 차별화 카드
bm_card(result.bm_card)

# 3) 8영역 레이더 + 벤치마크 오버레이
st.markdown("### 8영역 점수 · 업종 중앙값 비교")
col_a, col_b = st.columns([2, 3])
scores_dict = {a.area_key: a.score for a in result.areas}
with col_a:
    st.plotly_chart(radar_chart(scores_dict, survey.industry), use_container_width=True)
with col_b:
    score_table(scores_dict, survey.industry)

# 4) 3단 처방
st.markdown("### 3단 처방")
st.caption("병목 해소에 직결되는 실행 과제만 선별 · 담당·KPI·비용대 포함")
prescription_tabs(result.prescriptions)

# 5) 영역별 진단 근거
diagnosis_detail(result)

# 6) 정부지원사업 매칭
st.markdown("### 🎯 병목·업종 기반 지원사업 추천")
try:
    programs = match_programs(
        industry=survey.industry,
        bottleneck_area=result.bottleneck.primary_area,
        limit=5,
    )
    if programs:
        for p in programs:
            with st.container(border=True):
                st.markdown(f"**{p.title}**  · {p.source}")
                if p.summary:
                    st.caption(p.summary)
                cols = st.columns([3, 1, 1])
                cols[0].markdown(f"[상세 보기]({p.url})")
                cols[1].write(f"마감 {p.deadline or '상시'}")
                cols[2].write(f"매칭 {p.match_score}")
    else:
        st.info("현재 매칭되는 공고가 없습니다. 관리자 페이지에서 RSS 동기화를 확인하세요.")
except Exception as e:  # noqa: BLE001
    st.caption(f"지원사업 매칭 오류: {e}")

# 7) 수익화 CTA
st.markdown("### 다음 단계")
monetization_cta(AREA_KEY_TO_KR.get(result.bottleneck.primary_area, result.bottleneck.primary_area))

# 7) 투명성 (비용·모델)
with st.expander("진단 투명성 (모델·비용·지연)"):
    st.write("**모델 버전**", result.model_versions)
    st.write("**에이전트별 비용(₩)**", trace.costs_krw)
    st.write("**에이전트별 지연(ms)**", trace.latencies_ms)
    st.write(f"**총 비용** ≈ ₩{trace.total_cost_krw:.0f}")
    if result.critic.flags:
        st.write("**Critic 플래그**")
        for f in result.critic.flags:
            st.write(f"- [{f.severity}/{f.type}] {f.area_key or '전체'} — {f.reason}")
