import pytest

from exchangerates_api import ExchangeratesError
from provider.exchangerates_dev import ExchangeratesDevProvider
from tests.helpers import KEY, make_tool, run, variables
from tools.convert_currency import ConvertCurrencyTool
from tools.get_historical_rates import GetHistoricalRatesTool
from tools.get_latest_rates import GetLatestRatesTool
from tools.list_currencies import ListCurrenciesTool


@pytest.fixture
def calls(monkeypatch):
    log = []
    reply = {}

    def fake(path, params, api_key):
        log.append((path, params, api_key))
        return reply["data"]

    for mod in (
        "tools.get_latest_rates",
        "tools.get_historical_rates",
        "tools.convert_currency",
        "tools.list_currencies",
        "provider.exchangerates_dev",
    ):
        monkeypatch.setattr(f"{mod}.fetch", fake, raising=True)
    return log, reply


def test_latest(calls):
    log, reply = calls
    reply["data"] = {"base": "USD", "as_of": "2026-12-23T00:00:00Z", "rates": {"EUR": 0.93, "GBP": 0.79}}
    data, text = run(make_tool(GetLatestRatesTool), {"base_currency": " usd ", "symbols": "eur, gbp"})
    assert log == [("/v1/rates/latest/USD", {"symbols": "EUR,GBP", "decimal_places": 12}, KEY)]
    assert data["rates"] == {"EUR": 0.93, "GBP": 0.79} and data["fallback_dates"] == {}
    assert "1 USD buys: EUR 0.93, GBP 0.79" in text


def test_latest_without_symbols_and_many_rates(calls):
    log, reply = calls
    reply["data"] = {"base": "USD", "as_of": "x", "rates": {f"C{i:02d}": 1 for i in range(20)}}
    _, text = run(make_tool(GetLatestRatesTool), {"base_currency": "USD"})
    assert log[0][1] == {"symbols": None, "decimal_places": 12} and "and 12 more" in text


def test_latest_needs_base(calls):
    with pytest.raises(ExchangeratesError, match="Base currency is required"):
        run(make_tool(GetLatestRatesTool), {"base_currency": " "})


def test_historical_weekend_fallback_is_reported(calls):
    log, reply = calls
    reply["data"] = {
        "base": "USD",
        "requested_date": "2026-12-20",
        "as_of": "2026-12-20T00:00:00Z",
        "rates": {"EUR": 0.92},
        "fallback_dates": {"EUR": "2026-12-19"},
    }
    data, text = run(
        make_tool(GetHistoricalRatesTool), {"base_currency": "usd", "date": "2026-12-20", "symbols": "eur"}
    )
    assert log[0][0] == "/v1/rates/historical/USD/2026-12-20" and log[0][1]["decimal_places"] == 12
    assert data["fallback_dates"] == {"EUR": "2026-12-19"} and "earlier day" in text


def test_historical_date_cannot_change_the_path(calls):
    with pytest.raises(ExchangeratesError):
        run(make_tool(GetHistoricalRatesTool), {"base_currency": "USD", "date": ".."})
    log, reply = calls
    reply["data"] = {"rates": {}}
    run(make_tool(GetHistoricalRatesTool), {"base_currency": "USD", "date": "2026/12/01"})
    assert log[0][0] == "/v1/rates/historical/USD/2026%2F12%2F01"


def test_convert_latest(calls):
    log, reply = calls
    reply["data"] = {
        "from": "EUR",
        "to": "JPY",
        "amount": 250,
        "rate": 165.2,
        "result": 41300.0,
        "as_of": "2026-12-23T00:00:00Z",
    }
    data, text = run(make_tool(ConvertCurrencyTool), {"amount": 250, "from_currency": "eur", "to_currency": "jpy"})
    assert log == [("/v1/convert/EUR/JPY/250", {"date": None, "decimal_places": 12}, KEY)]
    assert data["result"] == 41300.0 and "250 EUR = 41300.0 JPY at the latest rate" in text


def test_convert_with_date_and_big_amount(calls):
    log, reply = calls
    reply["data"] = {
        "from": "USD",
        "to": "EUR",
        "amount": 1e9,
        "rate": 0.9,
        "result": 9e8,
        "as_of": "x",
        "fallback_dates": {"from": "2026-12-19"},
    }
    data, text = run(
        make_tool(ConvertCurrencyTool),
        {"amount": 1e9, "from_currency": "USD", "to_currency": "EUR", "date": "2026-12-20"},
    )
    assert log[0][0] == "/v1/convert/USD/EUR/1000000000" and log[0][1] == {"date": "2026-12-20", "decimal_places": 12}
    assert data["fallback_dates"] == {"from": "2026-12-19"} and "on 2026-12-20" in text


@pytest.mark.parametrize("amount", ["abc", "nan", "-"])
def test_convert_bad_amount(calls, amount):
    with pytest.raises(ExchangeratesError):
        run(make_tool(ConvertCurrencyTool), {"amount": amount, "from_currency": "USD", "to_currency": "EUR"})


def test_convert_zero_amount_is_allowed_in_the_path(calls):
    log, reply = calls
    reply["data"] = {"result": 0}
    run(make_tool(ConvertCurrencyTool), {"amount": "0", "from_currency": "USD", "to_currency": "EUR"})
    assert log[0][0] == "/v1/convert/USD/EUR/0"


