"""Google AI Studio (Gemini) 클라이언트.

- JSON 강제 출력 모드 (`response_mime_type="application/json"`)
- 비용/지연/토큰 메트릭 반환
- 키가 없으면 ImportError 없이 즉시 실패 (테스트에서 모킹 가능)
"""
from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Any

from loguru import logger

from ..core.config import get_settings


@dataclass
class LLMResponse:
    text: str
    model: str
    tokens_in: int
    tokens_out: int
    latency_ms: int
    cost_krw: float
    raw: Any = None


# Gemini 가격 (2025-04 기준 근사, 원화; 1 USD = 1400 KRW 가정)
_GEMINI_COST_PER_1K: dict[str, tuple[float, float]] = {
    "gemini-1.5-pro": (1.75, 7.0),      # (input, output) KRW per 1k tokens
    "gemini-1.5-flash": (0.105, 0.42),
    "gemini-2.5-pro": (1.75, 7.0),
}


def _estimate_cost_krw(model: str, tokens_in: int, tokens_out: int) -> float:
    p_in, p_out = _GEMINI_COST_PER_1K.get(model, (1.0, 3.0))
    return round(tokens_in / 1000 * p_in + tokens_out / 1000 * p_out, 2)


class GeminiClient:
    def __init__(self, model: str | None = None):
        self.settings = get_settings()
        self.model_name = model or self.settings.gemini_model_pro
        self._client = None

    def _ensure(self):
        if self._client is not None:
            return
        if not self.settings.gemini_api_key:
            raise RuntimeError("GEMINI_API_KEY 가 설정되지 않았습니다. .env 확인.")
        import google.generativeai as genai
        genai.configure(api_key=self.settings.gemini_api_key)
        self._client = genai.GenerativeModel(self.model_name)

    def generate_json(self, prompt: str, *, temperature: float = 0.3, max_tokens: int = 4096) -> LLMResponse:
        """JSON 강제 출력. 실패 시 예외."""
        self._ensure()
        t0 = time.time()
        try:
            resp = self._client.generate_content(  # type: ignore[union-attr]
                prompt,
                generation_config={
                    "temperature": temperature,
                    "max_output_tokens": max_tokens,
                    "response_mime_type": "application/json",
                },
            )
        except Exception as e:
            logger.error(f"Gemini 호출 실패: {e}")
            raise

        latency_ms = int((time.time() - t0) * 1000)
        text = (resp.text or "").strip()
        usage = getattr(resp, "usage_metadata", None)
        tokens_in = int(getattr(usage, "prompt_token_count", 0) or 0)
        tokens_out = int(getattr(usage, "candidates_token_count", 0) or 0)
        cost = _estimate_cost_krw(self.model_name, tokens_in, tokens_out)
        return LLMResponse(
            text=text,
            model=self.model_name,
            tokens_in=tokens_in,
            tokens_out=tokens_out,
            latency_ms=latency_ms,
            cost_krw=cost,
            raw=resp,
        )
