from __future__ import annotations

import json
import logging
import os
from typing import Any, Type, TypeVar

from anthropic import Anthropic
from pydantic import BaseModel, ValidationError

logger = logging.getLogger(__name__)

T = TypeVar("T", bound=BaseModel)


MODEL_OPUS = os.getenv("PATENT_AGENT_MODEL_OPUS", "claude-opus-4-7")
MODEL_SONNET = os.getenv("PATENT_AGENT_MODEL_SONNET", "claude-sonnet-4-6")
MODEL_HAIKU = os.getenv("PATENT_AGENT_MODEL_HAIKU", "claude-haiku-4-5-20251001")


class BaseAgent:
    """공통 LLM 호출 로직 + Prompt Caching."""

    name: str = "BaseAgent"
    model: str = MODEL_SONNET
    system_prompt: str = ""
    max_tokens: int = 4096

    def __init__(self, client: Anthropic | None = None) -> None:
        self.client = client or Anthropic()

    def _system_blocks(self, extra: list[dict[str, Any]] | None = None) -> list[dict[str, Any]]:
        """시스템 프롬프트를 cache_control 가능한 블록으로 변환."""
        blocks: list[dict[str, Any]] = []
        if self.system_prompt:
            blocks.append(
                {
                    "type": "text",
                    "text": self.system_prompt,
                    "cache_control": {"type": "ephemeral"},
                }
            )
        if extra:
            blocks.extend(extra)
        return blocks

    def call(
        self,
        user_message: str,
        *,
        tools: list[dict[str, Any]] | None = None,
        extra_system: list[dict[str, Any]] | None = None,
        max_tokens: int | None = None,
    ) -> Any:
        """단일 호출 (도구 없이도, 도구와 함께도 사용)."""
        kwargs: dict[str, Any] = {
            "model": self.model,
            "max_tokens": max_tokens or self.max_tokens,
            "system": self._system_blocks(extra_system),
            "messages": [{"role": "user", "content": user_message}],
        }
        if tools:
            kwargs["tools"] = tools
        logger.info("[%s] calling model=%s", self.name, self.model)
        return self.client.messages.create(**kwargs)

    def call_structured(
        self,
        user_message: str,
        schema: Type[T],
        *,
        extra_system: list[dict[str, Any]] | None = None,
        max_tokens: int | None = None,
    ) -> T:
        """구조화 출력: Pydantic 스키마를 tool_use 로 강제."""
        tool = self._schema_to_tool(schema)
        response = self.call(
            user_message,
            tools=[tool],
            extra_system=extra_system,
            max_tokens=max_tokens,
        )
        for block in response.content:
            if block.type == "tool_use" and block.name == tool["name"]:
                try:
                    return schema.model_validate(block.input)
                except ValidationError as e:
                    raise ValueError(
                        f"[{self.name}] structured output validation failed: {e}"
                    ) from e
        # tool_use 가 없으면 마지막 텍스트 블록을 JSON 파싱 시도
        text = self._extract_text(response)
        try:
            data = json.loads(text)
            return schema.model_validate(data)
        except (json.JSONDecodeError, ValidationError) as e:
            raise ValueError(
                f"[{self.name}] failed to parse structured output: {e}\nraw: {text[:500]}"
            ) from e

    @staticmethod
    def _schema_to_tool(schema: Type[BaseModel]) -> dict[str, Any]:
        json_schema = schema.model_json_schema()
        # Anthropic tools API 호환
        return {
            "name": f"return_{schema.__name__.lower()}",
            "description": schema.__doc__ or f"Return a {schema.__name__} object.",
            "input_schema": json_schema,
        }

    @staticmethod
    def _extract_text(response: Any) -> str:
        parts: list[str] = []
        for block in response.content:
            if getattr(block, "type", None) == "text":
                parts.append(block.text)
        return "\n".join(parts).strip()
