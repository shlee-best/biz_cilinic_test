"""관리자 페이지 — 누적 진단·벤치마크·비용 감사 대시보드."""
from __future__ import annotations

import sqlite3

import pandas as pd
import streamlit as st

from app.core.benchmark import industry_stats
from app.core.config import AREA_KEY_TO_KR, AREAS
from app.core.survey_items import INDUSTRIES
from app.data.db import connect, init_db
from app.ui.theme import inject_theme

st.set_page_config(page_title="관리자", page_icon="🛠️", layout="wide")
inject_theme()
st.title("🛠️ 관리자 대시보드")

init_db()


def _safe_df(sql: str, params: tuple = ()) -> pd.DataFrame:
    try:
        with connect() as c:
            return pd.read_sql_query(sql, c, params=params)
    except (sqlite3.OperationalError, pd.errors.DatabaseError) as e:
        st.warning(f"쿼리 실패(테이블 없음?): {e}")
        return pd.DataFrame()


st.markdown("## 📈 누적 진단")
df = _safe_df(
    "SELECT d.id, d.created_at, s.industry, s.revenue_band, d.degraded, d.total_cost_krw "
    "FROM diagnoses d JOIN surveys s ON d.survey_id = s.id ORDER BY d.id DESC LIMIT 100"
)
if df.empty:
    st.info("아직 저장된 진단이 없습니다.")
else:
    st.dataframe(df, use_container_width=True)
    st.metric("총 진단 수", len(df))
    st.metric("누적 비용(₩)", f"{df['total_cost_krw'].sum():,.0f}")

st.divider()
st.markdown("## 🏷️ 업종 벤치마크 (시드)")
ind = st.selectbox("업종 선택", INDUSTRIES)
stats = industry_stats(ind)
if stats:
    rows = []
    for kr in AREAS:
        key = next(k for k, v in AREA_KEY_TO_KR.items() if v == kr)
        if key in stats:
            s = stats[key]
            rows.append({"영역": kr, "n": s.n, "평균": s.mean, "p25": s.p25, "p50": s.p50, "p75": s.p75})
    st.dataframe(pd.DataFrame(rows), use_container_width=True)
else:
    st.warning("해당 업종 벤치마크가 없습니다 (기타 fallback).")

st.divider()
st.markdown("## 💸 LLM 호출 감사")
df = _safe_df(
    "SELECT ts, agent, model, tokens_in, tokens_out, cost_krw, latency_ms, status "
    "FROM llm_calls ORDER BY id DESC LIMIT 50"
)
if df.empty:
    st.info("아직 로깅된 호출이 없습니다.")
else:
    st.dataframe(df, use_container_width=True)
