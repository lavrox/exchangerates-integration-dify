"""Helpers shared by the tools."""

from __future__ import annotations

from collections.abc import Generator
from typing import Any

from dify_plugin import Tool
from dify_plugin.entities.tool import ToolInvokeMessage

from exchangerates_api import ExchangeratesError


def need(params: dict[str, Any], name: str, label: str) -> str:
    raw = params.get(name)
    value = "" if raw is None else str(raw).strip()
    if not value:
        raise ExchangeratesError(f"{label} is required.")
    return value


def reply(tool: Tool, result: dict[str, Any], text: str) -> Generator[ToolInvokeMessage, None, None]:
    """The JSON object, one variable per output_schema key (a workflow reads these), then the text."""
    yield tool.create_json_message(result)
    for name, value in result.items():
        yield tool.create_variable_message(name, value)
    yield tool.create_text_message(text)


def api_key(tool: Tool) -> object:
    return tool.runtime.credentials.get("api_key")
