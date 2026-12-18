# MFA and conditional access

## Factors

| Factor | Where configured | Who |
|---|---|---|
| TOTP | Required action `CONFIGURE_TOTP` on seed users; realm OTP policy (6 digits, 30 s) | Everyone |
| WebAuthn (FIDO2 security key / platform authenticator) | Realm *Authentication -> Policies -> Webauthn Policy*; users register under *Account console -> Signing in* | Admins (recommended for `grafana-admins`) |

To make WebAuthn mandatory for admins, duplicate the `browser` flow, add a conditional sub-flow *"Condition - User Role = admin"* followed by *WebAuthn Authenticator* as REQUIRED, and bind the copy as the realm's browser flow.

## Step-up for sensitive apps

Keycloak supports authentication context class references (ACR). Map `acr=1` to password and `acr=2` to password + second factor in the realm's *Advanced -> ACR to LoA mapping*, then request `acr_values=2` from the admin application. Grafana is configured with `GF_AUTH_GENERIC_OAUTH_AUTH_URL` plus `?acr_values=2` for admins in the staging overlay.

## Region allow-list

Keycloak has no built-in GeoIP. The `edge` profile puts nginx in front of Keycloak and denies requests whose `X-Geo-Country` header is not in the allow-list. That header **must be set by a trusted edge (CDN or WAF) and stripped from client requests**; the sample `proxy/nginx.conf` strips it unless the request comes from the edge subnet.

```bash
docker compose --profile edge up -d
curl -s -o /dev/null -w "%{http_code}\n" -H "X-Geo-Country: DE" http://localhost:8080/realms/acme   # 200
curl -s -o /dev/null -w "%{http_code}\n" -H "X-Geo-Country: KP" http://localhost:8080/realms/acme   # 403
```

(The second command only demonstrates the rule in a lab; in production the client cannot choose its own header.)

## Risk-based extras worth enabling later

- Event listener to a SIEM for `LOGIN_ERROR` and `UPDATE_CREDENTIAL`.
- `Device` cookie condition to prompt MFA only on unrecognised browsers.
