"""Pydantic 스키마 검증 테스트 — LLM 출력 변조 복구 대비."""
from __future__ import annotations

import pytest
from pydantic import ValidationError

from app.core.schema import (
    AreaDiagnosis,
    BMCard,
    BMType,
    BottleneckCard,
    CriticFlag,
    Prescription,
    PrescriptionSet,
    SurveyInput,
)


def test_area_diagnosis_requires_evidence():
    with pytest.raises(ValidationError):
        AreaDiagnosis(area_key="strategy", score=80, rationale="좋다" * 10, evidence_items=[])


def test_area_diagnosis_bad_qid():
    with pytest.raises(ValidationError):
        AreaDiagnosis(
            area_key="strategy", score=80, rationale="좋다" * 10, evidence_items=["X99"]
        )


def test_bm_card_caps_differentiators():
    with pytest.raises(ValidationError):
        BMCard(
            bm_type=BMType.PROJECT,
            revenue_model="단발성",
            recurring_ratio_pct=10,
            differentiators=["a", "b", "c", "d"],  # >3
            scalability_score=50,
            risks=["r"],
            proposal="반복 매출 구조 설계 제안 작성 30자 이상으로 충분히 작성하라.",
        )


def test_prescription_set_requires_items():
    with pytest.raises(ValidationError):
        PrescriptionSet(immediate=[], short=[], mid=[])


def test_bottleneck_headline_len():
    with pytest.raises(ValidationError):
        BottleneckCard(
            primary_area="strategy",
            headline="짧음",
            reasoning="x" * 40,
            ripple_effect="y" * 15,
            evidence_items=["Q01"],
        )


def test_survey_requires_48():
    with pytest.raises(ValidationError):
        SurveyInput(
            industry="카페/베이커리",
            revenue_band="1-5억",
            employees=3,
            answers=[],
            free_text="짧음" * 30,
        )


def test_critic_flag_types():
    f = CriticFlag(type="근거부재", severity="high", reason="근거가 명시되지 않았다.")
    assert f.severity == "high"


def test_prescription_cost_band():
    with pytest.raises(ValidationError):
        Prescription(title="ok ok", action="실행 문장", kpi="지표", cost_band="1억원")  # type: ignore[arg-type]
