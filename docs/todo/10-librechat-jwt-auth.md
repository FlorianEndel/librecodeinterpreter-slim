# 10 – LibreChat JWT auth

**Goal:** code execution from LibreChat ≥ 0.8.9 is authorized. LibreChat no longer sends `LIBRECHAT_CODE_API_KEY` on `/exec`; it only authenticates in JWT mode (`CODEAPI_AUTH_PROVIDER=librechat-jwt`), signing a short-lived token with its private key. The API verifies that token with the matching public key.
**Branch:** `feat/librechat-jwt-auth`
**Docs:** [LibreChat `packages/api/src/auth/codeapi.ts`](https://github.com/danny-avila/LibreChat/blob/main/packages/api/src/auth/codeapi.ts) · [CONFIGURATION](../CONFIGURATION.md) · [DEPLOYMENT](../DEPLOYMENT.md) · [Q17](../decisions.md)
**Blocked by:** none (found during 09)

## Checklist
- [ ] Settings `JWT_PUBLIC_KEY`, `JWT_ISSUER` (`librechat`), `JWT_AUDIENCE` (`codeapi`); startup needs `API_KEY` or `JWT_PUBLIC_KEY`
- [ ] Accept `Authorization: Bearer <jwt>` (EdDSA or RS256; checks signature, `exp`, `iss`, `aud`) next to the API key; unit tests
- [ ] CI: LibreChat client check also runs with a JWT signed like LibreChat does
- [ ] Docs: CONFIGURATION, DEPLOYMENT, `.env.example`, decision Q17, homelab guide

## Done when
- CI is green with both the API key and the JWT client check.
- In the homelab, LibreChat runs code with `CODEAPI_AUTH_PROVIDER=librechat-jwt`.
