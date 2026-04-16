"""Pydantic 모델 — 시스템 전체의 데이터 계약.

모든 LLM 출력은 이 모델로 검증된다. Pydantic ValidationError 발생 시
agents.base 가 repair 프롬프트로 최대 2회 재시도한다.

설계 원칙:
- 모든 점수는 0~100 정수
- 모든 근거 있는 주장은 `evidence_items`(설문 Q# 리스트)로 뒷받침
- strict=True 로 외부값 침입 금지
"""
from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


# ----- 입력(설문) -----

class SurveyAnswer(BaseModel):
    """설문 한 문항의 응답 (1~5 리커트)."""
    model_config = ConfigDict(extra="forbid")

    question_id: str = Field(..., pattern=r"^Q\d{2}$")
    area_key: str
    score: int = Field(..., ge=1, le=5)


class SurveyInput(BaseModel):
    """48문항 설문 입력 전체."""
    model_config = ConfigDict(extra="forbid")

    industry: str = Field(..., min_length=1, max_length=40)
    region: str = Field(default="", max_length=40)
    employees: int = Field(..., ge=0, le=10000)
    revenue_band: str = Field(..., description="<1억 | 1-5억 | 5-10억 | 10-50억 | 50억+")
    answers: list[SurveyAnswer] = Field(..., min_length=48, max_length=48)
    free_text: str = Field(..., min_length=50, max_length=4000, description="사업 소개 최소 50자")

    # 보강 지표 (2층 데이터 — Phase 1 에서도 수집)
    revenue_trend_3m: Literal["증가", "정체", "감소"] = "정체"
    repeat_rate_known: bool = False
    repeat_rate_pct: int | None = Field(default=None, ge=0, le=100)
    owner_dependency: Literal["매우높음", "높음", "보통", "낮음"] = "높음"
    pnl_monthly_checked: bool = False
    cost_structure_known: bool = False
    main_channel: str = Field(default="", max_length=60)

    @field_validator("answers")
    @classmethod
    def _all_48_unique(cls, v: list[SurveyAnswer]) -> list[SurveyAnswer]:
        ids = [a.question_id for a in v]
        if len(set(ids)) != 48:
            raise ValueError("문항 ID는 Q01~Q48 까지 고유해야 합니다.")
        return v


# ----- 영역 진단 결과 -----

class AreaDiagnosis(BaseModel):
    model_config = ConfigDict(extra="forbid")

    area_key: str
    score: int = Field(..., ge=0, le=100)
    rationale: str = Field(..., min_length=20, max_length=600)
    evidence_items: list[str] = Field(..., min_length=1, description="Q01~Q48 중 근거 문항")

    @field_validator("evidence_items")
    @classmethod
    def _valid_qids(cls, v: list[str]) -> list[str]:
        for q in v:
            if not (q.startswith("Q") and len(q) == 3 and q[1:].isdigit()):
                raise ValueError(f"evidence_items 형식 오류: {q}")
        return v


# ----- 병목 -----

class BottleneckCard(BaseModel):
    model_config = ConfigDict(extra="forbid")

    primary_area: str
    secondary_area: str | None = None
    headline: str = Field(..., min_length=10, max_length=200, description="한 줄 진단")
    reasoning: str = Field(..., min_length=30, max_length=800)
    ripple_effect: str = Field(..., min_length=10, max_length=400, description="병목 해소 시 동반 개선 영역")
    evidence_items: list[str] = Field(..., min_length=1)


# ----- BM 차별화 카드 -----

class BMType(str, Enum):
    SUBSCRIPTION = "구독"
    TRANSACTION = "거래"
    PROJECT = "프로젝트"
    FRANCHISE = "프랜차이즈"
    PLATFORM = "플랫폼"
    HYBRID = "하이브리드"


class BMCard(BaseModel):
    model_config = ConfigDict(extra="forbid")

    bm_type: BMType
    revenue_model: str = Field(..., min_length=5, max_length=200)
    recurring_ratio_pct: int = Field(..., ge=0, le=100)
    differentiators: list[str] = Field(..., min_length=1, max_length=3)
    scalability_score: int = Field(..., ge=0, le=100)
    risks: list[str] = Field(..., min_length=1, max_length=3)
    proposal: str = Field(..., min_length=30, max_length=800, description="BM 개선 제안")


# ----- 처방 -----

class Prescription(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str = Field(..., min_length=5, max_length=100)
    action: str = Field(..., min_length=10, max_length=400)
    kpi: str = Field(..., min_length=3, max_length=120)
    cost_band: Literal["0원", "10만원 이하", "10-100만원", "100만원+"] = "10만원 이하"
    owner: str = Field(default="대표", max_length=40)


class PrescriptionSet(BaseModel):
    model_config = ConfigDict(extra="forbid")
    immediate: list[Prescription] = Field(..., min_length=1, max_length=5, description="0~7일")
    short: list[Prescription] = Field(..., min_length=1, max_length=5, description="30일")
    mid: list[Prescription] = Field(..., min_length=1, max_length=5, description="90일")


# ----- 비판(Critic) -----

class CriticFlag(BaseModel):
    model_config = ConfigDict(extra="forbid")

    area_key: str | None = None
    type: Literal["근거부재", "논리모순", "환각", "낙관편향", "비관편향", "추상어"]
    severity: Literal["low", "medium", "high"]
    reason: str = Field(..., min_length=10, max_length=400)


class CriticReport(BaseModel):
    model_config = ConfigDict(extra="forbid")
    flags: list[CriticFlag] = Field(default_factory=list)
    overall_trust: int = Field(..., ge=0, le=100)


# ----- 최종 통합 진단 결과 -----

class DiagnosisResult(BaseModel):
    """Coordinator 가 최종 반환하는 통합 결과. DB 저장 단위."""
    model_config = ConfigDict(extra="forbid")

    survey_id: str | None = None
    created_at: datetime = Field(default_factory=datetime.utcnow)
    areas: list[AreaDiagnosis] = Field(..., min_length=8, max_length=8)
    bottleneck: BottleneckCard
    bm_card: BMCard
    prescriptions: PrescriptionSet
    critic: CriticReport
    model_versions: dict[str, str] = Field(default_factory=dict)
    degraded: bool = False
    notes: str = ""
