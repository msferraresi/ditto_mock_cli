import base64
import hashlib
import hmac
import json
import random
import secrets
import uuid
from datetime import UTC, datetime
from typing import Any


def _b64url_encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _generate_realistic_jwt(incoming_data: dict[str, Any]) -> str:
    """Genera un JWT HS256 realista de 3 partes (header.payload.signature) en Base64URL."""
    now = int(datetime.now(UTC).timestamp())
    subject = (
        incoming_data.get("usuario")
        or incoming_data.get("username")
        or incoming_data.get("user")
        or "dittomock-user"
    )

    header = {"alg": "HS256", "typ": "JWT"}
    payload = {
        "sub": str(subject),
        "user_name": str(subject),
        "scope": ["read", "write"],
        "authorities": ["ROLE_USER", "ROLE_API"],
        "iat": now,
        "exp": now + 3600,
        "jti": str(uuid.uuid4()),
        "client_id": "dittomock-client",
    }

    header_b64 = _b64url_encode(
        json.dumps(header, separators=(",", ":")).encode("utf-8")
    )
    payload_b64 = _b64url_encode(
        json.dumps(payload, separators=(",", ":")).encode("utf-8")
    )
    signing_input = f"{header_b64}.{payload_b64}".encode("utf-8")

    secret = secrets.token_bytes(32)
    signature = hmac.new(secret, signing_input, hashlib.sha256).digest()
    sig_b64 = _b64url_encode(signature)

    return f"{header_b64}.{payload_b64}.{sig_b64}"


def _generate_synthetic_value(
    type_hint: str, key_name: str = "", incoming_data: dict[str, Any] | None = None
) -> Any:
    hint = type_hint.strip().rstrip("?").lower()
    key_lower = key_name.strip().lower()
    incoming = incoming_data or {}

    if hint in ("jwt", "token") or (
        "token" in key_lower and hint in ("string", "auto", "echo")
    ):
        return _generate_realistic_jwt(incoming)

    if hint in ("number", "int", "integer", "long"):
        return random.randint(10000, 999999)
    if hint in ("float", "double", "decimal"):
        return round(random.uniform(10.0, 9999.99), 2)
    if hint in ("boolean", "bool"):
        return random.choice([True, False])
    if hint == "uuid":
        return str(uuid.uuid4())
    if hint == "date":
        return datetime.now(UTC).strftime("%Y-%m-%d")
    if hint == "datetime":
        return datetime.now(UTC).isoformat()

    samples = ["MOCK_OK", "PROCESADO", "ACTIVO", "VALIDO", "GENERADO"]
    return f"{random.choice(samples)}_{random.randint(100, 999)}"


def render_response_body(
    template: Any, incoming_data: dict[str, Any] | None = None, status_code: int = 200
) -> Any:
    incoming = incoming_data or {}
    placeholders = {
        "string",
        "jwt",
        "token",
        "number",
        "int",
        "integer",
        "long",
        "float",
        "double",
        "decimal",
        "boolean",
        "bool",
        "uuid",
        "date",
        "datetime",
        "echo",
        "auto",
    }

    if isinstance(template, dict):
        result = {}
        for k, v in template.items():
            if isinstance(v, str) and v.strip().rstrip("?").lower() in placeholders:
                hint = v.strip().rstrip("?").lower()
                if k in incoming and incoming[k] not in (None, ""):
                    raw_val = incoming[k]
                    if (
                        hint in ("number", "int", "integer", "long")
                        and str(raw_val).isdigit()
                    ):
                        result[k] = int(raw_val)
                    else:
                        result[k] = raw_val
                else:
                    result[k] = _generate_synthetic_value(hint, k, incoming)
            else:
                result[k] = render_response_body(v, incoming, status_code)
        return result

    if isinstance(template, list):
        return [render_response_body(item, incoming, status_code) for item in template]

    return template
