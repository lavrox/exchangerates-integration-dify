import pytest
import requests

import exchangerates_api as api
from exchangerates_api import ExchangeratesError

OK = {"success": True, "data": {"base": "USD", "rates": {"EUR": 0.9}}}


class Resp:
    def __init__(self, status=200, body=None, text=None):
        self.status_code = status
        self.ok = status < 400
        self._body = body
        self._text = text

    def json(self):
        if self._body is None:
            raise ValueError("no json")
        return self._body


@pytest.fixture(autouse=True)
def no_sleep(monkeypatch):
    monkeypatch.setattr(api.time, "sleep", lambda s: None)


def test_sends_key_only_in_header(monkeypatch):
    seen = {}

    def fake(url, params=None, headers=None, timeout=None, allow_redirects=None):
        seen.update(url=url, params=params, headers=headers, allow_redirects=allow_redirects)
        return Resp(200, OK)

    monkeypatch.setattr(api.requests, "get", fake)
    assert api.fetch("/v1/rates/latest/USD", {"symbols": "EUR", "x": None, "y": ""}, "  abc123  ")["base"] == "USD"
    assert seen["headers"]["X-API-Key"] == "abc123"
    assert "abc123" not in seen["url"] and "abc123" not in str(seen["params"])
    assert seen["params"] == {"symbols": "EUR"}
    assert seen["allow_redirects"] is False


def test_error_body_is_turned_into_message(monkeypatch):
    body = {
        "success": False,
        "error": {"code": "invalid_asset", "message": "The requested currency asset ZZZ is not supported."},
    }
    monkeypatch.setattr(api.requests, "get", lambda *a, **k: Resp(400, body))
    with pytest.raises(ExchangeratesError) as e:
        api.fetch("/v1/rates/latest/ZZZ", None, "k")
    assert "HTTP 400 invalid_asset" in str(e.value) and e.value.status == 400


def test_429_burst_says_wait_but_daily_does_not(monkeypatch):
    burst = {"success": False, "error": {"code": "rate_limit_exceeded", "message": "Burst rate limit exceeded."}}
    daily = {"success": False, "error": {"code": "rate_limit_exceeded", "message": "Daily request quota exceeded."}}
    monkeypatch.setattr(api.requests, "get", lambda *a, **k: Resp(429, burst))
    with pytest.raises(ExchangeratesError, match="Wait a minute"):
        api.fetch("/x", None, "k")
    monkeypatch.setattr(api.requests, "get", lambda *a, **k: Resp(429, daily))
    with pytest.raises(ExchangeratesError) as e:
        api.fetch("/x", None, "k")
    assert "Wait a minute" not in str(e.value)


def test_5xx_retried_twice_then_succeeds(monkeypatch):
    replies = [Resp(503, {"success": False}), Resp(502, {"success": False}), Resp(200, OK)]
    calls = []
    monkeypatch.setattr(api.requests, "get", lambda *a, **k: calls.append(1) or replies[len(calls) - 1])
    assert api.fetch("/x", None, "k")["base"] == "USD"
    assert len(calls) == 3


def test_5xx_gives_up_after_three_calls(monkeypatch):
    calls = []
    monkeypatch.setattr(api.requests, "get", lambda *a, **k: calls.append(1) or Resp(500, {"success": False}))
    with pytest.raises(ExchangeratesError, match="HTTP 500"):
        api.fetch("/x", None, "k")
    assert len(calls) == 3


def test_network_error_message_has_no_key(monkeypatch):
    def boom(*a, **k):
        raise requests.ConnectionError("connection refused for key=SECRETKEY123")

    monkeypatch.setattr(api.requests, "get", boom)
    with pytest.raises(ExchangeratesError) as e:
        api.fetch("/x", None, "SECRETKEY123")
    assert "SECRETKEY123" not in str(e.value) and "ConnectionError" in str(e.value)


def test_4xx_not_retried(monkeypatch):
    calls = []
    monkeypatch.setattr(
        api.requests,
        "get",
        lambda *a, **k: (
            calls.append(1) or Resp(401, {"success": False, "error": {"code": "invalid_api_key", "message": "bad"}})
        ),
    )
    with pytest.raises(ExchangeratesError):
        api.fetch("/x", None, "k")
    assert len(calls) == 1


def test_unreadable_reply(monkeypatch):
    monkeypatch.setattr(api.requests, "get", lambda *a, **k: Resp(200, None))
    with pytest.raises(ExchangeratesError, match="unreadable"):
        api.fetch("/x", None, "k")


@pytest.mark.parametrize("key", ["", None, "   ", "a b", "ab\ncd", "kéy"])
def test_bad_keys_refused_before_any_call(monkeypatch, key):
    monkeypatch.setattr(api.requests, "get", lambda *a, **k: pytest.fail("must not call"))
    with pytest.raises(ExchangeratesError) as e:
        api.fetch("/x", None, key)
    if key and key.strip():
        assert key.strip() not in str(e.value)  # the key text is never echoed


@pytest.mark.parametrize("value", ["", ".", "..", "  "])
def test_seg_refuses_empty_and_dots(value):
    with pytest.raises(ExchangeratesError):
        api.seg(value)


def test_seg_encodes_slashes():
    assert api.seg("a/b?c") == "a%2Fb%3Fc"


def test_symbols_text():
    assert api.symbols_text("eur, gbp;jpy,") == "EUR,GBP,JPY"
    assert api.symbols_text("") is None and api.symbols_text(None) is None and api.symbols_text(" , ") is None


@pytest.mark.parametrize(
    "given,expected",
    [
        (100, "100"),
        (1234567.5, "1234567.5"),
        ("0.10", "0.1"),
        (1e21, "1000000000000000000000"),
        ("12.0", "12"),
        (0, "0"),
    ],
)
def test_amount_text(given, expected):
    assert api.amount_text(given) == expected


@pytest.mark.parametrize("bad", ["abc", "nan", "inf", "1e999999999", "1e-999999999", "1e-5000000", "", None])
def test_amount_text_refuses(bad):
    with pytest.raises(ExchangeratesError):
        api.amount_text(bad)


def test_redirect_reply_is_an_error_not_followed(monkeypatch):
    seen = {}

    def fake(url, **kwargs):
        seen.update(kwargs)
        return Resp(302, None)

    monkeypatch.setattr(api.requests, "get", fake)
    with pytest.raises(ExchangeratesError, match="HTTP 302"):
        api.fetch("/x", None, "k")
    assert seen["allow_redirects"] is False


def test_html_error_page_is_unreadable_not_a_crash(monkeypatch):
    monkeypatch.setattr(api.requests, "get", lambda *a, **k: Resp(401, None))
    with pytest.raises(ExchangeratesError, match="HTTP 401 with an unreadable reply"):
        api.fetch("/x", None, "k")
