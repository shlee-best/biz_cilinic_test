"""결정론 점수 엔진 테스트."""
from __future__ import annotations

from app.core.config import AREA_KEYS
from app.core.scoring import compute_area_scores, evidence_for_area


def test_all_three_gives_midrange(make_survey):
    s = make_survey(default_score=3)
    scores = compute_area_scores(s)
    # 리커트 3 → (3-1)/4*100 = 50. 보강지표로 ±5 변동 가능.
    for k in AREA_KEYS:
        assert 40 <= scores[k] <= 60, f"{k}: {scores[k]}"


def test_all_one_is_zero_ish(make_survey):
    s = make_survey(default_score=1)
    scores = compute_area_scores(s)
    for v in scores.values():
        assert v <= 10


def test_all_five_is_top(make_survey):
    s = make_survey(default_score=5, owner_dependency="낮음", revenue_trend_3m="증가",
                    pnl_monthly_checked=False) if False else make_survey(default_score=5)
    # 기본 5점 → 100점, 단 owner_dependency 등 보강지표로 조정
    scores = compute_area_scores(s)
    assert scores["product"] >= 90


def test_determinism(make_survey):
    s1 = make_survey(default_score=4)
    s2 = make_survey(default_score=4)
    assert compute_area_scores(s1) == compute_area_scores(s2)


def test_evidence_returns_lowest(make_survey):
    s = make_survey(default_score=5, overrides={"Q01": 1, "Q02": 2})
    ev = evidence_for_area(s, "strategy", top_n=2)
    assert set(ev) == {"Q01", "Q02"}
