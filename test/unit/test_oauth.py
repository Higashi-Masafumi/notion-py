"""Unit tests for internal token exchange."""

import base64
import json

import pytest
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec, padding, rsa
from cryptography.hazmat.primitives.asymmetric.utils import encode_dss_signature

from notion_py_client.models.user import PersonUser
from notion_py_client.notion_client import NotionAsyncClient
from notion_py_client.oauth import (
    TOKEN_ENDPOINT_AUDIENCE,
    build_oauth_client_assertion,
)


def _b64url_decode(data: str) -> bytes:
    return base64.urlsafe_b64decode(data + "=" * (-len(data) % 4))


def _pem(key) -> str:
    return key.private_bytes(
        serialization.Encoding.PEM,
        serialization.PrivateFormat.PKCS8,
        serialization.NoEncryption(),
    ).decode()


def _claims(token: str) -> dict:
    payload = token.split(".")[1]
    return json.loads(_b64url_decode(payload))


class TestClientAssertion:
    def test_es256_assertion_verifies(self):
        key = ec.generate_private_key(ec.SECP256R1())
        token = build_oauth_client_assertion(
            client_id="client_123",
            private_key_pem=_pem(key),
            key_id="key_123",
        )
        header_b64, payload_b64, signature_b64 = token.split(".")
        header = json.loads(_b64url_decode(header_b64))
        signature = _b64url_decode(signature_b64)
        r_value = int.from_bytes(signature[:32], "big")
        s_value = int.from_bytes(signature[32:], "big")

        key.public_key().verify(
            encode_dss_signature(r_value, s_value),
            f"{header_b64}.{payload_b64}".encode(),
            ec.ECDSA(hashes.SHA256()),
        )

        assert header == {"alg": "ES256", "typ": "JWT", "kid": "key_123"}
        claims = _claims(token)
        assert claims["iss"] == "client_123"
        assert claims["sub"] == "client_123"
        assert claims["aud"] == TOKEN_ENDPOINT_AUDIENCE
        assert claims["exp"] - claims["iat"] == 60
        assert len(signature) == 64

    def test_rs256_assertion_verifies(self):
        key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
        token = build_oauth_client_assertion(
            client_id="client_123",
            private_key_pem=_pem(key),
        )
        header_b64, payload_b64, signature_b64 = token.split(".")
        header = json.loads(_b64url_decode(header_b64))

        key.public_key().verify(
            _b64url_decode(signature_b64),
            f"{header_b64}.{payload_b64}".encode(),
            padding.PKCS1v15(),
            hashes.SHA256(),
        )

        assert header["alg"] == "RS256"
        assert "kid" not in header

    def test_each_assertion_has_a_new_jti(self):
        key = ec.generate_private_key(ec.SECP256R1())
        pem = _pem(key)
        first = _claims(
            build_oauth_client_assertion(client_id="client_123", private_key_pem=pem)
        )
        second = _claims(
            build_oauth_client_assertion(client_id="client_123", private_key_pem=pem)
        )

        assert first["jti"] != second["jti"]

    def test_non_p256_key_is_rejected(self):
        key = ec.generate_private_key(ec.SECP384R1())

        with pytest.raises(ValueError, match="P-256"):
            build_oauth_client_assertion(
                client_id="client_123",
                private_key_pem=_pem(key),
            )


class TestExchangeToken:
    @pytest.mark.asyncio
    async def test_exchange_omits_authorization_header(self):
        client = NotionAsyncClient(auth="secret_current")
        captured: dict = {}

        async def fake_httpx(method, url, headers=None, content=None, params=None, files=None):
            captured["method"] = method
            captured["url"] = url
            captured["headers"] = {key.lower(): value for key, value in headers.items()}
            captured["content"] = content

            class Response:
                status_code = 200
                headers: dict = {}

                async def aread(self):
                    return json.dumps(
                        {
                            "access_token": "ntn_new",
                            "token_type": "bearer",
                            "issued_token_type": "urn:ietf:params:oauth:token-type:access_token",
                            "bot_id": "3f8104cd-477e-814b-86f2-00278bbc1c05",
                            "workspace_id": "7b9104cd-477e-8130-b489-000349c9fa52",
                            "workspace_name": "Acme",
                            "workspace_icon": None,
                            "owner": {"type": "workspace", "workspace": True},
                            "duplicated_template_id": None,
                            "expires_in": 7776000,
                        }
                    ).encode()

            return Response()

        client._client.request = fake_httpx  # type: ignore[method-assign]
        private_key = _pem(ec.generate_private_key(ec.SECP256R1()))

        result = await client.oauth_exchange_token(
            subject_token="secret_current",
            client_id="client_123",
            private_key=private_key,
            key_id="key_123",
        )

        assert captured["method"] == "POST"
        assert captured["url"].endswith("/v1/oauth/token")
        assert "authorization" not in captured["headers"]
        body = json.loads(captured["content"])
        assert body["grant_type"] == "urn:ietf:params:oauth:grant-type:token-exchange"
        assert body["subject_token"] == "secret_current"
        assert body["client_id"] == "client_123"
        assert result["access_token"] == "ntn_new"
        assert result["expires_in"] == 7776000


class TestPersonName:
    def test_missing_person_name_is_null(self):
        user = PersonUser.model_validate(
            {
                "object": "user",
                "id": "user_123",
                "name": None,
                "avatar_url": None,
                "type": "person",
                "person": {"email": "ada@example.com"},
            }
        )

        assert user.name is None
        assert user.person is not None
        assert user.person.email == "ada@example.com"
