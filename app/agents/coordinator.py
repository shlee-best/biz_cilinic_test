"""Coordinator — 멀티에이전트 오케스트레이션.

흐름:
1) scoring.compute_area_scores (결정론)
2) bottleneck.rank_bottlenecks (알고리즘 후보)
3) diagnose_agent (LLM 1차 진단)
4) critic_agent (교차 검증). high severity 있으면 진단 1회 재실행.
5) bm_agent + prescribe_agent (병렬 가능하나 단순화 위해 순차)
6) 최종 병목 카드 (coordinator 프롬프트로 합본)
7) DiagnosisResult 반환 (DB 저장은 호출 측에서)

각 에이전트 실패 시 degraded=True 로 폴백 기본값 주입.
"""
from __future__ import annotations

import json
from dataclasses import dataclass

from loguru import logger

from ..core.benchmark import industry_means_stds
from ..core.bottleneck import rank_bottlenecks
from ..core.config import AREA_KEY_TO_KR, AREA_KEYS, get_settings
from ..core.prompts import render
from ..core.schema import (
    BMCard,
    BMType,
    BottleneckCard,
    CriticReport,
    DiagnosisResult,
    Prescription,
    PrescriptionSet,
    SurveyInput,
)
from ..core.scoring import compute_area_scores, evidence_for_area
from ..llm.router import route
from .base import AgentError, _parse_json, run_agent
from .bm_agent import run_bm_analyst
from .critic_agent import run_critic
from .diagnose_agent import DiagnoseOutput, run_diagnose
from .prescribe_agent import run_prescribe


@dataclass
class OrchestrationTrace:
    attempts: dict[str, int]
    costs_krw: dict[str, float]
    latencies_ms: dict[str, int]
    total_cost_krw: float


def _fallback_bm(survey: SurveyInput) -> BMCard:
    return BMCard(
        bm_type=BMType.PROJECT,
        revenue_model="주력 거래를 통한 단발성 매출 중심 (자동 추정)",
        recurring_ratio_pct=10,
        differentiators=["현장 경험"],
        scalability_score=40,
        risks=["반복 매출 구조 미약", "대표 의존도 높음"],
        proposal="반복 매출을 유도할 멤버십 또는 점검형 상품을 시범 도입하라.",
    )


def _fallback_prescriptions(primary_kr: str) -> PrescriptionSet:
    return PrescriptionSet(
        immediate=[Prescription(
            title=f"{primary_kr} 현황 1페이지 정리",
            action=f"{primary_kr} 영역의 현재 상태·지표·문제점을 1페이지로 오늘 정리한다.",
            kpi="1페이지 문서 작성 완료",
            cost_band="0원", owner="대표",
        )],
        short=[Prescription(
            title="핵심 고객 10명 인터뷰",
            action="핵심 고객 10명에게 구매 이유·불만을 30분씩 인터뷰한다.",
            kpi="10명 인터뷰 기록",
            cost_band="10만원 이하", owner="대표",
        )],
        mid=[Prescription(
            title="반복 매출 상품 1종 설계",
            action="재구매·멤버십·점검형 상품 1종을 설계해 시범 출시한다.",
            kpi="신상품 시범 고객 3명 확보",
            cost_band="10-100만원", owner="대표",
        )],
    )


def _fallback_bottleneck(primary: str, scores: dict[str, int]) -> BottleneckCard:
    primary_kr = AREA_KEY_TO_KR[primary]
    return BottleneckCard(
        primary_area=primary,
        secondary_area=None,
        headline=f"현재 가장 큰 제약은 {primary_kr} 영역으로, 여기가 해결돼야 다른 영역의 성과가 살아난다.",
        reasoning=f"8영역 점수 분포상 {primary_kr}(={scores.get(primary, 0)})이 상대적으로 낮아 "
                  "다른 영역의 투자 대비 성과를 눌러앉히는 구조다.",
        ripple_effect=f"{primary_kr} 개선 시 연쇄적으로 영업·재무 효율이 회복된다.",
        evidence_items=["Q01"],
    )


