"""Toss Payments 결제 서비스 (Phase 3).

- 테스트 환경: `TOSS_CLIENT_KEY=test_ck_...`, `TOSS_SECRET_KEY=test_sk_...` 사용
- 결제 요청: 클라이언트에서 Toss SDK 위젯 → 성공 시 `paymentKey` 반환
- 서버 확정: `confirm_payment()` 가 시크릿 키 Basic Auth 로 승인 호출
- 웹훅/폴링은 Streamlit 구조상 `st.query_params` 로 콜백 수신 → `confirm_payment` 호출

모든 결제 상태는 `paid_reports` 테이블로 영속화.
"""
from __future__ import annotations

import base64
import json
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Any, Callable

from loguru import logger

from ..core.config import get_settings
from ..data.db import connect


TOSS_CONFIRM_URL = "https://api.tosspayments.com/v1/payments/confirm"

# 테스트에서 주입 가능한 전송자. (status_code, response_json_bytes) 반환.
Transport = Callable[[str, dict[str, str], bytes, float], tuple[int, bytes]]


def _default_transport(url: str, headers: dict[str, str], body: bytes, timeout: float) -> tuple[int, bytes]:
    req = urllib.request.Request(url, data=body, headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:  # noqa: S310
            return resp.status, resp.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read() if e.fp else b""


@dataclass(frozen=True)
class PaymentIntent:
    """프론트에 넘길 결제 초기화 정보."""
    order_id: str
    amount: int
    order_name: str
    customer_email: str | None = None
    success_url: str = ""
    fail_url: str = ""


TIER_PRICES = {
    "pro": 29000,        # Pro 리포트
    "consulting": 300000, # 1:1 상담권
}


def make_order_id(diagnosis_id: int, tier: str) -> str:
    """주문 ID 규칙: biz-{tier}-{diagnosis_id}-{timestamp}."""
    import time
    return f"biz-{tier}-{diagnosis_id}-{int(time.time())}"


def build_intent(*, diagnosis_id: int, tier: str, customer_email: str | None = None) -> PaymentIntent:
    if tier not in TIER_PRICES:
        raise ValueError(f"알 수 없는 티어: {tier}")
    return PaymentIntent(
        order_id=make_order_id(diagnosis_id, tier),
        amount=TIER_PRICES[tier],
        order_name=f"경영클리닉 {tier.upper()} 리포트",
        customer_email=customer_email,
    )


def confirm_payment(
    *,
    payment_key: str,
    order_id: str,
    amount: int,
    diagnosis_id: int,
    tier: str,
    transport: Transport | None = None,
    timeout: float = 10.0,
) -> dict[str, Any]:
    """Toss 결제 승인 API 호출. 성공 시 paid_reports 레코드 생성/업데이트."""
    settings = get_settings()
    if not settings.toss_secret_key:
        raise RuntimeError("TOSS_SECRET_KEY 가 설정되지 않음. 결제 비활성 상태.")

    auth_raw = f"{settings.toss_secret_key}:".encode()
    auth_header = "Basic " + base64.b64encode(auth_raw).decode()
    payload = {"paymentKey": payment_key, "orderId": order_id, "amount": amount}
    body = json.dumps(payload).encode("utf-8")
    headers = {"Authorization": auth_header, "Content-Type": "application/json"}

    send = transport or _default_transport
    status, raw = send(TOSS_CONFIRM_URL, headers, body, timeout)

    if status >= 400:
        logger.error(f"Toss 승인 실패 {status}: {raw[:400]!r}")
        _record_payment(
            diagnosis_id=diagnosis_id, tier=tier, payment_key=payment_key, status="failed"
        )
        raise RuntimeError(f"Toss 승인 실패 (HTTP {status})")

    data: dict[str, Any] = json.loads(raw.decode("utf-8") or "{}")
    _record_payment(
        diagnosis_id=diagnosis_id,
        tier=tier,
        payment_key=payment_key,
        status=str(data.get("status", "DONE")).lower(),
    )
    return data


def _record_payment(*, diagnosis_id: int, tier: str, payment_key: str, status: str) -> int:
    with connect() as conn:
        cur = conn.execute(
            "INSERT INTO paid_reports (diagnosis_id, tier, toss_payment_key, status) "
            "VALUES (?, ?, ?, ?)",
            (diagnosis_id, tier, payment_key, status),
        )
        return int(cur.lastrowid)


def attach_pdf(*, paid_report_id: int, pdf_path: str) -> None:
    with connect() as conn:
        conn.execute(
            "UPDATE paid_reports SET pdf_path = ? WHERE id = ?",
            (pdf_path, paid_report_id),
        )


def is_payment_enabled() -> bool:
    s = get_settings()
    return bool(s.enable_payment and s.toss_client_key and s.toss_secret_key)
