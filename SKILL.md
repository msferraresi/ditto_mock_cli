---
name: dittomock
description: Parse OpenAPI 3.x / Swagger 2.0 specs into key-type contracts, validate JSON payloads (with optional '?' suffix), and generate realistic mock JSON responses including HS256 JWTs.
---

# DittoMock Skill

Use this skill when the user asks to:
- Analyze or extract endpoint contracts from an OpenAPI 3.x or Swagger 2.0 specification (URL or JSON file).
- Validate a JSON request payload against a key-type schema (`{"field": "type?"}`).
- Generate realistic mock JSON payloads (including dynamic HS256 JWT tokens, UUIDs, dates, numbers, and echo values).

## Schema Format Convention

DittoMock uses a compact key-type JSON contract:
- Without `?`: required field (e.g., `"nroPago": "integer"`)
- With `?`: optional field (e.g., `"cleas": "boolean?"`)

Supported types: `string`, `integer`, `int`, `long`, `number`, `float`, `double`, `boolean`, `date`, `datetime`, `uuid`, `jwt`, `token`.

## Commands

### 1. Parse OpenAPI / Swagger Specification
```bash
python scripts/dittomock_cli.py parse-spec --url "https://example.com/swagger-ui/index.html"
```
Or from a local file:
```bash
python scripts/dittomock_cli.py parse-spec --input swagger.json --output contracts.json
```

### 2. Validate JSON Payload
Returns `{"valid": true, "error": null}` (exit code `0`) or `{"valid": false, "error": "..."}` (exit code `1`).
```bash
python scripts/dittomock_cli.py validate-payload \
  --schema '{"id":"long","email":"string","phone":"string?"}' \
  --payload '{"id":42,"email":"user@example.com"}'
```

### 3. Generate Realistic Mock Response
```bash
python scripts/dittomock_cli.py generate-mock \
  --schema '{"access_token":"jwt","user_id":"uuid","usuario":"string"}' \
  --incoming '{"usuario":"jdoe"}'
```