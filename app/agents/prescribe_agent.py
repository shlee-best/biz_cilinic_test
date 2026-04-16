"""처방 에이전트 — Gemini Flash. 즉시/단기/중기 3단 처방."""
from __future__ import annotations

from ..core.config import AREA_KEY_TO_KR
from ..core.schema import BMCard, BottleneckCard, PrescriptionSet, SurveyInput
from .base import AgentCall, run_agent


def run_prescribe(
    survey: SurveyInput,
    bottleneck: BottleneckCard,
    area_scores: dict[str, int],
    bm: BMCard,
) -> AgentCall:
    ctx = {
        "survey": survey,
        "bottleneck": {
            "primary_kr": AREA_KEY_TO_KR.get(bottleneck.primary_area, bottleneck.primary_area),
            "secondary_kr": AREA_KEY_TO_KR.get(bottleneck.secondary_area or "", None),
            "reasoning": bottleneck.reasoning,
        },
        "scores": {AREA_KEY_TO_KR[k]: v for k, v in area_scores.items()},
        "bm": bm,
    }
    return run_agent(
        agent_name="prescribe",
        task="prescribe",
        prompt_template="prescribe.jinja2",
        context=ctx,
        model_cls=PrescriptionSet,
        temperature=0.4,
    )
