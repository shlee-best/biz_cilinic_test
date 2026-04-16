"""커스텀 CSS 테마."""
from __future__ import annotations

import streamlit as st

CSS = """
<style>
html, body, [class*="st-"] {
  font-family: 'Pretendard', 'Apple SD Gothic Neo', 'Noto Sans KR', -apple-system, BlinkMacSystemFont, sans-serif;
  font-feature-settings: 'ss02', 'ss01';
}
.biz-card {
  border: 1px solid #E7EAF3;
  border-radius: 14px;
  padding: 20px 22px;
  background: #FFFFFF;
  box-shadow: 0 1px 2px rgba(16, 24, 40, 0.04);
  margin-bottom: 16px;
}
.biz-card.bottleneck { border-color: #FFB020; background: #FFF8EA; }
.biz-card.bm { border-color: #2F6BFF; background: #F0F4FF; }
.biz-badge {
  display: inline-block; padding: 2px 10px; border-radius: 999px;
  font-size: 12px; font-weight: 600; background: #F5F7FB; color: #344054;
  margin-right: 6px;
}
.biz-badge.danger { background: #FDECEC; color: #B42318; }
.biz-badge.good { background: #E6F4EA; color: #037847; }
.biz-headline { font-size: 22px; font-weight: 700; color: #101828; margin: 4px 0 10px; line-height: 1.3; }
.biz-label { font-size: 12px; color: #667085; font-weight: 500; }
.biz-cta {
  padding: 14px 18px; border-radius: 12px; background: #2F6BFF;
  color: white; font-weight: 700; text-align: center; margin: 12px 0;
}
</style>
"""


def inject_theme() -> None:
    st.markdown(CSS, unsafe_allow_html=True)
