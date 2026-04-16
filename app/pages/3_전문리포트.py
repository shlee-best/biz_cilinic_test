"""전문 리포트(Pro) 페이지 — PDF 다운로드 + Toss 결제 흐름.

- 세션에 진단 결과가 있어야 함
- 결제 비활성 시: 미리보기 + 무료 PDF 다운로드 버튼(로컬 개발 전용)
- 결제 활성 시: Toss 위젯 안내 + 승인 후 PDF 발급
"""
from __future__ import annotations

import streamlit as st

from app.core.config import AREA_KEY_TO_KR
from app.core.schema import SurveyInput
from app.services.payment import TIER_PRICES, is_payment_enabled
from app.services.pdf_export import export_pdf
from app.ui.theme import inject_theme

st.set_page_config(page_title="전문 리포트", page_icon="📄", layout="wide")
inject_theme()
st.title("📄 전문 리포트 (Pro)")

# 세션 결과 탐색
result_keys = [k for k in st.session_state.keys() if str(k).startswith("result_")]
if not result_keys:
    st.warning("먼저 진단을 실행해 주세요.")
    st.page_link("pages/1_진단입력.py", label="→ 진단입력으로 이동", icon="📝")
    st.stop()

result, trace = st.session_state[result_keys[-1]]
pending = st.session_state.get("pending_survey") or {}
survey = SurveyInput.model_validate(pending) if pending else None

if is_payment_enabled():
    st.info(f"Pro 리포트 · ₩{TIER_PRICES['pro']:,} · 결제 후 전문 PDF 발급")
else:
    st.info(
        "⚠️ 결제 비활성(개발 모드). 미리보기 + PDF 생성은 로컬에서 작동합니다. "
        "Toss 키(`TOSS_CLIENT_KEY`·`TOSS_SECRET_KEY`)와 `ENABLE_PAYMENT=true` 설정 시 결제 흐름이 활성화됩니다."
    )

# ----- 미리보기 -----
st.markdown("## 📌 Pro 리포트 미리보기")
st.write(f"**총 진단 비용** ≈ ₩{trace.total_cost_krw:.0f}")
st.write(f"**AI 신뢰도** {result.critic.overall_trust}/100")

primary_kr = AREA_KEY_TO_KR.get(result.bottleneck.primary_area, result.bottleneck.primary_area)
st.markdown("### 핵심 병목 (심화)")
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

# ----- PDF 생성 -----
st.markdown("### 📥 PDF 생성")
if survey is None:
    st.warning("설문 원본이 세션에 없어 PDF 생성을 진행할 수 없습니다. 진단을 다시 실행해 주세요.")
else:
    col1, col2 = st.columns([1, 2])
    with col1:
        want_pdf = st.button("Pro PDF 생성", type="primary")
    with col2:
        st.caption("WeasyPrint 가 설치돼 있어야 합니다 (requirements.txt 포함).")

    if want_pdf:
        try:
            with st.spinner("PDF 렌더 중…"):
                pdf_path = export_pdf(survey, result, diagnosis_id=0)
            st.success(f"생성 완료: {pdf_path.name}")
            with pdf_path.open("rb") as f:
                st.download_button(
                    "PDF 다운로드",
                    data=f.read(),
                    file_name=pdf_path.name,
                    mime="application/pdf",
                )
        except Exception as e:  # noqa: BLE001
            st.error(f"PDF 생성 실패: {e}")
            st.caption("Ubuntu: `apt install libpango-1.0-0 libharfbuzz0b` 설치 필요할 수 있습니다.")

st.divider()
st.markdown("### 💳 유료 전환")
st.markdown(f"""
- **Pro** ₩{TIER_PRICES['pro']:,} — 전문 PDF + BM 심화 + 90일 계획 + 지원사업 큐레이션 5건
- **Consulting** ₩{TIER_PRICES['consulting']:,}~ — 1:1 경영지도사 코칭 세션 (Calendly 예약)
- **Enterprise** 월 구독 — 경영지도사용 다수 고객 관리
""")

if is_payment_enabled():
    st.markdown(
        """
        결제는 브라우저에서 Toss Payments 위젯을 통해 진행됩니다.
        결제 완료 후 `success_url` 로 복귀하면 서버가 승인 처리 후 PDF 링크를 제공합니다.
        """
    )
else:
    st.button("결제 (비활성)", disabled=True, help="ENABLE_PAYMENT=true 설정 후 활성화됩니다.")
