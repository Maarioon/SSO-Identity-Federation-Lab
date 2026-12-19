# SSO-Identity-Federation-Lab

> **New here? Start with the [step-by-step guide](docs/STEP-BY-STEP.md)** and the **[hands-on walkthrough](docs/WALKTHROUGH.md).** The guide walks through prerequisites, setup, building each component, deploying, verifying, troubleshooting and adapting the project to your own.

Central SSO for internal tools. Keycloak is the identity provider; applications stop keeping their own passwords and trust it instead. This repo holds the realm definition, the Docker Compose stack for local and staging use, and two reference service providers:

- **Grafana** over **OpenID Connect** (authorization code + PKCE), with IdP groups mapped to Grafana org roles.
- **`saml-app`**, a small Flask service provider over **SAML 2.0**, with the `saml-app-admins` group mapped to an app-level admin role.

![Architecture](docs/architecture.svg)

## Quick start

```bash
cp .env.example .env              # set the secrets below; do not commit .env
docker compose up -d --build
```

| Service | URL |
|---|---|
| Keycloak admin console | http://localhost:8081 (bootstrap admin from `.env`) |
| Grafana | http://localhost:3000 (click *Sign in with Keycloak*) |
| SAML app | http://localhost:5000 |

The `acme` realm is imported on first start from [`keycloak/realm-acme.json`](keycloak/realm-acme.json). Two seed users exist (`alice`, `bob`) with a temporary password and a forced password change plus TOTP enrolment at first login.

## Role mapping

| IdP group | Grafana | saml-app |
|---|---|---|
| `grafana-admins` | `Admin` | - |
| `grafana-editors` | `Editor` | - |
| `saml-app-admins` | - | `admin` |
| anyone else | `Viewer` | `user` |

Grafana evaluates the `groups` claim with `GF_AUTH_GENERIC_OAUTH_ROLE_ATTRIBUTE_PATH`. `saml-app` reads the multi-valued `groups` attribute from the assertion.

## Authentication policy

- Passwords: 12+ characters, no username, last 5 not reusable.
- Brute-force detection: temporary lockout after 5 failures.
- MFA: TOTP is required at first login; WebAuthn (security keys, user verification required) can be registered as a second factor and is the recommended option for admins. See [docs/mfa-and-conditional-access.md](docs/mfa-and-conditional-access.md).
- Sessions: 30 min idle, 10 h max. Access tokens live 5 min.
- Conditional access (region allow-list, step-up for admin apps): documented with the `edge` compose profile.

## Adding another application

1. Add a client in the realm (OIDC or SAML) - prefer editing `keycloak/realm-acme.json` and re-importing into a clean realm in staging.
2. Map `groups` into the token or assertion.
3. Give the app the discovery URL (`/realms/acme/.well-known/openid-configuration`) or the SAML descriptor (`/realms/acme/protocol/saml/descriptor`).
4. Register the redirect URI exactly; wildcards are rejected in review.

## Debugging federation problems

- `scripts/decode_saml.py` (needs `pip install defusedxml`) decodes a `SAMLResponse` captured from a browser HAR or the SAML-tracer extension.
- Keycloak: enable the `org.keycloak.events` logger and watch for `LOGIN_ERROR` with `invalid_redirect_uri`, `invalid_client_credentials`, or `expired_code`.
- Clock skew over ~2 minutes breaks SAML (`NotOnOrAfter`). Check NTP on the service provider host first.

## Status

The compose file, realm and service provider code are syntax-checked in CI. End-to-end browser login is exercised manually; see the checklist in [docs/test-plan.md](docs/test-plan.md).
