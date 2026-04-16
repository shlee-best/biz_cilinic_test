"""병목 탐지 알고리즘 테스트."""
from __future__ import annotations

from app.core.bottleneck import primary_and_secondary, rank_bottlenecks


def test_weakest_area_ranks_first():
    scores = {"strategy": 70, "market": 60, "product": 60, "marketing": 20,
              "sales": 55, "operations": 60, "finance": 55, "hr": 65}
    ranked = rank_bottlenecks(scores)
    assert ranked[0].area_key == "marketing"


def test_upstream_bonus_when_multiple_downstream_low():
    # 전략이 낮고, 그 하위(marketing/sales/operations)도 모두 낮다면
    # 전략이 진짜 병목으로 올라와야 한다.
    scores = {"strategy": 30, "market": 40, "product": 45, "marketing": 40,
              "sales": 40, "operations": 40, "finance": 50, "hr": 50}
    ranked = rank_bottlenecks(scores)
    top2 = {ranked[0].area_key, ranked[1].area_key}
    assert "strategy" in top2


def test_primary_and_secondary_no_duplicate():
    scores = {"strategy": 30, "market": 30, "product": 45, "marketing": 40,
              "sales": 40, "operations": 40, "finance": 50, "hr": 50}
    ranked = rank_bottlenecks(scores)
    p, s = primary_and_secondary(ranked)
    assert p != s
