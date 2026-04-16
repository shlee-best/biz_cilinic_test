"""비판 에이전트 — OpenAI. 진단의 근거부재/모순/환각/편향 플래그."""
from __future__ import annotations

import json

from ..core.schema import CriticReport, SurveyInput
from .base import AgentCall, run_agent


def run_critic(survey: SurveyInput, diagnosis_obj) -> AgentCall:
    diagnosis_json = json.dumps(
        diagnosis_obj.model_dump() if hasattr(diagnosis_obj, "model_dump") else diagnosis_obj,
        ensure_ascii=False,
        indent=2,
    )
    return run_agent(
        agent_name="critic",
        task="critic",
        prompt_template="critic.jinja2",
        context={"survey": survey, "diagnosis_json": diagnosis_json},
        model_cls=CriticReport,
        temperature=0.1,
    )
