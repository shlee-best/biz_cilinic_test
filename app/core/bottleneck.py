"""TOC 하이브리드 병목 탐지.

내부 z-score (본인 평균 대비) + 외부 z-score (업종 벤치마크 대비)
+ 의존성 그래프 (상위 원인 영역 추적)
→ 상위 2개 후보를 LLM 진단 에이전트에 서사 생성용으로 전달.
"""
from __future__ import annotations

from dataclasses import dataclass
from statistics import mean, pstdev

from .config import AREA_KEYS

# 의존성 그래프: "키 영역이 낮으면 → 값 영역들도 무너진다"
# 즉 값 영역 문제의 상위 원인일 수 있다.
DEPENDENCY: dict[str, list[str]] = {
    "strategy": ["market", "product", "marketing", "sales", "operations", "finance", "hr"],
    "market": ["product", "marketing", "sales"],
    "product": ["marketing", "sales"],
    "marketing": ["sales"],
    "sales": ["finance"],
    "operations": ["finance", "sales"],
    "hr": ["operations", "sales"],
    "finance": [],
}


@dataclass(frozen=True)
class BottleneckCandidate:
    area_key: str
    internal_z: float
    external_z: float
    weighted: float
    upstream_of: list[str]  # 이 영역이 원인으로 영향을 주는 영역들


def _z(value: float, m: float, sd: float) -> float:
    if sd == 0:
        return 0.0
    return (value - m) / sd


def rank_bottlenecks(
    area_scores: dict[str, int],
    industry_means: dict[str, float] | None = None,
    industry_stds: dict[str, float] | None = None,
) -> list[BottleneckCandidate]:
    """병목 후보 순위 (가장 심각한 것부터)."""
    vals = [float(area_scores[k]) for k in AREA_KEYS]
    my_mean = mean(vals)
    my_std = pstdev(vals) if len(set(vals)) > 1 else 1.0

    candidates: list[BottleneckCandidate] = []
    for k in AREA_KEYS:
        s = float(area_scores[k])
        # 내부 z: 음수일수록 나쁨 → 부호 반전해 "심각도"로 변환
        internal = -_z(s, my_mean, my_std or 1.0)
        if industry_means and industry_stds and k in industry_means:
            external = -_z(s, industry_means[k], industry_stds.get(k, 1.0) or 1.0)
        else:
            # 벤치마크 없으면 0
            external = 0.0
        weighted = 0.6 * internal + 0.4 * external
        candidates.append(
            BottleneckCandidate(
                area_key=k,
                internal_z=round(internal, 3),
                external_z=round(external, 3),
                weighted=round(weighted, 3),
                upstream_of=DEPENDENCY.get(k, []),
            )
        )

    # 상위 원인 영역 가점: 낮은 하위 영역이 많을수록 진짜 원인
    low_areas = {k for k in AREA_KEYS if area_scores[k] < my_mean}
    adjusted: list[BottleneckCandidate] = []
    for c in candidates:
        downstream_low = sum(1 for d in c.upstream_of if d in low_areas)
        boost = 0.25 * downstream_low
        adjusted.append(
            BottleneckCandidate(
                area_key=c.area_key,
                internal_z=c.internal_z,
                external_z=c.external_z,
                weighted=round(c.weighted + boost, 3),
                upstream_of=c.upstream_of,
            )
        )

    adjusted.sort(key=lambda c: c.weighted, reverse=True)
    return adjusted


def primary_and_secondary(candidates: list[BottleneckCandidate]) -> tuple[str, str | None]:
    if not candidates:
        return ("strategy", None)
    primary = candidates[0].area_key
    secondary = candidates[1].area_key if len(candidates) > 1 and candidates[1].weighted > 0 else None
    # 같은 클러스터면 secondary 를 의존 영역에서 하나 고르기
    if secondary == primary:
        secondary = None
    return primary, secondary
