# Hades: privileged admin service

Hades runs as the `HekateAdmin` NSSM service under LocalSystem and exposes
service control, deployment, command execution and log tailing over HTTP
(port 5201 by default). Because `/exec` runs arbitrary commands under that
account, the service is locked down as follows.

## Security model

| Setting | Default | Meaning |
|---|---|---|
| `HADES_TOKEN` | unset | Shared secret. Every route except `GET /health` requires `Authorization: Bearer <token>`. Unset means every other route answers 503. |
| `HADES_BIND` | `127.0.0.1` | Listen address. Set `0.0.0.0` only together with a token, on a trusted network. |
| `HADES_CORS_ORIGINS` | empty | Comma-separated browser origins allowed to call the API. Empty means no cross-origin browser access. |
| `ADMIN_MCP_PORT` | `5201` | Listen port. |

Generate a token with `python -c "import secrets; print(secrets.token_urlsafe(32))"`.
Add `HADES_TOKEN=<token>` to the `HekateAdmin` service environment
(`AppEnvironmentExtra`, one entry per line, keeping the existing `PATH` entry)
and give the same value to every client:

- `hades/mcp_bridge.py` and the Odin god servers (`Odin/gods/*.py`) read
  `HADES_TOKEN` from their own environment.
- `scripts/restart.sh` only calls `GET /health`, which stays open.

`GET /health` reports `"auth": "token"` or `"auth": "locked"`, so a deployment
can be checked without the secret.

## Checks

`tests/test_hades_auth.py` covers the lock, the token check and the closed
CORS default. It runs in CI (`.github/workflows/verify.yml`) and needs only
`hades/requirements.txt` plus pytest.
