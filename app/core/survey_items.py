"""48문항 × 8영역 설문 정의.

각 문항은 5점 리커트 (1=전혀 아니다 ~ 5=매우 그렇다).
경영지도사의 현장클리닉 인터뷰 실무 흐름을 반영해 작성.
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Item:
    qid: str
    area_key: str
    text: str


# fmt: off
ITEMS: list[Item] = [
    # 전략 (strategy) — Q01~Q06
    Item("Q01", "strategy", "회사의 3년 이내 목표와 방향이 대표/팀에게 명확히 공유되어 있다."),
    Item("Q02", "strategy", "경쟁사 대비 우리의 포지셔닝을 한 문장으로 설명할 수 있다."),
    Item("Q03", "strategy", "올해 핵심 우선순위 3개를 명확히 정의하고 주기적으로 점검한다."),
    Item("Q04", "strategy", "시장 변화와 고객 니즈 변화를 분기 1회 이상 공식적으로 검토한다."),
    Item("Q05", "strategy", "중장기 성장 시나리오(낙관/기본/비관)를 작성해 두었다."),
    Item("Q06", "strategy", "전략에 기반한 올해 KPI가 수치로 정의되어 있다."),

    # 시장/고객 (market) — Q07~Q12
    Item("Q07", "market", "우리의 핵심 고객군(페르소나)을 2개 이내로 명확히 정의했다."),
    Item("Q08", "market", "핵심 고객이 실제로 지불 의향을 가진 문제를 알고 있다."),
    Item("Q09", "market", "최근 6개월 이내 고객 인터뷰/설문을 수행했다."),
    Item("Q10", "market", "경쟁 제품/서비스의 강·약점을 구조적으로 정리했다."),
    Item("Q11", "market", "시장의 계절성·주기성 영향을 수치로 파악하고 있다."),
    Item("Q12", "market", "우리 상품을 찾는 고객 여정(검색→구매)을 단계별로 알고 있다."),

    # 제품/서비스 (product) — Q13~Q18
    Item("Q13", "product", "우리 가치 제안(Value Proposition)을 한 문장으로 정리했다."),
    Item("Q14", "product", "상품 라인업이 고객 문제 해결을 기준으로 설계되었다."),
    Item("Q15", "product", "경쟁 대비 뚜렷한 차별화 요소가 최소 1개 이상 있다."),
    Item("Q16", "product", "품질·CS 이슈 발생 시 재현·개선 프로세스가 있다."),
    Item("Q17", "product", "상품 가격 체계가 원가·시장가·가치 기반으로 설계되었다."),
    Item("Q18", "product", "신제품/신서비스 개발 파이프라인이 존재한다."),

    # 마케팅 (marketing) — Q19~Q24
    Item("Q19", "marketing", "주력 유입 채널이 2개 이상이며 각 채널의 성과를 측정한다."),
    Item("Q20", "marketing", "랜딩페이지/소개자료가 고객 언어로 작성되어 있다."),
    Item("Q21", "marketing", "광고/콘텐츠 성과를 CAC/ROAS 등으로 주기적으로 측정한다."),
    Item("Q22", "marketing", "브랜드 메시지가 모든 채널에서 일관되게 유지된다."),
    Item("Q23", "marketing", "콘텐츠 제작·발행 주기가 정해져 있고 지켜진다."),
    Item("Q24", "marketing", "유입 대비 전환율(Conversion)을 측정하고 개선 실험을 한다."),

    # 영업 (sales) — Q25~Q30
    Item("Q25", "sales", "표준 영업 프로세스(리드→상담→계약)가 문서화되어 있다."),
    Item("Q26", "sales", "영업 파이프라인을 CRM 또는 시트로 관리한다."),
    Item("Q27", "sales", "주요 단계별 전환율을 알고 있다."),
    Item("Q28", "sales", "재구매·재방문·업셀 구조가 설계되어 있다."),
    Item("Q29", "sales", "고객 불만 대응 SLA와 에스컬레이션 기준이 있다."),
    Item("Q30", "sales", "평균 객단가와 계약당 수익성을 파악하고 있다."),

    # 운영 (operations) — Q31~Q36
    Item("Q31", "operations", "핵심 업무 프로세스가 문서/매뉴얼로 정리되어 있다."),
    Item("Q32", "operations", "대표가 1주일 자리를 비워도 핵심 업무가 유지된다."),
    Item("Q33", "operations", "주요 업무의 SLA/리드타임이 측정된다."),
    Item("Q34", "operations", "반복 업무의 자동화/도구화가 일정 수준 이뤄져 있다."),
    Item("Q35", "operations", "공급망/외주 리스크를 사전에 관리한다."),
    Item("Q36", "operations", "재고/자산/현물 관리가 시스템적으로 이뤄진다."),

    # 재무 (finance) — Q37~Q42
    Item("Q37", "finance", "월 단위 손익을 정기적으로 확인한다."),
    Item("Q38", "finance", "원가 구조(재료/인건/고정비)를 정확히 알고 있다."),
    Item("Q39", "finance", "3~6개월 현금흐름 예측을 하고 있다."),
    Item("Q40", "finance", "매출 집중 리스크(특정 고객/채널 의존)를 관리한다."),
    Item("Q41", "finance", "세무/회계가 전문가와 분기 1회 이상 점검된다."),
    Item("Q42", "finance", "투자/지원사업 조달 옵션을 사전에 설계해 두었다."),

    # 조직/인사 (hr) — Q43~Q48
    Item("Q43", "hr", "구성원의 역할(R&R)과 책임 범위가 문서화되어 있다."),
    Item("Q44", "hr", "채용 기준과 온보딩 절차가 정해져 있다."),
    Item("Q45", "hr", "성과 피드백/면담이 주기적으로 이뤄진다."),
    Item("Q46", "hr", "이직·결원 시 업무 공백을 최소화하는 대비책이 있다."),
    Item("Q47", "hr", "대표의 시간을 '성장'과 '운영'으로 구분해 관리한다."),
    Item("Q48", "hr", "교육/성장 기회가 최소 연 1회 이상 제공된다."),
]
# fmt: on


ITEM_BY_ID: dict[str, Item] = {i.qid: i for i in ITEMS}


def items_by_area(area_key: str) -> list[Item]:
    return [i for i in ITEMS if i.area_key == area_key]


REVENUE_BANDS: tuple[str, ...] = ("<1억", "1-5억", "5-10억", "10-50억", "50억+")

INDUSTRIES: tuple[str, ...] = (
    "카페/베이커리", "음식점", "미용/뷰티", "소매유통", "온라인쇼핑몰",
    "제조업", "IT서비스", "교육/컨설팅", "헬스케어", "기타",
)
