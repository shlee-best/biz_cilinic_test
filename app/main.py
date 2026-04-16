"""Streamlit 진입점.

실행: `streamlit run app/main.py`
페이지: sidebar 네비게이션으로 진단입력 → 진단결과 → 전문리포트 → 관리자
"""
from __future__ import annotations

import streamlit as st

from app.data.db import init_db
from app.ui.theme import inject_theme


def main() -> None:
    st.set_page_config(
        page_title="경영진단·현장클리닉 AI 코파일럿",
        page_icon="🩺",
        layout="wide",
        initial_sidebar_state="expanded",
    )
    inject_theme()
    init_db()

    st.sidebar.title("🩺 경영진단 AI")
    st.sidebar.caption("현장클리닉 대상 기업의 병목을 3분 안에 진단합니다.")
    st.sidebar.info(
        "사이드바에서 **1_진단입력** → **2_진단결과** 순서로 진행하세요.",
        icon="💡",
    )
    st.sidebar.divider()
    st.sidebar.caption("Phase 1 MVP · Gemini + OpenAI 멀티에이전트")

    st.title("경영진단·현장클리닉 AI 코파일럿")
    st.markdown("""
**소상공인·중소기업을 위한 멀티에이전트 AI 경영진단 시스템.**

- 8영역 × 48문항 설문으로 현재 경영 상태를 진단합니다.
- **핵심 병목 자동 탐지** + **BM 차별화 카드** + **즉시/단기/중기 3단 처방**을 제공합니다.
- 진단(Gemini Pro) → 비판(OpenAI) → BM분석(Gemini) → 처방(Gemini) 4개 에이전트가 교차검증합니다.
""")

    st.info("👉 왼쪽 사이드바에서 **1_진단입력** 페이지로 이동해 설문을 시작하세요.")

    with st.expander("이 시스템이 다루는 것"):
        st.markdown("""
- **전략 · 시장/고객 · 제품/서비스 · 마케팅 · 영업 · 운영 · 재무 · 조직/인사** 8개 영역
- **TOC 하이브리드** 병목 탐지 (내부 z-score + 업종 벤치마크 + 의존성 그래프)
- **환각 방지**: 모든 진단에 설문 문항 인덱스 근거 강제
- **수익화**: Free → Pro(₩29,000) → Consulting(₩300,000~) → Enterprise
""")


if __name__ == "__main__":
    main()
