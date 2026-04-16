"""진단 에이전트 — Gemini Pro. 8영역 × (점수·해석·근거) 생성."""
from __future__ import annotations

from pydantic import BaseModel

from ..core.config import AREA_KEY_TO_KR
from ..core.schema import AreaDiagnosis, SurveyInput
from ..core.scoring import compute_area_scores
from ..core.survey_items import ITEM_BY_ID
from .base import AgentCall, run_agent


class DiagnoseOutput(BaseModel):
    areas: list[AreaDiagnosis]


def run_diagnose(survey: SurveyInput, repair_flags: list[str] | None = None) -> AgentCall:
    items_ctx = []
    answer_by_qid = {a.question_id: a for a in survey.answers}
    for qid, item in ITEM_BY_ID.items():
        a = answer_by_qid.get(qid)
        items_ctx.append(
            {
                "qid": qid,
                "area_kr": AREA_KEY_TO_KR[item.area_key],
                "text": item.text,
                "score": a.score if a else 0,
            }
        )

    base_scores = compute_area_scores(survey)
    base_scores_kr = {AREA_KEY_TO_KR[k]: v for k, v in base_scores.items()}

    ctx = {
        "survey": survey,
        "items": items_ctx,
        "base_scores": base_scores_kr,
    }
    if repair_flags:
        ctx["repair_hint"] = "이전 진단에 다음 결함: " + "; ".join(repair_flags)

    return run_agent(
        agent_name="diagnose",
        task="diagnose",
        prompt_template="diagnose.jinja2",
        context=ctx,
        model_cls=DiagnoseOutput,
        temperature=0.3,
    )
