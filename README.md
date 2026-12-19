<p align="center">
  <img src="assets/icon.png" alt="DittoMock Logo" width="140" />
</p>

<h1 align="center">DittoMock CLI & AI Agent Skill</h1>

<p align="center">
  <strong>Zero-dependency OpenAPI/Swagger parser, contract validator, and mock generator</strong>
</p>

<p align="center">
  <a href="README.md">🇺🇸 English</a> • <a href="README.es.md">🇪🇸 Español</a>
</p>

Lightweight, zero-dependency version (Python 3.10+ standard library only) of the **DittoMock** engine. It parses OpenAPI 3.x / Swagger 2.0 specifications, validates JSON payloads against **key → type** contracts (`?` for optional fields), generates realistic mocks (including HS256 JWTs), and spins up a temporary local HTTP server.

> 💡 **Looking for the desktop app with web dashboard, SQLite, and `pystray`?**  
> Check out the full version at [DittoMock Desktop](https://github.com/msferraresi/ditto_mock).

---

## ✨ Features

* **Zero external dependencies:** Runs solely on the Python 3.10+ standard library.
* **OpenAPI 3.x & Swagger 2.0 Parser:** Converts URLs or local JSON files into clean contracts (`body_schema`).
* **Key → Type Schema Validation:** Uses the `?` suffix to mark optional fields.
  * **Supported types:** `string`, `integer`, `int`, `long`, `number`, `float`, `double`, `boolean`, `date`, `datetime`, `uuid`, `jwt`, `token`.
* **Realistic Mock Generation:** Includes 3-part HS256 JWT tokens, UUID v4, ISO dates, and input value *echo*.
* **Local HTTP Server (`serve`):** Spins up an ephemeral mock server on the port of your choice using `ThreadingHTTPServer` with header-based scenario overrides (`X-Ditto-Scenario: <status_code>`).

---

## 📂 Project Structure

```text
ditto_mock_cli/
├── SKILL.md                  # Instructions for AI agents (Capafy, Cursor, Claude, etc.)
├── README.md                 # Documentation (English)
├── README.es.md              # Documentation (Spanish)
├── .gitignore                # Ignores caches and test *.json files
├── scripts/
│   ├── dittomock_cli.py      # Main CLI (parse-spec, validate-payload, generate-mock, serve)
│   └── requirements.txt      # Zero external dependencies
└── src/
    ├── __init__.py
    ├── importer.py           # OpenAPI 3.x / Swagger 2.0 parser (no SQLAlchemy)
    ├── matcher.py            # Recursive body_schema validator (no SQLAlchemy)
    └── dispatcher.py         # Dynamic response and JWT generator (no FastAPI)
```

---

## 🚀 Main Commands

### 1. Parse OpenAPI / Swagger
From a URL:
```bash
python scripts/dittomock_cli.py parse-spec --url "https://petstore.swagger.io/v2/swagger.json" --output contracts.json
```

Or from a local file:
```bash
python scripts/dittomock_cli.py parse-spec --input swagger.json --output contracts.json
```

### 2. Validate a JSON payload
Returns `{"valid": true, "error": null}` (exit code `0`) or `{"valid": false, "error": "..."}` (exit code `1`).
```bash
python scripts/dittomock_cli.py validate-payload \
  --schema '{"id":"long","email":"string","phone":"string?"}' \
  --payload '{"id":42,"email":"user@example.com"}'
```

### 3. Generate a mock response (with JWT and echo)
```bash
python scripts/dittomock_cli.py generate-mock \
  --schema '{"access_token":"jwt","user_id":"uuid","usuario":"string","fecha":"date"}' \
  --incoming '{"usuario":"jdoe"}'
```

### 4. Start a local HTTP server
```bash
python scripts/dittomock_cli.py serve --contracts contracts.json --port 8081
```
You can force a specific scenario by sending the `X-Ditto-Scenario: <status_code>` header (e.g., `400`, `404`).

---

## 🤖 AI Agent Skill

This repository includes `SKILL.md` in the root directory with instructions and conventions so any compatible agent can invoke the CLI directly.

**DittoMock** is also available as a packaged, ready-to-use AI Agent Skill on:
* **Agensi Marketplace:** [DittoMock: OpenAPI Parser, Validator & Mock Server](https://www.agensi.io/skills/dittomock-openapi-parser-validator-mock-server) — compatible with Claude Code, Cursor, VS Code Copilot, Codex CLI, and other `SKILL.md` / MCP agents.
<!-- * **Capafy:** Coming soon (pending verification) -->