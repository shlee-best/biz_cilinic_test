"""UI 컴포넌트: 병목카드 · BM카드 · 레이더 · 처방 테이블."""
from __future__ import annotations

import plotly.graph_objects as go
import streamlit as st

from ..core.benchmark import industry_stats, percentile_rank
from ..core.config import AREA_KEY_TO_KR, AREA_KEYS, AREAS
from ..core.schema import BMCard, BottleneckCard, DiagnosisResult, PrescriptionSet


def bottleneck_card(b: BottleneckCard) -> None:
    primary_kr = AREA_KEY_TO_KR.get(b.primary_area, b.primary_area)
    secondary_kr = AREA_KEY_TO_KR.get(b.secondary_area, "") if b.secondary_area else ""
    evidence = ", ".join(b.evidence_items)
    html = f"""
<div class="biz-card bottleneck">
  <span class="biz-badge danger">핵심 병목</span>
  <span class="biz-badge">1순위: {primary_kr}</span>
  {f'<span class="biz-badge">2순위: {secondary_kr}</span>' if secondary_kr else ''}
  <div class="biz-headline">{b.headline}</div>
  <div style="color:#344054;line-height:1.6;">{b.reasoning}</div>
  <div style="margin-top:10px;color:#475467;">
    <b>파급 효과</b> — {b.ripple_effect}
  </div>
  <div class="biz-label" style="margin-top:8px;">근거 문항: {evidence}</div>
</div>
"""
    st.markdown(html, unsafe_allow_html=True)


def bm_card(bm: BMCard) -> None:
    diffs = " · ".join(f"‘{d}’" for d in bm.differentiators)
    risks = " · ".join(bm.risks)
    html = f"""
<div class="biz-card bm">
  <span class="biz-badge">BM 차별화 카드</span>
  <span class="biz-badge good">유형: {bm.bm_type.value}</span>
  <span class="biz-badge">반복매출 {bm.recurring_ratio_pct}%</span>
  <span class="biz-badge">확장성 {bm.scalability_score}/100</span>
  <div style="margin-top:12px;color:#101828;">
    <b>매출 모델</b> — {bm.revenue_model}
  </div>
  <div style="margin-top:6px;"><b>차별 요소</b> — {diffs}</div>
  <div style="margin-top:6px;color:#B42318;"><b>리스크</b> — {risks}</div>
  <div style="margin-top:10px;padding:10px;background:#fff;border-radius:8px;">
    <span class="biz-label">개선 제안</span><br/>{bm.proposal}
  </div>
</div>
"""
    st.markdown(html, unsafe_allow_html=True)


def radar_chart(scores: dict[str, int], industry: str) -> go.Figure:
    labels = list(AREAS)
    user_vals = [scores.get(k, 0) for k in AREA_KEYS]
    fig = go.Figure()
    fig.add_trace(go.Scatterpolar(
        r=user_vals + [user_vals[0]],
        theta=labels + [labels[0]],
        fill="toself",
        name="우리 기업",
        line=dict(color="#2F6BFF", width=2.5),
    ))
    stats = industry_stats(industry)
    if stats:
        bench = [float(stats[k].p50) if k in stats else 0.0 for k in AREA_KEYS]
        fig.add_trace(go.Scatterpolar(
            r=bench + [bench[0]],
            theta=labels + [labels[0]],
            name=f"{industry} 중앙값",
            line=dict(color="#98A2B3", width=1.5, dash="dash"),
        ))
    fig.update_layout(
        polar=dict(radialaxis=dict(visible=True, range=[0, 100])),
        showlegend=True,
        height=440,
        margin=dict(t=20, b=10, l=20, r=20),
    )
    return fig


def score_table(scores: dict[str, int], industry: str) -> None:
    stats = industry_stats(industry)
    cols = st.columns(4)
    for i, k in enumerate(AREA_KEYS):
        kr = AREA_KEY_TO_KR[k]
        s = scores.get(k, 0)
        with cols[i % 4]:
            pct = percentile_rank(s, stats[k]) if k in stats else None
            badge = f"<span class='biz-badge'>상위 {100 - pct}%</span>" if pct is not None else ""
            bg = "#E6F4EA" if s >= 60 else "#FDECEC" if s < 40 else "#F5F7FB"
            st.markdown(
                f"<div class='biz-card' style='padding:14px;background:{bg};'>"
                f"<span class='biz-label'>{kr}</span><br/>"
                f"<span style='font-size:26px;font-weight:700'>{s}</span>"
                f"<span style='color:#667085;'>/100</span> {badge}"
                f"</div>",
                unsafe_allow_html=True,
            )


def prescription_tabs(p: PrescriptionSet) -> None:
    tab1, tab2, tab3 = st.tabs(["즉시 (0~7일)", "단기 (30일)", "중기 (60~90일)"])
    for tab, items in ((tab1, p.immediate), (tab2, p.short), (tab3, p.mid)):
        with tab:
            for i, rx in enumerate(items, 1):
                st.markdown(
                    f"**{i}. {rx.title}**  "
                    f"<span class='biz-badge'>{rx.cost_band}</span> "
                    f"<span class='biz-badge'>담당: {rx.owner}</span>",
                    unsafe_allow_html=True,
                )
                st.write(rx.action)
                st.caption(f"KPI — {rx.kpi}")
                st.divider()


def diagnosis_detail(result: DiagnosisResult) -> None:
    """8영역 진단 근거 expander."""
    with st.expander("영역별 진단 근거 보기", expanded=False):
        for a in result.areas:
            kr = AREA_KEY_TO_KR[a.area_key]
            st.markdown(
                f"**{kr}** · {a.score}/100 "
                f"<span class='biz-label'>근거: {', '.join(a.evidence_items)}</span>",
                unsafe_allow_html=True,
            )
            st.write(a.rationale)
            st.divider()


def critic_banner(result: DiagnosisResult) -> None:
    critic = result.critic
    highs = [f for f in critic.flags if f.severity == "high"]
    if highs:
        st.warning(
            f"⚠️ 비판 에이전트가 {len(highs)}개 중대 플래그를 제기했습니다. 결과를 참고로만 사용하세요."
        )
    elif critic.overall_trust < 60:
        st.info(f"🔎 AI 신뢰도 {critic.overall_trust}/100 — 추가 확인 권장")
    if result.degraded:
        st.warning("⚠️ 일부 에이전트 장애로 폴백 기본값이 포함된 결과입니다.")


def monetization_cta(primary_area_kr: str) -> None:
    st.markdown(
        f"""
<div class="biz-card" style="border-color:#2F6BFF;">
  <div style="font-size:18px;font-weight:700;margin-bottom:6px;">
    💡 {primary_area_kr} 병목을 전문가와 해결하기
  </div>
  <div style="color:#475467;">무료 진단을 넘어, 업종 사례 기반 Pro 리포트(₩29,000)와
  현장클리닉 코칭(₩300,000~)으로 실행까지 연결하세요.</div>
  <div style="margin-top:12px;">
    <span class="biz-badge good">전문 PDF 리포트</span>
    <span class="biz-badge good">지원사업 큐레이션 5건</span>
    <span class="biz-badge good">90일 코칭</span>
  </div>
</div>
""",
        unsafe_allow_html=True,
    )
