from typing import Any

from dify_plugin.core.runtime import Session
from dify_plugin.entities.tool import ToolRuntime

KEY = "test-key-0123456789abcdef"


def make_tool(cls: type, key: object = KEY):
    runtime = ToolRuntime(credentials={"api_key": key}, user_id="u", session_id=None)
    return cls(runtime=runtime, session=Session.empty_session())


def run(tool: Any, params: dict[str, Any]):
    """Run a tool and return (json_object, text) from its messages."""
    out_json, out_text = None, ""
    for message in tool._invoke(params):
        if message.type.value == "json":
            out_json = message.message.json_object
        elif message.type.value == "text":
            out_text = message.message.text
    return out_json, out_text


def variables(tool: Any, params: dict[str, Any]) -> dict[str, Any]:
    """The variable messages a tool emits, by name (what a Dify workflow can read)."""
    return {
        m.message.variable_name: m.message.variable_value for m in tool._invoke(params) if m.type.value == "variable"
    }
