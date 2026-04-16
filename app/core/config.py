"""환경 설정 및 피처 플래그.

모든 환경변수 접근은 이 모듈을 통해서만 이뤄져야 한다.
테스트 시 monkeypatch 로 `get_settings.cache_clear()` 호출 후 재설정 가능.
"""
from __future__ import annotations

import os
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(override=False)

PROJECT_ROOT = Path(__file__).resolve().parents[2]


def _bool(v: str | None, default: bool = False) -> bool:
    if v is None:
        return default
    return v.strip().lower() in {"1", "true", "yes", "on"}


@dataclass(frozen=True)
class Settings:
    # LLM
    gemini_api_key: str
    openai_api_key: str
    gemini_model_pro: str = "gemini-1.5-pro"
    gemini_model_flash: str = "gemini-1.5-flash"
    openai_model_critic: str = "gpt-4o-mini"

    # Payment
    toss_client_key: str = ""
    toss_secret_key: str = ""

    # DB
    db_path: str = "biz_clinic.db"

    # Feature flags
    enable_critic: bool = True
    enable_bm_agent: bool = True
    enable_payment: bool = False

    # 비용 캡 (원)
    cost_cap_per_diagnosis_krw: int = 1500

    @property
    def db_absolute_path(self) -> Path:
        p = Path(self.db_path)
        return p if p.is_absolute() else PROJECT_ROOT / p


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings(
        gemini_api_key=os.getenv("GEMINI_API_KEY", ""),
        openai_api_key=os.getenv("OPENAI_API_KEY", ""),
        gemini_model_pro=os.getenv("GEMINI_MODEL_PRO", "gemini-1.5-pro"),
        gemini_model_flash=os.getenv("GEMINI_MODEL_FLASH", "gemini-1.5-flash"),
        openai_model_critic=os.getenv("OPENAI_MODEL_CRITIC", "gpt-4o-mini"),
        toss_client_key=os.getenv("TOSS_CLIENT_KEY", ""),
        toss_secret_key=os.getenv("TOSS_SECRET_KEY", ""),
        db_path=os.getenv("BIZ_CLINIC_DB", "biz_clinic.db"),
        enable_critic=_bool(os.getenv("ENABLE_CRITIC"), True),
        enable_bm_agent=_bool(os.getenv("ENABLE_BM_AGENT"), True),
        enable_payment=_bool(os.getenv("ENABLE_PAYMENT"), False),
        cost_cap_per_diagnosis_krw=int(os.getenv("COST_CAP_PER_DIAGNOSIS_KRW", "1500")),
    )


# 8개 경영 영역 (불변)
AREAS: tuple[str, ...] = (
    "전략",
    "시장/고객",
    "제품/서비스",
    "마케팅",
    "영업",
    "운영",
    "재무",
    "조직/인사",
)

AREA_KEYS: tuple[str, ...] = (
    "strategy",
    "market",
    "product",
    "marketing",
    "sales",
    "operations",
    "finance",
    "hr",
)

AREA_KR_TO_KEY = dict(zip(AREAS, AREA_KEYS, strict=True))
AREA_KEY_TO_KR = dict(zip(AREA_KEYS, AREAS, strict=True))
