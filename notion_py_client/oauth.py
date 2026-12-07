"""OAuth helpers for Notion token endpoints."""

from __future__ import annotations

import base64
import json
import time
import uuid

from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec, padding, rsa
from cryptography.hazmat.primitives.asymmetric.utils import decode_dss_signature

TOKEN_ENDPOINT_AUDIENCE = "https://api.notion.com/v1/oauth/token"
TOKEN_EXCHANGE_GRANT = "urn:ietf:params:oauth:grant-type:token-exchange"
ACCESS_TOKEN_TYPE = "urn:ietf:params:oauth:token-type:access_token"
JWT_BEARER_ASSERTION_TYPE = "urn:ietf:params:oauth:client-assertion-type:jwt-bearer"
_ASSERTION_LIFETIME_SECONDS = 60


def _b64url(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def build_oauth_client_assertion(
    *,
    client_id: str,
    private_key_pem: str,
    key_id: str | None = None,
) -> str:
    """Sign a private_key_jwt client assertion for token exchange.

    The assertion is a JWT signed with the connection's ES256 or RS256 private
    key. ES256 signatures are raw ``r || s`` bytes. ``exp`` is 60 seconds after
    ``iat``, and each call uses a new ``jti``.
    """
    if not client_id:
        raise ValueError("client_id is required")
    if not private_key_pem:
        raise ValueError("private_key is required")

    try:
        key = serialization.load_pem_private_key(private_key_pem.encode(), password=None)
    except (TypeError, ValueError) as exc:
        raise ValueError(
            "private_key must be an unencrypted PKCS8 PEM private key"
        ) from exc

    if isinstance(key, ec.EllipticCurvePrivateKey):
        if not isinstance(key.curve, ec.SECP256R1):
            raise ValueError("EC client assertions require a P-256 key (ES256)")
        alg = "ES256"
    elif isinstance(key, rsa.RSAPrivateKey):
        if key.key_size < 2048:
            raise ValueError("RSA client assertions require a key of at least 2048 bits")
        alg = "RS256"
    else:
        raise ValueError("Client assertions require an ES256 or RS256 private key")

    header: dict[str, str] = {"alg": alg, "typ": "JWT"}
    if key_id:
        header["kid"] = key_id
    now = int(time.time())
    claims = {
        "iss": client_id,
        "sub": client_id,
        "aud": TOKEN_ENDPOINT_AUDIENCE,
        "iat": now,
        "exp": now + _ASSERTION_LIFETIME_SECONDS,
        "jti": str(uuid.uuid4()),
    }
    signing_input = ".".join(
        (
            _b64url(json.dumps(header, separators=(",", ":")).encode()),
            _b64url(json.dumps(claims, separators=(",", ":")).encode()),
        )
    ).encode()
    if alg == "ES256":
        der_signature = key.sign(signing_input, ec.ECDSA(hashes.SHA256()))
        r_value, s_value = decode_dss_signature(der_signature)
        signature = r_value.to_bytes(32, "big") + s_value.to_bytes(32, "big")
    else:
        signature = key.sign(signing_input, padding.PKCS1v15(), hashes.SHA256())
    return f"{signing_input.decode('ascii')}.{_b64url(signature)}"
