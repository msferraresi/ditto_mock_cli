import argparse
import json
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from src.dispatcher import render_response_body
from src.importer import fetch_spec_from_url, parse_specification
from src.matcher import (
    extract_unified_data,
    pattern_to_regex,
    validate_payload_against_contract,
)


def _load_json_source(source: str) -> dict | list:
    """Lee un JSON desde una ruta de archivo o directamente desde un string JSON."""
    path = Path(source)
    if path.exists() and path.is_file():
        return json.loads(path.read_text(encoding="utf-8"))
    return json.loads(source)


def cmd_parse_spec(args: argparse.Namespace) -> None:
    if args.url:
        spec_data = fetch_spec_from_url(args.url)
    elif args.input:
        spec_data = _load_json_source(args.input)
    else:
        raise ValueError("Debes proporcionar --url o --input.")

    result = parse_specification(
        spec_data,
        service_name=args.service_name,
        base_path=args.base_path,
    )
    output_text = json.dumps(result, indent=2, ensure_ascii=False)

    if args.output:
        Path(args.output).write_text(output_text, encoding="utf-8")
        print(
            json.dumps(
                {
                    "status": "ok",
                    "output": args.output,
                    "endpoints_count": result["endpoints_count"],
                },
                ensure_ascii=False,
            )
        )
    else:
        print(output_text)


def cmd_validate_payload(args: argparse.Namespace) -> None:
    contract = _load_json_source(args.schema)
    payload = _load_json_source(args.payload)

    is_valid, error_msg = validate_payload_against_contract(contract, payload)
    print(
        json.dumps(
            {
                "valid": is_valid,
                "error": error_msg or None,
            },
            indent=2,
            ensure_ascii=False,
        )
    )
    if not is_valid:
        sys.exit(1)


def cmd_generate_mock(args: argparse.Namespace) -> None:
    template = _load_json_source(args.schema)
    incoming = _load_json_source(args.incoming) if args.incoming else {}
    rendered = render_response_body(template, incoming, status_code=args.status)
    print(json.dumps(rendered, indent=2, ensure_ascii=False))


def cmd_serve(args: argparse.Namespace) -> None:
    spec = _load_json_source(args.contracts)
    endpoints = spec.get("endpoints", [])

    # Precompilar regex para cada endpoint
    compiled = [(ep, pattern_to_regex(ep["path_pattern"])) for ep in endpoints]

    class MockHandler(BaseHTTPRequestHandler):
        def _handle(self):
            parsed = urlparse(self.path)
            path = parsed.path.strip("/")
            method = self.command.upper()

            length = int(self.headers.get("Content-Length", 0))
            raw_body = self.rfile.read(length).decode("utf-8") if length > 0 else None
            content_type = self.headers.get("Content-Type", "")
            query_params = {
                k: v[0] if len(v) == 1 else v for k, v in parse_qs(parsed.query).items()
            }

            q_data, b_data, unified, _ = extract_unified_data(
                raw_body, {}, query_params, content_type
            )

            matched_ep = None
            for ep, regex in compiled:
                if ep["method"].upper() == method and regex.match(path):
                    matched_ep = ep
                    break

            if not matched_ep:
                self._send_json(404, {"error": f"No mock for [{method}] /{path}"})
                return

            contract = matched_ep.get("expected_input") or {}
            ok, err = validate_payload_against_contract(contract, b_data)
            if not ok:
                self._send_json(400, {"error": err})
                return

            scenarios = matched_ep.get("scenarios", [])
            if not scenarios:
                self._send_json(200, {"status": "ok"})
                return

            forced = self.headers.get("X-Ditto-Scenario")
            chosen = next(
                (sc for sc in scenarios if sc.get("status_code", 200) < 400),
                scenarios[0],
            )
            if forced:
                for sc in scenarios:
                    if str(sc.get("status_code")) == forced.strip():
                        chosen = sc
                        break

            body = render_response_body(
                chosen.get("response_body", {}), unified, chosen.get("status_code", 200)
            )
            self._send_json(chosen.get("status_code", 200), body)

        def _send_json(self, status: int, data: dict | list):
            payload = json.dumps(data, ensure_ascii=False).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)

        do_GET = do_POST = do_PUT = do_DELETE = do_PATCH = _handle

    server = ThreadingHTTPServer(("127.0.0.1", args.port), MockHandler)
    print(
        f"DittoMock Skill escuchando en http://127.0.0.1:{args.port} ({len(endpoints)} endpoints)"
    )
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nServidor detenido.")
        server.server_close()


def main() -> None:
    parser = argparse.ArgumentParser(
        description="DittoMock CLI: parseo OpenAPI/Swagger, validación clave-tipo y generación de mocks."
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_parse = sub.add_parser(
        "parse-spec",
        help="Parsea un OpenAPI 3.x / Swagger 2.0 y devuelve contratos clave-tipo.",
    )
    p_parse.add_argument("--url", help="URL de Swagger UI o JSON OpenAPI/Swagger.")
    p_parse.add_argument("--input", help="Ruta a archivo JSON o string JSON.")
    p_parse.add_argument("--output", help="Ruta opcional para guardar el resultado.")
    p_parse.add_argument("--service-name", help="Nombre de servicio opcional.")
    p_parse.add_argument("--base-path", help="Base path / prefijo opcional.")
    p_parse.set_defaults(func=cmd_parse_spec)

    p_val = sub.add_parser(
        "validate-payload",
        help="Valida un payload JSON contra un esquema clave-tipo (con '?' en opcionales).",
    )
    p_val.add_argument(
        "--schema", required=True, help="Archivo JSON o string del esquema."
    )
    p_val.add_argument(
        "--payload", required=True, help="Archivo JSON o string del payload."
    )
    p_val.set_defaults(func=cmd_validate_payload)

    p_mock = sub.add_parser(
        "generate-mock",
        help="Genera un JSON mock realista (incluyendo JWT) a partir de una plantilla.",
    )
    p_mock.add_argument(
        "--schema", required=True, help="Archivo JSON o string de la plantilla."
    )
    p_mock.add_argument(
        "--incoming", help="JSON opcional con datos de entrada para hacer echo."
    )
    p_mock.add_argument("--status", type=int, default=200, help="Status HTTP objetivo.")
    p_mock.set_defaults(func=cmd_generate_mock)

    p_serve = sub.add_parser(
        "serve",
        help="Levanta un servidor HTTP local temporal con los contratos de parse-spec.",
    )
    p_serve.add_argument(
        "--contracts",
        required=True,
        help="Archivo contracts.json generado por parse-spec.",
    )
    p_serve.add_argument(
        "--port", type=int, default=8081, help="Puerto local (default: 8081)."
    )
    p_serve.set_defaults(func=cmd_serve)

    args = parser.parse_args()
    try:
        args.func(args)
    except Exception as exc:
        print(
            json.dumps({"valid": False, "error": str(exc)}, ensure_ascii=False),
            file=sys.stderr,
        )
        sys.exit(2)


if __name__ == "__main__":
    main()
