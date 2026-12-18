# Architecture

![Architecture](architecture.svg)

## Components

| Component | Notes |
|---|---|
| Keycloak 26 | Single realm `acme`. Runs `start-dev` in local compose; use `start` behind TLS for anything shared. |
| PostgreSQL 16 | Keycloak's store. Volume `kc-db`. Back it up; realm export alone does not contain users. |
| Grafana | OIDC client `grafana`, confidential, PKCE `S256`. |
| saml-app | Flask + `python3-saml`. Fetches IdP metadata from the descriptor URL at start. |
| edge profile (optional) | nginx that rejects requests from countries outside the allow-list using a header set by the CDN/WAF. |

## Flows

**OIDC (Grafana).** Browser -> Grafana `/login/generic_oauth` -> redirect to Keycloak `/auth` with `code_challenge` -> user authenticates (password + OTP/WebAuthn) -> redirect back with `code` -> Grafana back-channel POST to `/token` (container network URL) -> `id_token` with `groups` -> role evaluated.

**SAML (saml-app).** Browser -> `/saml/login` -> `AuthnRequest` via HTTP-Redirect -> Keycloak authenticates -> signed `Response` + assertion posted to `/saml/acs` -> signature, audience, `NotOnOrAfter` validated -> session created from `NameID` and `groups`.

## Split hostnames

The browser reaches Keycloak at `localhost:8081`; containers reach it at `keycloak:8080`. Keycloak is started with `KC_HOSTNAME` set to the public URL and `KC_HOSTNAME_BACKCHANNEL_DYNAMIC=true`, so front-channel URLs in tokens and metadata use the public name while back-channel calls use the internal one.

## Secrets

`GRAFANA_CLIENT_SECRET`, `KC_DB_PASSWORD`, `KC_BOOTSTRAP_ADMIN_PASSWORD` and `SAML_APP_SECRET_KEY` come from `.env` (gitignored). The realm file references the client secret as `${GRAFANA_CLIENT_SECRET}`, which Keycloak resolves at import time.
