# OAuth

## oauth_exchange_token

Replace an internal connection's current API token. The method signs a `private_key_jwt` client assertion and posts the token-exchange grant to `POST /v1/oauth/token`. The request does not send an `Authorization` header.

```python
async def oauth_exchange_token(
    *,
    subject_token: str,
    client_id: str,
    private_key: str,
    key_id: str | None = None,
) -> dict[str, Any]
```

**Parameters**:

- `subject_token`: The connection's current API token
- `client_id`: The connection's client ID. It is the assertion's `iss` and `sub`
- `private_key`: Unencrypted PKCS8 PEM (`BEGIN PRIVATE KEY`) for a P-256 key (ES256) or an RSA key of at least 2048 bits (RS256)
- `key_id` (optional): Signing key ID. When omitted, Notion tries each live signing key

**Returns**: Token response. `access_token` is the new token. `expires_in` is its lifetime in seconds and is omitted when tokens do not expire.

Store `access_token` before using it. The previous token stays valid until the new token makes its first successful API call. Register the matching public key on the connection before calling this method. See Notion's token rotation guide for key setup and storage order.

```python
async with NotionAsyncClient(auth="secret_xxx") as client:
    rotated = await client.oauth_exchange_token(
        subject_token="secret_xxx",
        client_id="client-id",
        private_key=private_key_pem,
        key_id="key-id",
    )
```
