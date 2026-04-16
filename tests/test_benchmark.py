"""벤치마크 로딩·퍼센타일 테스트."""
from __future__ import annotations

from app.core.benchmark import industry_means_stds, industry_stats, percentile_rank


def test_seed_loads_cafe():
    stats = industry_stats("카페/베이커리")
    assert "marketing" in stats
    assert stats["marketing"].mean > 0


def test_fallback_to_기타():
    stats = industry_stats("존재하지_않는_업종")
    assert stats  # 기타로 폴백
    assert len(stats) == 8


def test_percentile_ordering():
    stats = industry_stats("카페/베이커리")
    row = stats["marketing"]
    low = percentile_rank(row.p25 - 5, row)
    mid = percentile_rank(row.p50, row)
    high = percentile_rank(row.p75 + 5, row)
    assert low <= mid <= high


def test_industry_means_and_stds():
    m, s = industry_means_stds("IT서비스")
    assert "product" in m and "product" in s
    assert s["product"] > 0