def orchestrate(survey: SurveyInput) -> tuple[DiagnosisResult, OrchestrationTrace]:
    settings = get_settings()
    attempts: dict[str, int] = {}
    costs: dict[str, float] = {}
    latencies: dict[str, int] = {}
    degraded = False

    # 1) 결정론 점수
    area_scores = compute_area_scores(survey)
    means, stds = industry_means_stds(survey.industry)
    candidates = rank_bottlenecks(area_scores, means, stds)
    primary_key = candidates[0].area_key if candidates else "strategy"

    # 2) 진단
    try:
        dcall = run_diagnose(survey)
        diagnosis: DiagnoseOutput = dcall.parsed
        attempts["diagnose"] = dcall.attempts
        costs["diagnose"] = dcall.response.cost_krw
        latencies["diagnose"] = dcall.response.latency_ms
    except AgentError as e:
        logger.error(f"진단 실패 → 기초 점수로 폴백: {e}")
        degraded = True
        from ..core.schema import AreaDiagnosis
        diagnosis = DiagnoseOutput(
            areas=[
                AreaDiagnosis(
                    area_key=k,
                    score=area_scores[k],
                    rationale=f"자동 폴백: {AREA_KEY_TO_KR[k]} 영역 기초 점수 기반 해석.",
                    evidence_items=evidence_for_area(survey, k, top_n=2) or ["Q01"],
                )
                for k in AREA_KEYS
            ]
        )
        attempts["diagnose"] = 0
        costs["diagnose"] = 0.0
        latencies["diagnose"] = 0

    # 3) 비판 (옵션)
    critic: CriticReport
    if settings.enable_critic:
        try:
            ccall = run_critic(survey, diagnosis)
            critic = ccall.parsed
            attempts["critic"] = ccall.attempts
            costs["critic"] = ccall.response.cost_krw
            latencies["critic"] = ccall.response.latency_ms

            # high severity 있으면 진단 1회 재실행
            highs = [f for f in critic.flags if f.severity == "high"]
            if highs:
                logger.info(f"Critic high flags: {len(highs)} → 진단 재실행")
                try:
                    dcall2 = run_diagnose(survey, repair_flags=[f.reason for f in highs])
                    diagnosis = dcall2.parsed
                    attempts["diagnose_retry"] = dcall2.attempts
                    costs["diagnose_retry"] = dcall2.response.cost_krw
                    latencies["diagnose_retry"] = dcall2.response.latency_ms
                except AgentError as e:
                    logger.warning(f"진단 재실행 실패, 1차 결과 유지: {e}")
        except AgentError as e:
            logger.warning(f"Critic 실패 → 생략: {e}")
            critic = CriticReport(flags=[], overall_trust=70)
    else:
        critic = CriticReport(flags=[], overall_trust=80)

    # 진단 결과에서 area_scores 업데이트 (LLM이 조정한 점수 우선)
    llm_scores = {a.area_key: a.score for a in diagnosis.areas}
    merged_scores = {k: llm_scores.get(k, area_scores[k]) for k in AREA_KEYS}

    # 4) BM 분석
    if settings.enable_bm_agent:
        try:
            bcall = run_bm_analyst(survey, merged_scores)
            bm: BMCard = bcall.parsed
            attempts["bm"] = bcall.attempts
            costs["bm"] = bcall.response.cost_krw
            latencies["bm"] = bcall.response.latency_ms
        except AgentError as e:
            logger.warning(f"BM 에이전트 실패 → 폴백: {e}")
            bm = _fallback_bm(survey)
            degraded = True
    else:
        bm = _fallback_bm(survey)

    # 5) 최종 병목 카드 (coordinator 프롬프트)
    try:
        bottleneck = _run_coordinator_bottleneck(
            survey=survey,
            candidates=candidates,
            diagnosis=diagnosis,
            bm=bm,
            attempts=attempts,
            costs=costs,
            latencies=latencies,
        )
    except AgentError as e:
        logger.warning(f"코디네이터 병목 카드 실패 → 폴백: {e}")
        bottleneck = _fallback_bottleneck(primary_key, merged_scores)
        degraded = True

    # 6) 처방
    try:
        pcall = run_prescribe(survey, bottleneck, merged_scores, bm)
        prescriptions: PrescriptionSet = pcall.parsed
        attempts["prescribe"] = pcall.attempts
        costs["prescribe"] = pcall.response.cost_krw
        latencies["prescribe"] = pcall.response.latency_ms
    except AgentError as e:
        logger.warning(f"처방 에이전트 실패 → 폴백: {e}")
        prescriptions = _fallback_prescriptions(AREA_KEY_TO_KR[bottleneck.primary_area])
        degraded = True

    result = DiagnosisResult(
        areas=diagnosis.areas,
        bottleneck=bottleneck,
        bm_card=bm,
        prescriptions=prescriptions,
        critic=critic,
        model_versions={
            "gemini_pro": settings.gemini_model_pro,
            "gemini_flash": settings.gemini_model_flash,
            "openai_critic": settings.openai_model_critic,
        },
        degraded=degraded,
        notes=f"총 비용 ≈ ₩{sum(costs.values()):.0f}" if costs else "",
    )
    trace = OrchestrationTrace(
        attempts=attempts,
        costs_krw=costs,
        latencies_ms=latencies,
        total_cost_krw=round(sum(costs.values()), 2),
    )
    return result, trace


def _run_coordinator_bottleneck(
    *,
    survey: SurveyInput,
    candidates,
    diagnosis: DiagnoseOutput,
    bm: BMCard,
    attempts: dict,
    costs: dict,
    latencies: dict,
) -> BottleneckCard:
    """최종 병목 카드 생성 — diagnose 와 같은 인프라로 래핑."""
    client = route("merge")
    ctx = {
        "candidates": [
            {
                "area_kr": AREA_KEY_TO_KR[c.area_key],
                "weighted": c.weighted,
                "internal_z": c.internal_z,
                "external_z": c.external_z,
                "upstream_of": [AREA_KEY_TO_KR[u] for u in c.upstream_of],
            }
            for c in candidates[:3]
        ],
        "diagnosis_json": json.dumps(diagnosis.model_dump(), ensure_ascii=False),
        "bm": bm,
    }
    prompt = render("coordinator.jinja2", **ctx)
    resp = client.generate_json(prompt, temperature=0.25)
    data = _parse_json(resp.text)
    card = BottleneckCard.model_validate(data)
    attempts["coordinator"] = 1
    costs["coordinator"] = resp.cost_krw
    latencies["coordinator"] = resp.latency_ms
    return card
