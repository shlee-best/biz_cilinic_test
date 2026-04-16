"""BM 분석 에이전트 — Gemini Flash. BM 차별화 카드 생성."""
from __future__ import annotations

from ..core.config import AREA_KEY_TO_KR
from ..core.schema import BMCard, SurveyInput
from .base import AgentCall, run_agent


def run_bm_analyst(survey: SurveyInput, area_scores: dict[str, int]) -> AgentCall:
    # area_scores 는 key 기준. 프롬프트는 4개 주요 영역만 사용.
    scores = {
        "product": area_scores.get("product", 0),
        "market": area_scores.get("market", 0),
        "sales": area_scores.get("sales", 0),
        "marketing": area_scores.get("marketing", 0),
    }
    return run_agent(
        agent_name="bm_analyst",
        task="bm",
        prompt_template="bm_analyst.jinja2",
        context={"survey": survey, "scores": scores, "area_kr": AREA_KEY_TO_KR},
        model_cls=BMCard,
        temperature=0.4,
    )
