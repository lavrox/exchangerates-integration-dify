from typing import Any

from dify_plugin import ToolProvider
from dify_plugin.errors.tool import ToolProviderCredentialValidationError

from exchangerates_api import ExchangeratesError, fetch


class ExchangeratesDevProvider(ToolProvider):
    def _validate_credentials(self, credentials: dict[str, Any]) -> None:
        try:
            # One rate lookup: it fails with a typed error when the key is wrong.
            fetch("/v1/rates/USD/EUR", None, credentials.get("api_key"))
        except ExchangeratesError as exc:
            if exc.status == 401:
                raise ToolProviderCredentialValidationError(
                    "exchangerates.dev did not accept this API key. Check the key in your account."
                ) from None
            raise ToolProviderCredentialValidationError(str(exc)) from None
