"""정부지원사업 RSS/API 매칭 (Phase 3).

현 단계:
- K-Startup, 중소벤처24, 소상공인마당 등의 공개 데이터 피드 파서
- 병목·업종·매출대 기반의 간단 키워드 매칭
- 네트워크 가용 시 실제 피드, 불가 시 `fallback_local_programs()` 시드 반환

스코어링: (업종/병목 키워드 매칭 수) * 2 + (마감일 가까움 가중) + (자금형 > 교육형)
"""
from __future__ import annotations

import urllib.error
import urllib.request
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Any, Callable

from loguru import logger

# 테스트 주입용 전송자: url → (status, text)
RssTransport = Callable[[str, float], tuple[int, str]]


def _default_rss_transport(url: str, timeout: float) -> tuple[int, str]:
    req = urllib.request.Request(url, headers={"User-Agent": "biz-clinic/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:  # noqa: S310
            return resp.status, resp.read().decode("utf-8", errors="replace")
    except urllib.error.URLError as e:
        logger.warning(f"RSS URL 오류 {url}: {e}")
        return 0, ""


K_STARTUP_RSS = "https://www.k-startup.go.kr/web/module/bbs/selectAnnouncementRssList.do"
SBIZ_RSS = "https://www.sbiz.or.kr/sup/bbs/selectBbsRssList.do"


@dataclass
class GovProgram:
    title: str
    url: str
    source: str
    deadline: str | None = None
    summary: str = ""
    tags: list[str] = field(default_factory=list)
    match_score: float = 0.0


# 업종 → 검색 키워드 힌트
_INDUSTRY_HINT: dict[str, list[str]] = {
    "카페/베이커리": ["소상공인", "외식", "상권"],
    "음식점": ["외식", "소상공인", "상권"],
    "미용/뷰티": ["소상공인", "서비스업"],
    "소매유통": ["유통", "소상공인"],
    "온라인쇼핑몰": ["온라인", "이커머스", "수출"],
    "제조업": ["제조", "스마트공장", "수출", "R&D"],
    "IT서비스": ["IT", "SaaS", "글로벌", "R&D"],
    "교육/컨설팅": ["지식서비스", "교육"],
    "헬스케어": ["바이오", "헬스", "디지털헬스"],
    "기타": ["소상공인", "중소기업"],
}

# 병목 영역 → 프로그램 카테고리 힌트
_BOTTLENECK_HINT: dict[str, list[str]] = {
    "strategy": ["컨설팅", "진단", "경영"],
    "market": ["시장조사", "판로", "해외"],
    "product": ["R&D", "제품개발", "시제품"],
    "marketing": ["마케팅", "브랜드", "판로"],
    "sales": ["판로", "수출", "B2B"],
    "operations": ["스마트공장", "자동화", "생산성"],
    "finance": ["정책자금", "융자", "보증"],
    "hr": ["인력", "교육", "채용"],
}


def fetch_rss(url: str, *, timeout: float = 5.0, transport: RssTransport | None = None) -> list[dict[str, Any]]:
    """단순 RSS 파싱 — feedparser 가 있으면 사용, 없으면 빈 리스트."""
    try:
        import feedparser  # type: ignore
    except Exception:  # pragma: no cover
        logger.info("feedparser 미설치 → RSS 파싱 skip, 로컬 시드 사용")
        return []

    send = transport or _default_rss_transport
    status, text = send(url, timeout)
    if status and status >= 400:
        logger.warning(f"RSS {url} HTTP {status}")
        return []
    if not text:
        return []

    parsed = feedparser.parse(text)
    return [dict(e) for e in parsed.entries]


def _score(program: GovProgram, *, industry: str, bottleneck_area: str) -> float:
    text = f"{program.title} {program.summary}".lower()
    s = 0.0
    for kw in _INDUSTRY_HINT.get(industry, []):
        if kw.lower() in text:
            s += 2.0
    for kw in _BOTTLENECK_HINT.get(bottleneck_area, []):
        if kw.lower() in text:
            s += 2.0
    # 마감 근접 가중
    if program.deadline:
        try:
            dt = datetime.fromisoformat(program.deadline)
            days = (dt - datetime.now()).days
            if 0 <= days <= 14:
                s += 1.5
            elif 0 <= days <= 30:
                s += 0.75
        except ValueError:
            pass
    return round(s, 2)


def fallback_local_programs() -> list[GovProgram]:
    """네트워크 불가 시 기본 큐레이션 (정기 프로그램)."""
    today = datetime.now()
    return [
        GovProgram(
            title="소상공인 경영컨설팅 지원사업",
            url="https://www.sbiz.or.kr",
            source="소상공인시장진흥공단",
            deadline=(today + timedelta(days=21)).date().isoformat(),
            summary="소상공인 대상 경영진단·컨설팅 비용 일부 지원",
            tags=["경영", "컨설팅", "소상공인"],
        ),
        GovProgram(
            title="중소기업 정책자금 (운전자금)",
            url="https://www.kosmes.or.kr",
            source="중소벤처기업진흥공단",
            deadline=None,
            summary="재무 개선 필요 기업 대상 저리 운전자금 융자",
            tags=["정책자금", "융자", "재무"],
        ),
        GovProgram(
            title="스마트상점 기술보급 사업",
            url="https://www.smartstore.go.kr",
            source="중기부",
            deadline=(today + timedelta(days=45)).date().isoformat(),
            summary="소상공인 매장 디지털 전환(POS·키오스크·온라인 판로) 비용 지원",
            tags=["마케팅", "DX", "소상공인"],
        ),
        GovProgram(
            title="수출바우처 (마케팅/판로개척)",
            url="https://www.exportvoucher.com",
            source="중기부·KOTRA",
            deadline=(today + timedelta(days=60)).date().isoformat(),
            summary="해외 진출 마케팅·번역·전시회 비용 바우처 지원",
            tags=["수출", "마케팅", "판로"],
        ),
        GovProgram(
            title="내일채움공제 (인력 유지)",
            url="https://www.sbcplan.or.kr",
            source="중기부",
            deadline=None,
            summary="중소기업 핵심 인력 장기재직 유도 (공제 매칭)",
            tags=["인력", "교육", "채용"],
        ),
    ]


def match_programs(
    *,
    industry: str,
    bottleneck_area: str,
    limit: int = 5,
    use_network: bool = False,
    rss_transport: RssTransport | None = None,
) -> list[GovProgram]:
    """병목·업종 기반 지원사업 상위 N개 반환."""
    programs: list[GovProgram] = []
    if use_network:
        for src_name, url in (("K-Startup", K_STARTUP_RSS), ("소상공인", SBIZ_RSS)):
            for e in fetch_rss(url, transport=rss_transport):
                programs.append(
                    GovProgram(
                        title=str(e.get("title", "")).strip(),
                        url=str(e.get("link", "")).strip(),
                        source=src_name,
                        deadline=None,
                        summary=str(e.get("summary", ""))[:300],
                    )
                )
    if not programs:
        programs = fallback_local_programs()

    for p in programs:
        p.match_score = _score(p, industry=industry, bottleneck_area=bottleneck_area)

    programs.sort(key=lambda x: x.match_score, reverse=True)
    return programs[:limit]
