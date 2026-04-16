"""agents.base 의 JSON 파싱/repair 로직 단위 테스트 (LLM 모킹)."""
from __future__ import annotations

from unittest.mock import patch

import pytest
from pydantic import BaseModel, Field

from app.agents import base as agent_base


class Toy(BaseModel):
    name: str = Field(min_length=2)
    n: int = Field(ge=0, le=10)


class _Resp:
    def __init__(self, text: str):
        self.text = text
        self.model = "mock"
        self.tokens_in = 10
        self.tokens_out = 20
        self.latency_ms = 5
        self.cost_krw = 0.1


class _FakeClient:
    def __init__(self, replies: list[str]):
        self.replies = replies
        self.idx = 0

    def generate_json(self, prompt: str, *, temperature: float = 0.3):
        r = self.replies[self.idx]
        self.idx += 1
        return _Resp(r)


def test_code_fence_stripped():
    with patch.object(agent_base, "route", return_value=_FakeClient(['```json\n{"name":"ok","n":3}\n```'])):
        # 프롬프트 템플릿 없이 문자열 반환하도록 render 도 패치
        with patch.object(agent_base, "render", return_value="irrelevant"):
            call = agent_base.run_agent(
                agent_name="toy", task="diagnose", prompt_template="x.jinja2",
                context={}, model_cls=Toy,
            )
            assert call.parsed.name == "ok"


def test_repair_loop_recovers():
    replies = [
        '{"name":"hi","n":99}',  # n 범위 초과 → 검증 실패
        '{"name":"hi","n":5}',   # 재시도 성공
    ]
    with patch.object(agent_base, "route", return_value=_FakeClient(replies)):
        with patch.object(agent_base, "render", return_value="irrelevant"):
            call = agent_base.run_agent(
                agent_name="toy", task="diagnose", prompt_template="x.jinja2",
                context={}, model_cls=Toy,
            )
            assert call.attempts == 2
            assert call.parsed.n == 5


def test_gives_up_after_max_attempts():
    replies = ["bad json"] * 3
    with patch.object(agent_base, "route", return_value=_FakeClient(replies)):
        with patch.object(agent_base, "render", return_value="irrelevant"):
            with pytest.raises(agent_base.AgentError):
                agent_base.run_agent(
                    agent_name="toy", task="diagnose", prompt_template="x.jinja2",
                    context={}, model_cls=Toy, max_attempts=3,
                )
