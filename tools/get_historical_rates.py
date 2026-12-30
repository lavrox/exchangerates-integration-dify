from collections.abc import Generator
from typing import Any

from dify_plugin import Tool
from dify_plugin.entities.tool import ToolInvokeMessage

from exchangerates_api import DECIMAL_PLACES, code, fetch, seg, symbols_text
from tools._common import api_key, need, reply


class GetHistoricalRatesTool(Tool):
    def _invoke(self, tool_parameters: dict[str, Any]) -> Generator[ToolInvokeMessage, None, None]:
        base = code(need(tool_parameters, "base_currency", "Base currency"))
        day = need(tool_parameters, "date", "Date")
        data = fetch(
            f"/v1/rates/historical/{base}/{seg(day)}",
            {"symbols": symbols_text(tool_parameters.get("symbols")), "decimal_places": DECIMAL_PLACES},
            api_key(self),
        )
        rates = data.get("rates", {})
        result = {
            "base": data.get("base", base),
            "requested_date": data.get("requested_date", day),
            "as_of": data.get("as_of", ""),
            "rates": rates,
            "fallback_dates": data.get("fallback_dates", {}),
        }
        shown = ", ".join(f"{k} {v}" for k, v in list(rates.items())[:8])
        more = f" and {len(rates) - 8} more" if len(rates) > 8 else ""
        note = " Some rates are from an earlier day (see fallback_dates)." if result["fallback_dates"] else ""
        yield from reply(
            self, result, f"On {result['requested_date']}, 1 {result['base']} bought: {shown}{more}.{note}"
        )
