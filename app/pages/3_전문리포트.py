"""전문 리포트(Pro) 페이지 — Phase 3 에서 Toss 결제 + PDF 연동 예정.

Phase 1 에서는 placeholder. 결과 세션이 있을 경우 심화 내용을 미리보기.
"""
from __future__ import annotations

import streamlit as st

from app.core.config import AREA_KEY_TO_KR
from app.ui.theme import inject_theme

st.set_page_config(page_title="전문 리포트", page_icon="📄", layout="wide")
inject_theme()
st.title("📄 전문 리포트 (Pro)")

st.info(
    "Pro 티어는 Phase 3 에서 정식 출시됩니다. 전문 PDF · BM 심화 · 90일 계획 · 지원사업 5건 큐레이션 포함. "
    "현재는 세션 중인 무료 진단을 기반으로 미리보기를 제공합니다."
)

# 세션에 결과가 있으면 미리보기
result_keys = [k for k in st.session_state.keys() if str(k).startswith("result_")]
if not result_keys:
    st.warning("먼저 진단을 실행해 주세요.")
    st.page_link("pages/1_진단입력.py", label="→ 진단입력으로 이동", icon="📝")
    st.stop()

result, trace = st.session_state[result_keys[-1]]

st.markdown("## 📌 Pro 리포트 미리보기")
st.write(f"**총 진단 비용** ≈ ₩{trace.total_cost_krw:.0f}")
st.write(f"**AI 신뢰도** {result.critic.overall_trust}/100")

st.markdown("### 핵심 병목 (심화)")
primary_kr = AREA_KEY_TO_KR.get(result.bottleneck.primary_area, result.bottleneck.primary_area)
st.write(f"**1순위 병목 — {primary_kr}**")
st.write(result.bottleneck.reasoning)
st.caption(f"근거: {', '.join(result.bottleneck.evidence_items)}")

st.markdown("### BM 개선 제안 (전문)")
bm = result.bm_card
st.write(f"**유형** — {bm.bm_type.value}")
st.write(f"**매출 모델** — {bm.revenue_model}")
st.write(f"**반복매출 비중** — {bm.recurring_ratio_pct}%")
st.write(f"**확장성** — {bm.scalability_score}/100")
st.write(f"**제안** — {bm.proposal}")

st.markdown("### 90일 실행 로드맵")
for label, bucket in (("즉시", result.prescriptions.immediate),
                     ("30일", result.prescriptions.short),
                     ("90일", result.prescriptions.mid)):
    st.write(f"**{label}**")
    for rx in bucket:
        st.write(f"- **{rx.title}** — {rx.action} (KPI: {rx.kpi}, 비용: {rx.cost_band}, 담당: {rx.owner})")

st.divider()
st.markdown("### 💳 유료 전환 (Phase 3 활성화 예정)")
st.markdown("""
- **Pro** ₩29,000 — 전문 PDF + BM 심화 + 90일 계획 + 지원사업 큐레이션 5건
- **Consulting** ₩300,000~ — 1:1 경영지도사 코칭 세션 (Calendly 예약)
- **Enterprise** 월 구독 — 경영지도사용 다수 고객 관리
""")
st.button("결제 (비활성)", disabled=True)
