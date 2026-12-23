from collections.abc import Generator
from typing import Any

from dify_plugin import Tool
from dify_plugin.entities.tool import ToolInvokeMessage

from exchangerates_api import ExchangeratesError, fetch
from tools._common import api_key, reply

KEEP = ("code", "name", "type", "status", "canonical_code", "historical_available_from", "historical_available_to")
STATUSES = {"all": None, "active": "active", "retired": "retired"}


class ListCurrenciesTool(Tool):
    def _invoke(self, tool_parameters: dict[str, Any]) -> Generator[ToolInvokeMessage, None, None]:
        wanted = str(tool_parameters.get("status") or "all").strip().lower()
        if wanted not in STATUSES:
            raise ExchangeratesError("Status must be all, active or retired.")
        data = fetch("/v1/rates/assets", {"status": STATUSES[wanted]}, api_key(self))
        currencies = [{k: data[c][k] for k in KEEP if k in data[c]} for c in sorted(data)]
        names = ", ".join(c.get("code", "?") for c in currencies[:12])
        more = f" and {len(currencies) - 12} more" if len(currencies) > 12 else ""
        yield from reply(
            self,
            {"count": len(currencies), "currencies": currencies},
            f"{len(currencies)} {wanted} currencies: {names}{more}.",
        )
