from collections.abc import Generator
from typing import Any

from dify_plugin import Tool
from dify_plugin.entities.tool import ToolInvokeMessage

from exchangerates_api import DECIMAL_PLACES, amount_text, code, fetch, seg
from tools._common import api_key, need, reply


class ConvertCurrencyTool(Tool):
    def _invoke(self, tool_parameters: dict[str, Any]) -> Generator[ToolInvokeMessage, None, None]:
        source = code(need(tool_parameters, "from_currency", "From currency"))
        target = code(need(tool_parameters, "to_currency", "To currency"))
        amount = amount_text(need(tool_parameters, "amount", "Amount"))
        day = str(tool_parameters.get("date") or "").strip()
        data = fetch(
            f"/v1/convert/{source}/{target}/{seg(amount)}",
            {"date": day or None, "decimal_places": DECIMAL_PLACES},
            api_key(self),
        )
        result = {
            "from": data.get("from", source),
            "to": data.get("to", target),
            "amount": data.get("amount", amount),
            "rate": data.get("rate"),
            "result": data.get("result"),
            "as_of": data.get("as_of", ""),
            "fallback_dates": data.get("fallback_dates", {}),
        }
        when = f"on {day}" if day else "at the latest rate"
        note = " One of the rates is from an earlier day (see fallback_dates)." if result["fallback_dates"] else ""
        yield from reply(
            self,
            result,
            f"{result['amount']} {result['from']} = {result['result']} {result['to']} {when} "
            f"(rate {result['rate']}, as of {result['as_of']}).{note}",
        )
