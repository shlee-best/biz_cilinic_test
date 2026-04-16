"""설문 저장소."""
from __future__ import annotations

import json

from ..core.schema import SurveyInput
from .db import connect


def save_survey(survey: SurveyInput, user_hash: str = "") -> int:
    extras = {
        "revenue_trend_3m": survey.revenue_trend_3m,
        "repeat_rate_known": survey.repeat_rate_known,
        "repeat_rate_pct": survey.repeat_rate_pct,
        "owner_dependency": survey.owner_dependency,
        "pnl_monthly_checked": survey.pnl_monthly_checked,
        "cost_structure_known": survey.cost_structure_known,
        "main_channel": survey.main_channel,
    }
    with connect() as c:
        cur = c.execute(
            """INSERT INTO surveys(user_hash, industry, region, employees, revenue_band,
                                   answers_json, free_text, extras_json)
               VALUES(?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                user_hash,
                survey.industry,
                survey.region,
                survey.employees,
                survey.revenue_band,
                json.dumps([a.model_dump() for a in survey.answers], ensure_ascii=False),
                survey.free_text,
                json.dumps(extras, ensure_ascii=False),
            ),
        )
        return int(cur.lastrowid)
