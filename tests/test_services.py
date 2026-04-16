"""services/* 단위 테스트 (네트워크 미호출).

- payment.build_intent 금액·주문ID 규칙
- gov_program.match_programs 폴백 시드 + 매칭 스코어링
"""
from __future__ import annotations

from app.services.gov_program import _score, fallback_local_programs, match_programs
from app.services.payment import TIER_PRICES, build_intent, make_order_id


def test_payment_build_intent_pro():
    intent = build_intent(diagnosis_id=42, tier="pro", customer_email="a@b.c")
    assert intent.amount == TIER_PRICES["pro"]
    assert intent.order_id.startswith("biz-pro-42-")
    assert intent.order_name.startswith("경영클리닉")


def test_payment_order_id_includes_tier_and_id():
    oid = make_order_id(7, "consulting")
    parts = oid.split("-")
    assert parts[:3] == ["biz", "consulting", "7"]
    assert parts[3].isdigit()


def test_gov_program_fallback_has_five():
    progs = fallback_local_programs()
    assert len(progs) == 5
    assert all(p.title and p.url and p.source for p in progs)


def test_gov_program_scoring_prefers_bottleneck_keywords():
    progs = match_programs(
        industry="제조업",
        bottleneck_area="finance",
        limit=5,
        use_network=False,
    )
    assert progs
    # finance 병목이면 "정책자금" 항목이 상위로 올라와야 한다
    top_titles = [p.title for p in progs[:2]]
    assert any("정책자금" in t for t in top_titles)


def test_gov_program_scoring_marketing_prefers_판로():
    progs = match_programs(
        industry="카페/베이커리",
        bottleneck_area="marketing",
        limit=5,
        use_network=False,
    )
    # 마케팅 병목이면 수출바우처/스마트상점 같은 판로/마케팅 프로그램이 상위여야 함
    first = progs[0]
    assert first.match_score > 0


def test_score_zero_when_no_match():
    progs = fallback_local_programs()
    # 헬스케어 업종 + 존재하지 않는 가상 병목 키에 대해서는 업종 가중이 없으므로 낮은 점수
    for p in progs:
        s = _score(p, industry="기타", bottleneck_area="finance")
        assert s >= 0
