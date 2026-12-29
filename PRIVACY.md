# Privacy

This plugin keeps no data of its own. It does not log, store or send anything anywhere except to the exchangerates.dev API at `https://api.exchangerates.dev`.

## What leaves your Dify workspace

Each time a tool runs, and once when you save the API key, the plugin sends an HTTPS request to `api.exchangerates.dev` (repeated up to twice if the API answers with a server error). The request contains:

- **Your exchangerates.dev API key**, in the `X-API-Key` header. Dify stores the key as a secret credential; the plugin never writes it to a log, an error message or a tool result.
- **The values the tool needs**: currency codes, an amount (for a conversion), and a date (for historical rates). These are whatever you or the model put in the tool's inputs, so do not put personal information in them.

This data is used only to authenticate the request and return the rates. Like any web request, it also reaches exchangerates.dev with the IP address of the server that runs Dify.

## Where it goes

The API is run by Lavrox. Its privacy policy is at https://lavrox.com/legal/privacy-policy.

The plugin sends nothing to any other service and contains no analytics or tracking.

## What it does not collect

No names, email addresses, phone numbers, device identifiers, location, messages or files. The plugin reads none of your Dify conversations or data; it only sees the inputs of the tool call.

## Questions

Open an issue at https://github.com/lavrox/exchangerates-integration-dify/issues.
