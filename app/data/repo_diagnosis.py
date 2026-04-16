"""진단 결과 저장소."""
from __future__ import annotations

import json

from ..core.config import AREA_KEYS
from ..core.schema import DiagnosisResult
from .db import connect


def save_diagnosis(survey_id: int, result: DiagnosisResult, total_cost_krw: float = 0.0) -> int:
    scores = {a.area_key: a.score for a in result.areas}
    with connect() as c:
        cur = c.execute(
            """INSERT INTO diagnoses(survey_id, scores_json, bottleneck_json, bm_card_json,
                                     prescriptions_json, critic_flags_json, model_versions_json,
                                     degraded, total_cost_krw)
               VALUES(?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                survey_id,
                json.dumps(
                    [a.model_dump() for a in result.areas], ensure_ascii=False
                ),
                result.bottleneck.model_dump_json(),
                result.bm_card.model_dump_json(),
                result.prescriptions.model_dump_json(),
                result.critic.model_dump_json(),
                json.dumps(result.model_versions, ensure_ascii=False),
                int(result.degraded),
                total_cost_krw,
            ),
        )
        diag_id = int(cur.lastrowid)

        # 익명화 기여: 업종별 영역 점수 append
        industry = c.execute(
            "SELECT industry FROM surveys WHERE id = ?", (survey_id,)
        ).fetchone()
        if industry:
            ind = industry["industry"]
            for k in AREA_KEYS:
                c.execute(
                    "INSERT INTO benchmark_contributions(industry, area_key, score) VALUES(?,?,?)",
                    (ind, k, float(scores.get(k, 0))),
                )
        return diag_id


def log_llm_call(
    diagnosis_id: int | None,
    agent: str,
    model: str,
    tokens_in: int,
    tokens_out: int,
    cost_krw: float,
    latency_ms: int,
    status: str,
) -> None:
    with connect() as c:
        c.execute(
            """INSERT INTO llm_calls(diagnosis_id, agent, model, tokens_in, tokens_out,
                                     cost_krw, latency_ms, status)
               VALUES(?,?,?,?,?,?,?,?)""",
            (diagnosis_id, agent, model, tokens_in, tokens_out, cost_krw, latency_ms, status),
        )
