"""결정론적 점수 엔진.

LLM 없이 설문만으로 8영역 기초 점수를 계산한다. LLM은 이 점수를 "참조"하고
근거 문항으로 재해석하는 역할이다. (점수 자체를 LLM이 새로 만들지 않는다 → 환각 방지)

점수 체계:
- 각 문항 1~5 → (score - 1) / 4 * 100 (0~100 선형)
- 영역 점수 = 그 영역 문항들의 단순 평균, 정수 반올림
- 보강 지표(반복률/대표 의존도 등)는 가중 보정 (±5점 이내)
"""
from __future__ import annotations

from statistics import mean

from .config import AREA_KEYS
from .schema import SurveyInput


def _raw_to_100(raw: int) -> float:
    return (raw - 1) / 4 * 100


def compute_area_scores(survey: SurveyInput) -> dict[str, int]:
    """영역별 0~100 점수. 결정론."""
    buckets: dict[str, list[float]] = {k: [] for k in AREA_KEYS}
    for a in survey.answers:
        if a.area_key in buckets:
            buckets[a.area_key].append(_raw_to_100(a.score))

    scores: dict[str, int] = {}
    for k, vals in buckets.items():
        if not vals:
            scores[k] = 0
            continue
        base = mean(vals)
        scores[k] = int(round(_apply_boost(k, base, survey)))
    return scores


def _apply_boost(area_key: str, base: float, s: SurveyInput) -> float:
    """보강 지표에 따른 ±5점 보정 (clip 0~100)."""
    adj = 0.0
    if area_key == "finance":
        if s.pnl_monthly_checked:
            adj += 3
        if s.cost_structure_known:
            adj += 2
    if area_key == "marketing":
        if s.main_channel and len(s.main_channel) > 1:
            adj += 2
    if area_key == "sales":
        if s.repeat_rate_known and s.repeat_rate_pct is not None:
            if s.repeat_rate_pct >= 50:
                adj += 4
            elif s.repeat_rate_pct >= 30:
                adj += 2
    if area_key == "operations":
        mapping = {"낮음": 4, "보통": 1, "높음": -2, "매우높음": -5}
        adj += mapping.get(s.owner_dependency, 0)
    if area_key == "strategy":
        mapping = {"증가": 3, "정체": 0, "감소": -3}
        adj += mapping.get(s.revenue_trend_3m, 0)
    return max(0.0, min(100.0, base + adj))


def evidence_for_area(survey: SurveyInput, area_key: str, top_n: int = 3) -> list[str]:
    """해당 영역에서 가장 낮은 점수 문항 N개 (병목 근거로 사용)."""
    items = [a for a in survey.answers if a.area_key == area_key]
    items.sort(key=lambda a: a.score)
    return [a.question_id for a in items[:top_n]]
