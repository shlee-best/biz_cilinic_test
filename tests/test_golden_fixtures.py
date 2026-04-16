"""Golden fixture 구조 테스트 (LLM 미호출).

YAML 픽스처를 SurveyInput 으로 로드 → 결정론 점수/병목 후보가
expected.bottleneck_primary_in 집합 안에 들어오는지 검증한다.
LLM 호출이 필요한 필드(bottleneck.headline 등)는 `test_agents_eval.py`
에서 API 키가 있을 때만 별도 실행.
"""
from __future__ import annotations

from pathlib import Path

import pytest
import yaml

from app.core.benchmark import industry_means_stds
from app.core.bottleneck import rank_bottlenecks
from app.core.scoring import compute_area_scores
from app.core.survey_items import ITEMS
from app.core.schema import SurveyAnswer, SurveyInput


GOLDEN_DIR = Path(__file__).resolve().parent / "golden"


def _load(path: Path) -> dict:
    with path.open("r", encoding="utf-8") as f:
        return yaml.safe_load(f)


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


FIXTURES = sorted(GOLDEN_DIR.glob("*.yaml"))


@pytest.mark.parametrize("fixture_path", FIXTURES, ids=lambda p: p.stem)
def test_golden_top_candidate_matches_expected(fixture_path: Path):
    fix = _load(fixture_path)
    survey = _to_survey(fix)
    scores = compute_area_scores(survey)
    means, stds = industry_means_stds(survey.industry)
    ranked = rank_bottlenecks(scores, means, stds)
    assert ranked, "병목 후보가 생성되어야 한다"
    top2 = {ranked[0].area_key, ranked[1].area_key}
    expected = set(fix["expected"]["bottleneck_primary_in"])
    assert top2 & expected, (
        f"{fixture_path.name}: 상위 2개 병목 {top2} 이 기대집합 {expected} 과 겹치지 않음"
    )


@pytest.mark.parametrize("fixture_path", FIXTURES, ids=lambda p: p.stem)
def test_golden_scores_in_range(fixture_path: Path):
    fix = _load(fixture_path)
    survey = _to_survey(fix)
    scores = compute_area_scores(survey)
    assert len(scores) == 8
    for k, v in scores.items():
        assert 0 <= v <= 100, f"{fixture_path.name} {k}={v} 범위 벗어남"
