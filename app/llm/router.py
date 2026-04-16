"""작업별 LLM 라우팅 + 비용 캡 + 서킷 브레이커.

에이전트는 `route(task)` 으로 클라이언트를 얻는다. 에이전트별 권장:
- diagnose: Gemini Pro
- critic: OpenAI (교차검증)
- bm: Gemini Flash
- prescribe: Gemini Flash
- coordinator_merge: Gemini Flash
"""
from __future__ import annotations

import time
from dataclasses import dataclass, field

from loguru import logger

from ..core.config import get_settings
from .gemini_client import GeminiClient
from .openai_client import OpenAIClient


@dataclass
class CircuitState:
    window_start: float = field(default_factory=time.time)
    total: int = 0
    failures: int = 0
    tripped: bool = False

    def reset_if_expired(self, window_sec: int = 300) -> None:
        if time.time() - self.window_start > window_sec:
            self.window_start = time.time()
            self.total = 0
            self.failures = 0
            self.tripped = False

    def record(self, success: bool) -> None:
        self.total += 1
        if not success:
            self.failures += 1
        if self.total >= 10 and self.failures / self.total > 0.2:
            self.tripped = True


_GEMINI_CIRCUIT = CircuitState()


def route(task: str):
    """task: 'diagnose' | 'critic' | 'bm' | 'prescribe' | 'merge'"""
    settings = get_settings()
    _GEMINI_CIRCUIT.reset_if_expired()

    if task == "critic":
        return OpenAIClient(settings.openai_model_critic)

    model = settings.gemini_model_pro if task == "diagnose" else settings.gemini_model_flash
    if _GEMINI_CIRCUIT.tripped:
        logger.warning("Gemini 서킷 브레이커 작동 — OpenAI로 폴백")
        return OpenAIClient("gpt-4o-mini")
    return GeminiClient(model)


def record_call(success: bool) -> None:
    _GEMINI_CIRCUIT.record(success)