def test_list_currencies_sorted_and_status(calls):
    log, reply = calls
    reply["data"] = {
        "EUR": {"code": "EUR", "name": "Euro", "status": "active"},
        "AUD": {"code": "AUD", "name": "Australian Dollar", "status": "active"},
    }
    data, text = run(make_tool(ListCurrenciesTool), {"status": "active"})
    assert log == [("/v1/rates/assets", {"status": "active"}, KEY)]
    assert [c["code"] for c in data["currencies"]] == ["AUD", "EUR"] and data["count"] == 2
    assert set(data["currencies"][0]) == {"code", "name", "status"}
    assert text.startswith("2 active currencies: AUD, EUR")


def test_list_currencies_default_all_sends_no_status(calls):
    log, reply = calls
    reply["data"] = {}
    run(make_tool(ListCurrenciesTool), {})
    assert log[0][1] == {"status": None}


def test_list_currencies_bad_status(calls):
    with pytest.raises(ExchangeratesError, match="all, active or retired"):
        run(make_tool(ListCurrenciesTool), {"status": "dead"})


def test_provider_accepts_good_key(calls):
    log, reply = calls
    reply["data"] = {}
    ExchangeratesDevProvider()._validate_credentials({"api_key": KEY})
    assert log[0][0] == "/v1/rates/USD/EUR"


def test_list_currencies_keeps_only_documented_fields(calls):
    log, reply = calls
    reply["data"] = {"EUR": {"code": "EUR", "name": "Euro", "status": "active", "type": "fiat", "internal_note": "x"}}
    data, _ = run(make_tool(ListCurrenciesTool), {})
    assert data["currencies"] == [{"code": "EUR", "name": "Euro", "type": "fiat", "status": "active"}]


def test_zero_number_is_not_treated_as_missing(calls):
    log, reply = calls
    reply["data"] = {"result": 0}
    run(make_tool(ConvertCurrencyTool), {"amount": 0, "from_currency": "USD", "to_currency": "EUR"})
    assert log[0][0] == "/v1/convert/USD/EUR/0"


def test_convert_note_when_a_rate_is_from_an_earlier_day(calls):
    log, reply = calls
    reply["data"] = {
        "from": "USD",
        "to": "EUR",
        "amount": 1,
        "rate": 0.9,
        "result": 0.9,
        "as_of": "x",
        "fallback_dates": {"to": "2026-12-18"},
    }
    _, text = run(make_tool(ConvertCurrencyTool), {"amount": 1, "from_currency": "USD", "to_currency": "EUR"})
    assert "earlier day" in text


def test_provider_does_not_call_403_a_bad_key(monkeypatch):
    from dify_plugin.errors.tool import ToolProviderCredentialValidationError

    def entitlement(path, params, api_key):
        raise ExchangeratesError("exchangerates.dev HTTP 403 missing_entitlement: no", 403, "missing_entitlement")

    monkeypatch.setattr("provider.exchangerates_dev.fetch", entitlement)
    with pytest.raises(ToolProviderCredentialValidationError, match="missing_entitlement"):
        ExchangeratesDevProvider()._validate_credentials({"api_key": KEY})


def test_provider_rejects_bad_key(monkeypatch):
    from dify_plugin.errors.tool import ToolProviderCredentialValidationError

    def refuse(path, params, api_key):
        raise ExchangeratesError("exchangerates.dev HTTP 401 invalid_api_key: bad", 401, "invalid_api_key")

    monkeypatch.setattr("provider.exchangerates_dev.fetch", refuse)
    with pytest.raises(ToolProviderCredentialValidationError, match="did not accept"):
        ExchangeratesDevProvider()._validate_credentials({"api_key": "nope"})


def test_provider_shows_other_errors(monkeypatch):
    from dify_plugin.errors.tool import ToolProviderCredentialValidationError

    def down(path, params, api_key):
        raise ExchangeratesError("Could not reach exchangerates.dev (ConnectionError).")

    monkeypatch.setattr("provider.exchangerates_dev.fetch", down)
    with pytest.raises(ToolProviderCredentialValidationError, match="Could not reach"):
        ExchangeratesDevProvider()._validate_credentials({"api_key": KEY})


SAMPLES = {
    "get_latest_rates": (
        GetLatestRatesTool,
        {"base_currency": "USD"},
        {"base": "USD", "as_of": "x", "rates": {"EUR": 1}},
    ),
    "get_historical_rates": (
        GetHistoricalRatesTool,
        {"base_currency": "USD", "date": "2026-12-18"},
        {"base": "USD", "requested_date": "2026-12-18", "as_of": "x", "rates": {"EUR": 1}},
    ),
    "convert_currency": (
        ConvertCurrencyTool,
        {"amount": 1, "from_currency": "USD", "to_currency": "EUR"},
        {"from": "USD", "to": "EUR", "amount": 1, "rate": 0.9, "result": 0.9, "as_of": "x"},
    ),
    "list_currencies": (ListCurrenciesTool, {}, {"EUR": {"code": "EUR", "name": "Euro", "status": "active"}}),
}


@pytest.mark.parametrize("name", sorted(SAMPLES))
def test_variables_match_the_yaml_output_schema(calls, name):
    """Dify gives a workflow None for any output_schema key the tool does not emit as a variable."""
    from pathlib import Path

    import yaml

    cls, params, data = SAMPLES[name]
    calls[1]["data"] = data
    declared = set(
        yaml.safe_load((Path(__file__).resolve().parents[1] / "tools" / f"{name}.yaml").read_text())["output_schema"][
            "properties"
        ]
    )
    assert set(variables(make_tool(cls), params)) == declared
