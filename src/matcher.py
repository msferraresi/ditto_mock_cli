import json
import re
from datetime import datetime
from typing import Any
from urllib.parse import parse_qs

TYPE_KEYWORDS = {
    "string",
    "integer",
    "int",
    "long",
    "number",
    "float",
    "double",
    "boolean",
    "date",
    "datetime",
    "uuid",
}


def pattern_to_regex(pattern: str) -> re.Pattern:
    cleaned = pattern.strip().strip("/")
    regex_str = re.sub(r"\{([a-zA-Z0-9_\-]+)\}", r"(?P<\1>[^/]+)", cleaned)
    return re.compile(f"^/?{regex_str}/?$")


def extract_unified_data(
    raw_body: str | None,
    form_fields: dict[str, Any] | None = None,
    query_params: dict[str, Any] | None = None,
    content_type: str = "",
) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any], bool]:
    q_data = dict(query_params or {})
    b_data: dict[str, Any] = {}
    json_malformed = False

    if form_fields:
        b_data.update(form_fields)

    if raw_body:
        ct = content_type.lower()
        if "application/x-www-form-urlencoded" in ct:
            parsed_qs = parse_qs(raw_body, keep_blank_values=True)
            for k, v in parsed_qs.items():
                b_data[k] = v[0] if len(v) == 1 else v
        else:
            try:
                parsed_json = json.loads(raw_body)
                if isinstance(parsed_json, dict):
                    b_data.update(parsed_json)
            except json.JSONDecodeError:
                if "application/json" in ct or raw_body.strip().startswith("{"):
                    json_malformed = True

    unified = {}
    unified.update(q_data)
    unified.update(b_data)
    return q_data, b_data, unified, json_malformed


def _matches_type_token(token: str, value: Any) -> bool:
    if value is None:
        return True
    if token == "string":
        return isinstance(value, str)
    if token in ("integer", "int", "long"):
        return isinstance(value, int) and not isinstance(value, bool)
    if token in ("number", "float", "double"):
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    if token == "boolean":
        return isinstance(value, bool)
    if token == "uuid":
        return isinstance(value, str) and bool(
            re.match(
                r"^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$",
                value,
            )
        )
    if token == "date":
        if not isinstance(value, str):
            return False
        for fmt in ("%Y-%m-%d", "%d-%m-%Y", "%d/%m/%Y"):
            try:
                datetime.strptime(value, fmt)
                return True
            except ValueError:
                continue
        return False
    if token == "datetime":
        return isinstance(value, str) and ("T" in value or " " in value)
    return True


def _is_optional_spec(exp_val: Any) -> bool:
    return isinstance(exp_val, str) and exp_val.strip().endswith("?")


def validate_json_schema_example(
    expected: Any,
    actual: Any,
    required_keys: set[str] | None = None,
    path: str = "",
) -> tuple[bool, str]:
    """Valida recursivamente un body JSON contra un esquema clave-tipo (con '?' para opcionales)."""
    if isinstance(expected, dict):
        if not isinstance(actual, dict):
            return False, f"Se esperaba un objeto JSON en '{path or 'root'}'"
        for key, exp_val in expected.items():
            full_key = f"{path}.{key}" if path else key
            if key not in actual:
                if _is_optional_spec(exp_val):
                    continue
                if required_keys and key in required_keys:
                    return False, f"Falta el campo obligatorio '{full_key}'"
                if (
                    isinstance(exp_val, str)
                    and exp_val.strip().lower() in TYPE_KEYWORDS
                ):
                    return False, f"Falta el campo obligatorio '{full_key}'"
                continue
            ok, err = validate_json_schema_example(exp_val, actual[key], None, full_key)
            if not ok:
                return False, err
        return True, ""

    if isinstance(expected, list):
        if not isinstance(actual, list):
            return False, f"Se esperaba un array en '{path}'"
        if expected and actual:
            for item in actual:
                ok, err = validate_json_schema_example(
                    expected[0], item, None, f"{path}[]"
                )
                if not ok:
                    return False, err
        return True, ""

    if isinstance(expected, str):
        clean_token = expected.strip().rstrip("?").lower()
        if clean_token in TYPE_KEYWORDS:
            if not _matches_type_token(clean_token, actual):
                return False, f"El campo '{path}' debe ser de tipo '{clean_token}'"
            return True, ""

    return True, ""


def validate_payload_against_contract(
    contract: dict[str, Any], payload: Any
) -> tuple[bool, str]:
    """Valida un payload JSON contra un body_schema puro o un contrato completo expected_input."""
    if not contract:
        return True, ""

    if "body_schema" in contract and contract["body_schema"]:
        req_keys = {
            f["key"]
            for f in contract.get("body_fields", [])
            if f.get("key") and f.get("required", True)
        }
        return validate_json_schema_example(contract["body_schema"], payload, req_keys)

    return validate_json_schema_example(contract, payload)
