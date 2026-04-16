"""LLM-as-judge 평가 하네스.

실제 LLM 호출이 필요하므로 GEMINI_API_KEY + OPENAI_API_KEY 가 모두 있을 때만 실행.
CI 에서는 자동 skip. 로컬에서 `pytest tests/test_agents_eval.py -v` 로 수동 실행.

흐름:
1) golden fixture → orchestrate() 로 DiagnosisResult 생성
2) GPT-4o-mini 에게 {근거성·구체성·실행가능성} 1~5 평가 요청 (JSON)
3) 평균 ≥ 4.0 게이트. 아니면 FAIL.
"""
from __future__ import annotations

import json
import os
from pathlib import Path

import pytest
import yaml

from app.core.schema import SurveyAnswer, SurveyInput
from app.core.survey_items import ITEMS

pytestmark = pytest.mark.skipif(
    not (os.getenv("GEMINI_API_KEY") and os.getenv("OPENAI_API_KEY")),
    reason="GEMINI_API_KEY + OPENAI_API_KEY 둘 다 있을 때만 평가 실행",
)

GOLDEN_DIR = Path(__file__).resolve().parent / "golden"
THRESHOLD = float(os.getenv("EVAL_THRESHOLD", "4.0"))


def _to_survey(fix: dict) -> SurveyInput:
    overrides = fix.get("overrides", {}) or {}
    default = int(fix.get("default_score", 3))
    answers = [
        SurveyAnswer(
            question_id=it.qid,
            area_key=it.area_key,
            score=int(overrides.get(it.qid, default)),
        )
        for it in ITEMS
    ]
    return SurveyInput(
        industry=fix["industry"],
        region="서울",
        employees=int(fix.get("employees", 3)),
        revenue_band=fix["revenue_band"],
        answers=answers,
        free_text=fix["free_text"],
        revenue_trend_3m=fix.get("revenue_trend_3m", "정체"),
        owner_dependency=fix.get("owner_dependency", "높음"),
        pnl_monthly_checked=bool(fix.get("pnl_monthly_checked", False)),
        cost_structure_known=bool(fix.get("cost_structure_known", False)),
    )


JUDGE_PROMPT = """당신은 경영진단 품질 평가자다.
아래 진단 결과를 3개 축으로 각 1~5 정수 평가하라.
- grounding (근거성): evidence_items 의 Q# 가 실제 낮은 점수 문항을 인용하고, 결론이 그 근거와 직접 연결되는가
- specificity (구체성): 처방이 구체적 수치·기간·행동을 포함하는가 (추상어·일반론 금지)
- actionability (실행가능성): 소상공인/중소기업 대표가 바로 실행 가능한가 (비용·담당·KPI 현실성)

반드시 다음 JSON 만 반환:
{"grounding": int, "specificity": int, "actionability": int, "reason": "50~200자 종합평"}

[설문 요약]
업종: {{industry}}, 매출대: {{revenue_band}}, 직원: {{employees}}명
추이: {{revenue_trend_3m}}, 대표의존: {{owner_dependency}}

[진단 결과 JSON]
{{diagnosis_json}}
"""


def _render_judge(survey: SurveyInput, diagnosis_json: str) -> str:
    return (
        JUDGE_PROMPT
        .replace("{{industry}}", survey.industry)
        .replace("{{revenue_band}}", survey.revenue_band)
        .replace("{{employees}}", str(survey.employees))
        .replace("{{revenue_trend_3m}}", survey.revenue_trend_3m)
        .replace("{{owner_dependency}}", survey.owner_dependency)
        .replace("{{diagnosis_json}}", diagnosis_json)
    )


FIXTURES = sorted(GOLDEN_DIR.glob("*.yaml"))


@pytest.mark.parametrize("fixture_path", FIXTURES, ids=lambda p: p.stem)
def test_llm_judge_passes_threshold(fixture_path: Path):
    from app.agents.coordinator import orchestrate
    from app.llm.openai_client import OpenAIClient

    fix = yaml.safe_load(fixture_path.read_text(encoding="utf-8"))
    survey = _to_survey(fix)
    result, _trace = orchestrate(survey)

    # 판단에 넣을 핵심만 발췌 (토큰 절약)
    payload = {
        "areas": [a.model_dump() for a in result.areas],
        "bottleneck": result.bottleneck.model_dump(),
        "bm_card": result.bm_card.model_dump(mode="json"),
        "prescriptions": result.prescriptions.model_dump(),
        "critic": result.critic.model_dump(),
    }
    judge_prompt = _render_judge(survey, json.dumps(payload, ensure_ascii=False, default=str))

    judge = OpenAIClient(model=os.getenv("EVAL_JUDGE_MODEL", "gpt-4o-mini"))
    resp = judge.generate_json(judge_prompt, temperature=0.0, max_tokens=512)
    data = json.loads(resp.text)

    scores = [int(data["grounding"]), int(data["specificity"]), int(data["actionability"])]
    avg = sum(scores) / len(scores)
    assert avg >= THRESHOLD, (
        f"{fixture_path.name} 평균 {avg:.2f} < 게이트 {THRESHOLD}\n"
        f"점수: {scores} / 판단: {data.get('reason')}"
    )
