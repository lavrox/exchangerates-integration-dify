# exchangerates.dev for Dify

A [Dify](https://dify.ai) tool plugin for [exchangerates.dev](https://exchangerates.dev), a currency exchange rates API. It gives workflows, chatflows and agents four tools: latest rates, historical rates, currency conversion and the list of supported currencies.

This is a third-party plugin from Lavrox, which runs exchangerates.dev. It is not made or endorsed by Dify.

## Tools

| Tool | What it does |
|---|---|
| **Get Latest Rates** | The latest rates of a base currency, for the currencies you list or for all active ones. |
| **Get Historical Rates** | The rates of a base currency on a past day. Rate history starts in 1980 for many currencies. |
| **Convert Currency** | Converts an amount at the latest rate, or at the rate of a past day. |
| **List Currencies** | The currencies the API knows: code, name, status (active or retired) and the dates their history covers. |

Every tool returns a JSON object (use it in later nodes) and a one-line text.

## Set up

1. Create a free API key at [exchangerates.dev](https://exchangerates.dev).
2. In Dify, open **Plugins** and look for **exchangerates.dev** in the Marketplace. If you can't find it, Dify hasn't listed it yet.
3. Install it, then open **Authorize** and paste the key. Saving makes one rate lookup to check the key.
4. Add a tool node, or give the tools to an agent.

The key is sent in the `X-API-Key` header, never in a URL.

## Things to know

- **The latest rate is a daily reference value**, stamped at 00:00 UTC (`as_of` is the day, not a time of day). Calling it more than about once an hour gains nothing.
- **Weekends and holidays.** A rate for a day with no market data comes from the nearest earlier day. The reply says which currencies this applies to, in `fallback_dates`.
- **Fill in `symbols`.** Without it, Get Latest Rates returns every active currency (about 160), which is a long reply for a model to read.
- **Requests.** Every successful call counts as one request against your plan, however much data it returns. Errors never count. The pricing page on [exchangerates.dev](https://exchangerates.dev) lists what each plan includes.
- **Errors.** A failed call shows the API's error code and message, for example `exchangerates.dev HTTP 400 invalid_asset: ...`. The plugin retries HTTP 5xx and network errors twice. It does not retry a spent daily quota. A burst-limit reply (429) is shown with a note to wait a minute; it is not retried inside the tool, so a workflow can retry the node.
- **Network.** The plugin calls only `https://api.exchangerates.dev` and follows no redirects. See [PRIVACY.md](https://github.com/lavrox/exchangerates-integration-dify/blob/main/PRIVACY.md).

## Develop

```bash
python -m venv .venv && . .venv/bin/activate
pip install -r requirements-dev.txt
pytest
```

Packaging and the Marketplace checks use the [Dify plugin CLI](https://github.com/langgenius/dify-plugin-daemon) (`dify plugin package .`) and the [marketplace toolkit](https://github.com/langgenius/dify-marketplace-toolkit) validator.

Source: https://github.com/lavrox/exchangerates-integration-dify. MIT licence.
