"""Small client for the exchangerates.dev API, used by the provider and the tools."""

from __future__ import annotations

import time
from decimal import Decimal, InvalidOperation
from typing import Any
from urllib.parse import quote

import requests

BASE_URL = "https://api.exchangerates.dev"
TIMEOUT_SECONDS = 20
# The API's default is 6 places, or 6 significant digits for a rate below 0.001. 12 places keeps more of a
# small rate, such as JPY to KWD (0.001920 by default, 0.001919679856 with 12).
DECIMAL_PLACES = 12
_RETRIES = 2  # for 5xx and network errors: waits of 1 s and 2 s


class ExchangeratesError(Exception):
    """A call to exchangerates.dev failed. The message is safe to show to users: it never holds the key."""

    def __init__(self, message: str, status: int | None = None, code: str | None = None) -> None:
        super().__init__(message)
        self.status = status
        self.code = code


def seg(value: object) -> str:
    """One URL path segment. Empty, ``.`` and ``..`` are refused, so a value cannot change the path."""
    text = str(value).strip()
    if text in ("", ".", ".."):
        raise ExchangeratesError(f"{text!r} is not a valid currency code, date or amount.")
    return quote(text, safe="")


def code(value: object) -> str:
    return seg(str(value).strip().upper())


def symbols_text(value: object) -> str | None:
    """Turn ``"eur, gbp"`` into ``"EUR,GBP"``; empty or missing stays ``None`` (meaning every currency)."""
    if value is None:
        return None
    codes = [part.strip().upper() for part in str(value).replace(";", ",").split(",") if part.strip()]
    return ",".join(codes) or None


def amount_text(amount: object) -> str:
    """Write an amount for the URL without exponent notation: 1234567.5 stays ``1234567.5``."""
    try:
        raw = str(amount).strip()
        number = Decimal(raw)
        # A huge exponent such as 1e999999999 or 1e-999999999 would make format() build a gigabyte string.
        if len(raw) > 40 or not number.is_finite() or abs(number.adjusted()) > 30:
            raise InvalidOperation
        text = format(number, "f")
    except InvalidOperation:
        raise ExchangeratesError(f"{amount!r} is not an amount of money.") from None
    return text.rstrip("0").rstrip(".") if "." in text else text


def clean_key(api_key: object) -> str:
    key = str(api_key or "").strip()
    if not key:
        raise ExchangeratesError("Add your exchangerates.dev API key in the plugin's credentials.")
    if not key.isascii() or not key.isprintable() or " " in key:
        raise ExchangeratesError("The API key has spaces, line breaks or stray characters. Paste it again.")
    return key


def fetch(path: str, params: dict[str, Any] | None, api_key: object) -> dict[str, Any]:
    """GET one endpoint and return the ``data`` object. The key goes in the ``X-API-Key`` header."""
    headers = {"X-API-Key": clean_key(api_key), "Accept": "application/json"}
    query = {k: v for k, v in (params or {}).items() if v not in (None, "")}
    failures = 0
    while True:
        try:
            # No redirects: one would send the key to another host.
            response = requests.get(
                f"{BASE_URL}{path}", params=query, headers=headers, timeout=TIMEOUT_SECONDS, allow_redirects=False
            )
        except requests.RequestException as exc:
            if failures >= _RETRIES:
                raise ExchangeratesError(f"Could not reach exchangerates.dev ({type(exc).__name__}).") from None
            time.sleep(2.0**failures)
            failures += 1
            continue
        if response.status_code >= 500 and failures < _RETRIES:
            time.sleep(2.0**failures)
            failures += 1
            continue
        return _unwrap(response)


def _unwrap(response: requests.Response) -> dict[str, Any]:
    try:
        body = response.json()
    except ValueError:
        body = None
    if not isinstance(body, dict):
        raise ExchangeratesError(f"exchangerates.dev returned HTTP {response.status_code} with an unreadable reply.")
    if response.ok and body.get("success") is True and isinstance(body.get("data"), dict):
        return body["data"]
    raw = body.get("error")
    error: dict[str, Any] = raw if isinstance(raw, dict) else {}
    message = str(error.get("message") or "no message in the reply")
    err_code = str(error.get("code") or "error")
    if response.status_code == 429 and "daily" not in message.lower():
        message += " Wait a minute and run it again."
    raise ExchangeratesError(
        f"exchangerates.dev HTTP {response.status_code} {err_code}: {message}", response.status_code, err_code
    )
