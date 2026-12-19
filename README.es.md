<p align="center">
  <img src="assets/icon.png" alt="DittoMock Logo" width="140" />
</p>

<h1 align="center">DittoMock CLI & AI Agent Skill</h1>

<p align="center">
  <strong>Parser OpenAPI/Swagger, validador de contratos y generador de mocks sin dependencias externas</strong>
</p>

<p align="center">
  <a href="README.md">🇺🇸 English</a> • <a href="README.es.md">🇪🇸 Español</a>
</p>

Versión ligera, sin dependencias externas (solo librería estándar de Python 3.10+), del motor de **DittoMock**. Permite parsear especificaciones OpenAPI 3.x / Swagger 2.0, validar payloads JSON con contratos **clave → tipo** (`?` para campos opcionales), generar mocks realistas (incluyendo JWT HS256) y levantar un servidor HTTP local temporal.

> 💡 **¿Buscas la aplicación de escritorio con panel web, SQLite y `pystray`?**  
> Revisa la versión completa en [DittoMock Desktop](https://github.com/msferraresi/ditto_mock).

---

## ✨ Características

* **Cero dependencias externas:** Funciona únicamente con la librería estándar de Python 3.10+.
* **Parser OpenAPI 3.x & Swagger 2.0:** Convierte URLs o archivos JSON locales en contratos limpios (`body_schema`).
* **Validación de esquemas clave → tipo:** Usa el sufijo `?` para marcar campos opcionales.
  * **Tipos soportados:** `string`, `integer`, `int`, `long`, `number`, `float`, `double`, `boolean`, `date`, `datetime`, `uuid`, `jwt`, `token`.
* **Generación de mocks realistas:** Incluye tokens JWT HS256 de 3 partes, UUIDs v4, fechas ISO y *echo* de valores de entrada.
* **Servidor HTTP local (`serve`):** Levanta un mock efímero en el puerto que elijas usando `ThreadingHTTPServer` con soporte de override por header (`X-Ditto-Scenario: <status_code>`).

---

## 📂 Estructura del Proyecto

```text
ditto_mock_cli/
├── SKILL.md                  # Instrucciones para agentes de IA (Capafy, Cursor, Claude, etc.)
├── README.md                 # Documentación (Inglés)
├── README.es.md              # Documentación (Español)
├── .gitignore                # Ignora cachés y archivos *.json de prueba
├── scripts/
│   ├── dittomock_cli.py      # CLI principal (parse-spec, validate-payload, generate-mock, serve)
│   └── requirements.txt      # Sin dependencias externas
└── src/
    ├── __init__.py
    ├── importer.py           # Parser OpenAPI 3.x / Swagger 2.0 (sin SQLAlchemy)
    ├── matcher.py            # Validador recursivo de body_schema (sin SQLAlchemy)
    └── dispatcher.py         # Generador de respuestas dinámicas y JWT (sin FastAPI)
```

---

## 🚀 Comandos principales

### 1. Parsear OpenAPI / Swagger
Desde una URL:
```bash
python scripts/dittomock_cli.py parse-spec --url "https://petstore.swagger.io/v2/swagger.json" --output contracts.json
```

O desde un archivo local:
```bash
python scripts/dittomock_cli.py parse-spec --input swagger.json --output contracts.json
```

### 2. Validar un payload JSON
Devuelve `{"valid": true, "error": null}` (exit code `0`) o `{"valid": false, "error": "..."}` (exit code `1`).
```bash
python scripts/dittomock_cli.py validate-payload \
  --schema '{"id":"long","email":"string","phone":"string?"}' \
  --payload '{"id":42,"email":"user@example.com"}'
```

### 3. Generar una respuesta mock (con JWT y echo)
```bash
python scripts/dittomock_cli.py generate-mock \
  --schema '{"access_token":"jwt","user_id":"uuid","usuario":"string","fecha":"date"}' \
  --incoming '{"usuario":"jdoe"}'
```

### 4. Levantar servidor HTTP local
```bash
python scripts/dittomock_cli.py serve --contracts contracts.json --port 8081
```
Puedes forzar un escenario específico enviando el header `X-Ditto-Scenario: <status_code>` (ej. `400`, `404`).

---

## 🤖 Uso como Skill para Agentes de IA

Este repositorio incluye `SKILL.md` en la raíz con las instrucciones y convenciones para que cualquier agente compatible pueda invocar el CLI directamente.

También está disponible empaquetada y lista para usar en:
* **Agensi Marketplace:** [DittoMock: OpenAPI Parser, Validator & Mock Server](https://www.agensi.io/skills/dittomock-openapi-parser-validator-mock-server) — compatible con Claude Code, Cursor, VS Code Copilot, Codex CLI y otros agentes `SKILL.md` / MCP.
<!-- * **Capafy:** Próximamente (en validación) -->