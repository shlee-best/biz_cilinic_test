"""OpenAI 클라이언트 — 크로스체크(Critic) 및 Gemini 서킷브레이커 시 백업용."""
from __future__ import annotations

import time

from loguru import logger

from ..core.config import get_settings
from .gemini_client import LLMResponse

_OPENAI_COST_PER_1K: dict[str, tuple[float, float]] = {
    "gpt-4o": (3.5, 14.0),
    "gpt-4o-mini": (0.21, 0.84),
}


def _cost_krw(model: str, i: int, o: int) -> float:
    p_in, p_out = _OPENAI_COST_PER_1K.get(model, (0.5, 2.0))
    return round(i / 1000 * p_in + o / 1000 * p_out, 2)


class OpenAIClient:
    def __init__(self, model: str | None = None):
        self.settings = get_settings()
        self.model_name = model or self.settings.openai_model_critic
        self._client = None

    def _ensure(self):
        if self._client is not None:
            return
        if not self.settings.openai_api_key:
            raise RuntimeError("OPENAI_API_KEY 가 설정되지 않았습니다.")
        from openai import OpenAI
        self._client = OpenAI(api_key=self.settings.openai_api_key)

    def generate_json(self, prompt: str, *, temperature: float = 0.2, max_tokens: int = 2048) -> LLMResponse:
        self._ensure()
        t0 = time.time()
        try:
            resp = self._client.chat.completions.create(  # type: ignore[union-attr]
                model=self.model_name,
                messages=[{"role": "user", "content": prompt}],
                temperature=temperature,
                max_tokens=max_tokens,
                response_format={"type": "json_object"},
            )
        except Exception as e:
            logger.error(f"OpenAI 호출 실패: {e}")
            raise
        latency_ms = int((time.time() - t0) * 1000)
        text = resp.choices[0].message.content or ""
        usage = resp.usage
        tokens_in = int(getattr(usage, "prompt_tokens", 0) or 0)
        tokens_out = int(getattr(usage, "completion_tokens", 0) or 0)
        return LLMResponse(
            text=text,
            model=self.model_name,
            tokens_in=tokens_in,
            tokens_out=tokens_out,
            latency_ms=latency_ms,
            cost_krw=_cost_krw(self.model_name, tokens_in, tokens_out),
            raw=resp,
        )
