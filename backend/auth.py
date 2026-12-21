import base64
import hashlib
import hmac
import json
import os
import time
from functools import wraps

from flask import g, jsonify, request


class TokenConfigurationError(RuntimeError):
    pass


def _secret():
    secret = os.getenv("AUTH_TOKEN_SECRET", "")
    if len(secret.encode("utf-8")) < 32:
        raise TokenConfigurationError(
            "AUTH_TOKEN_SECRET debe tener al menos 32 caracteres."
        )
    return secret.encode("utf-8")


def token_lifetime_seconds(scope="access"):
    if scope == "password_setup":
        return 300
    try:
        lifetime = int(os.getenv("AUTH_TOKEN_TTL_SECONDS", "3600"))
    except ValueError:
        lifetime = 3600
    return lifetime if lifetime > 0 else 3600


def _encode(value):
    return base64.urlsafe_b64encode(value).rstrip(b"=").decode("ascii")


def _decode(value):
    padded = value + "=" * (-len(value) % 4)
    return base64.urlsafe_b64decode(padded.encode("ascii"))


def create_access_token(user_id, scope="access"):
    secret = _secret()
    now = int(time.time())
    payload = {
        "sub": str(user_id),
        "scope": scope,
        "iat": now,
        "exp": now + token_lifetime_seconds(scope),
    }
    payload_part = _encode(
        json.dumps(payload, separators=(",", ":"), sort_keys=True).encode("utf-8")
    )
    signature = hmac.new(secret, payload_part.encode("ascii"), hashlib.sha256).digest()
    return payload_part + "." + _encode(signature)


def _decode_access_token(token):
    secret = _secret()
    if not isinstance(token, str) or len(token) > 8192:
        raise ValueError("Token no válido.")

    payload_part, signature_part = token.split(".", 1)
    expected = hmac.new(
        secret, payload_part.encode("ascii"), hashlib.sha256
    ).digest()
    received = _decode(signature_part)
    if not hmac.compare_digest(expected, received):
        raise ValueError("Firma no válida.")

    payload = json.loads(_decode(payload_part).decode("utf-8"))
    if not isinstance(payload, dict):
        raise ValueError("Contenido no válido.")
    if not isinstance(payload.get("sub"), str) or not payload["sub"]:
        raise ValueError("Usuario no válido.")
    if int(payload.get("exp", 0)) <= int(time.time()):
        raise ValueError("Token vencido.")
    if payload.get("scope") not in {"access", "password_setup"}:
        raise ValueError("Permisos no válidos.")
    return payload


def token_required(allowed_scopes=("access",)):
    def decorate(handler):
        @wraps(handler)
        def wrapped(*args, **kwargs):
            authorization = request.headers.get("Authorization", "")
            scheme, separator, token = authorization.partition(" ")
            if scheme.lower() != "bearer" or not separator or not token.strip():
                return jsonify({"error": "No autorizado. Se requiere un token Bearer."}), 401

            try:
                payload = _decode_access_token(token.strip())
            except TokenConfigurationError as error:
                return jsonify({"error": str(error)}), 503
            except (ValueError, TypeError, UnicodeDecodeError, json.JSONDecodeError):
                return jsonify({"error": "No autorizado. El token es inválido o venció."}), 401

            if payload["scope"] not in allowed_scopes:
                return jsonify({"error": "No autorizado para esta operación."}), 401

            g.auth_user_id = payload["sub"]
            g.auth_scope = payload["scope"]
            return handler(*args, **kwargs)

        return wrapped
    return decorate
