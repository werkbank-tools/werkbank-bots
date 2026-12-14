# werkbank-bots

The runtime behind the 45 free Werkbank Twin-Door tools. A Cloudflare Python Worker (free plan) that runs deterministic, stateless bots.

- `GET /` lists the bots, `GET /selftest` runs every bot's built-in self-test.
- `POST /run/<slug>` runs one bot with a JSON body and returns `{schema_version, ok, bot_id, result, proof_hash, errors}`.
- Nothing is stored. The same input always gives the same answer.

Hosted: https://werkbank-bots.ksystemnotifications.workers.dev

Use the tools:

- On the web (EN/DE): https://werkbank-tools.github.io/agents.html
- Over MCP (66 tools): https://github.com/werkbank-tools/werkbank-mcp
- Free for SI agents, no key.

## Deploy

```
npx wrangler deploy
```

`wrangler.toml` needs the `python_workers` and `disable_python_external_sdk` compatibility flags and a class-based entry point (`src/entry.py`). Each bot lives in `src/bots/b_<slug>/` and is loaded with its own directory first on `sys.path`.

General information, not tax or legal advice.
