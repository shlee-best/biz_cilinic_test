"""에이전트 공통 로직: 프롬프트 렌더 → LLM 호출 → JSON 파싱 → Pydantic 검증 → repair 재시도."""
from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any, TypeVar

from loguru import logger
from pydantic import BaseModel, ValidationError

from ..core.prompts import render
from ..llm.gemini_client import LLMResponse
from ..llm.router import record_call, route

T = TypeVar("T", bound=BaseModel)


@dataclass
class AgentCall:
    agent: str
    response: LLMResponse
    parsed: Any
    attempts: int
    succeeded: bool


class AgentError(RuntimeError):
    pass


def _parse_json(text: str) -> dict:
    text = text.strip()
    # 코드펜스 제거
    if text.startswith("```"):
        lines = text.splitlines()
        text = "\n".join(lines[1:-1] if lines[-1].startswith("```") else lines[1:])
    return json.loads(text)


def run_agent(
    *,
    agent_name: str,
    task: str,
    prompt_template: str,
    context: dict,
    model_cls: type[T],
    max_attempts: int = 3,
    temperature: float = 0.3,
) -> AgentCall:
    """프롬프트 렌더 → LLM 호출 → JSON 파싱 → Pydantic 검증. 실패 시 repair 재시도."""
    client = route(task)
    last_err: str = ""
    response: LLMResponse | None = None

    for attempt in range(1, max_attempts + 1):
        ctx = {**context, "repair_hint": last_err if attempt > 1 else ""}
        try:
            prompt = render(prompt_template, **ctx)
        except Exception as e:
            raise AgentError(f"[{agent_name}] 프롬프트 렌더 실패: {e}") from e

        try:
            response = client.generate_json(prompt, temperature=temperature)
            record_call(success=True)
        except Exception as e:
            record_call(success=False)
            last_err = f"LLM 호출 실패: {e}"
            logger.warning(f"[{agent_name}] 시도 {attempt} 호출 실패: {e}")
            continue

        try:
            data = _parse_json(response.text)
        except Exception as e:
            last_err = f"JSON 파싱 실패: {e}. 유효 JSON 객체만 반환하라."
            logger.warning(f"[{agent_name}] 시도 {attempt} 파싱 실패: {e}")
            continue

        try:
            parsed = model_cls.model_validate(data)
        except ValidationError as e:
            last_err = f"스키마 검증 실패: {_summarize_validation(e)}"
            logger.warning(f"[{agent_name}] 시도 {attempt} 스키마 실패: {last_err[:200]}")
            continue

        return AgentCall(agent=agent_name, response=response, parsed=parsed, attempts=attempt, succeeded=True)

    raise AgentError(f"[{agent_name}] {max_attempts}회 재시도 후 실패: {last_err}")


def _summarize_validation(e: ValidationError) -> str:
    errs = e.errors()
    out = []
    for er in errs[:5]:
        loc = ".".join(str(x) for x in er.get("loc", []))
        out.append(f"{loc}: {er.get('msg')}")
    return "; ".join(out)
