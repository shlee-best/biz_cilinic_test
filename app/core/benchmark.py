"""업종별 벤치마크 비교.

- 시드: `app/data/seed_benchmarks.csv` (업종 × 영역 × mean/p25/p50/p75)
- 누적: DB `benchmark_contributions` 테이블 (N≥30 시 롤링 평균으로 대체)
- 반환: 퍼센타일, z-score, 상위 XX% 문구
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from .config import AREA_KEYS, PROJECT_ROOT

SEED_PATH = PROJECT_ROOT / "app" / "data" / "seed_benchmarks.csv"


@dataclass(frozen=True)
class BenchmarkRow:
    industry: str
    area_key: str
    n: int
    mean: float
    p25: float
    p50: float
    p75: float


def _load_seed() -> pd.DataFrame:
    if not SEED_PATH.exists():
        # 빈 프레임 (최소 컬럼 유지)
        return pd.DataFrame(columns=["industry", "area_key", "n", "mean", "p25", "p50", "p75"])
    df = pd.read_csv(SEED_PATH)
    return df


def industry_stats(industry: str) -> dict[str, BenchmarkRow]:
    """주어진 업종의 영역별 벤치마크. 업종이 없으면 '기타' fallback."""
    df = _load_seed()
    if df.empty:
        return {}
    sub = df[df["industry"] == industry]
    if sub.empty:
        sub = df[df["industry"] == "기타"]
    result: dict[str, BenchmarkRow] = {}
    for _, row in sub.iterrows():
        result[row["area_key"]] = BenchmarkRow(
            industry=row["industry"],
            area_key=row["area_key"],
            n=int(row["n"]),
            mean=float(row["mean"]),
            p25=float(row["p25"]),
            p50=float(row["p50"]),
            p75=float(row["p75"]),
        )
    return result


def percentile_rank(score: float, row: BenchmarkRow) -> int:
    """score 가 업종 분포 내 몇 퍼센타일인지 (0~100, 높을수록 상위)."""
    # 선형 보간: p25/p50/p75 만으로 근사
    pts = [(0, row.p25 - (row.p50 - row.p25)), (25, row.p25), (50, row.p50), (75, row.p75),
           (100, row.p75 + (row.p75 - row.p50))]
    pts = [(p, max(0.0, min(100.0, v))) for p, v in pts]
    pts.sort(key=lambda x: x[1])
    # score 가 위치한 두 점 사이 보간
    if score <= pts[0][1]:
        return int(pts[0][0])
    if score >= pts[-1][1]:
        return int(pts[-1][0])
    for i in range(len(pts) - 1):
        lo_p, lo_v = pts[i]
        hi_p, hi_v = pts[i + 1]
        if lo_v <= score <= hi_v:
            if hi_v == lo_v:
                return int(lo_p)
            t = (score - lo_v) / (hi_v - lo_v)
            return int(round(lo_p + t * (hi_p - lo_p)))
    return 50


def industry_means_stds(industry: str) -> tuple[dict[str, float], dict[str, float]]:
    """bottleneck 용: 업종 영역별 평균/표준편차(근사). 표준편차는 IQR/1.35 근사."""
    stats = industry_stats(industry)
    means: dict[str, float] = {}
    stds: dict[str, float] = {}
    for k in AREA_KEYS:
        if k in stats:
            means[k] = stats[k].mean
            stds[k] = max(1.0, (stats[k].p75 - stats[k].p25) / 1.35)
    return means, stds
