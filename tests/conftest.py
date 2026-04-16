"""공용 픽스처."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.core.schema import SurveyAnswer, SurveyInput  # noqa: E402
from app.core.survey_items import ITEMS  # noqa: E402


def _answers(default: int = 3, overrides: dict[str, int] | None = None) -> list[SurveyAnswer]:
    o = overrides or {}
    return [
        SurveyAnswer(
            question_id=it.qid,
            area_key=it.area_key,
            score=o.get(it.qid, default),
        )
        for it in ITEMS
    ]


@pytest.fixture
def make_survey():
    def _make(
        *,
        industry: str = "카페/베이커리",
        revenue_band: str = "1-5억",
        employees: int = 3,
        default_score: int = 3,
        overrides: dict[str, int] | None = None,
        free_text: str = "역세권 카페. 테이크아웃 70%, 20-30대 직장인. 최근 신규 고객 감소로 마케팅 다각화 고민 중.",
        revenue_trend_3m: str = "정체",
        owner_dependency: str = "높음",
    ) -> SurveyInput:
        return SurveyInput(
            industry=industry,
            region="서울",
            employees=employees,
            revenue_band=revenue_band,
            answers=_answers(default_score, overrides),
            free_text=free_text,
            revenue_trend_3m=revenue_trend_3m,
            owner_dependency=owner_dependency,
            pnl_monthly_checked=False,
            cost_structure_known=False,
            main_channel="네이버",
        )
    return _make
