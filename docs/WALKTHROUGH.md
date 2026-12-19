# Hands-on walkthrough: single sign-on with Keycloak, OIDC and SAML

By the end you will have one login (Keycloak) in front of two very different applications: **Grafana** using OpenID Connect and a small Flask app using SAML 2.0. You will also know *why* each setting exists, how groups become roles, and how to debug a failed login.

Time: about 75 minutes. You need Docker Desktop (Compose v2), a browser, and Git. Nothing here touches the cloud.

> The Docker stack has not been run by the repository author in an automated test. Treat the first `docker compose up` as part of the exercise and use the troubleshooting table at the end if something is off.

---

## The idea in one picture

```
Browser --1--> Grafana --2 redirect--> Keycloak (login + MFA) --3 code--> Grafana --4 token call--> Keycloak
Browser --1--> saml-app --2 SAML request--> Keycloak (login) --3 signed assertion--> saml-app
```

The application never sees your password. It trusts a **signed statement** from Keycloak: an ID token (OIDC) or an assertion (SAML) that says who you are and which `groups` you belong to.

---

## Step 1. Create your secrets file

```powershell
git clone https://github.com/Maarioon/SSO-Identity-Federation-Lab.git
cd SSO-Identity-Federation-Lab
Copy-Item .env.example .env
notepad .env
```

Fill the four empty values with long random strings (a password manager's generator is fine):

| Variable | Used by | Purpose |
|---|---|---|
| `KC_DB_PASSWORD` | Postgres and Keycloak | Database password |
| `KC_BOOTSTRAP_ADMIN_PASSWORD` | Keycloak | First admin login (`KC_BOOTSTRAP_ADMIN_USERNAME` defaults to `admin`) |
| `GRAFANA_CLIENT_SECRET` | Keycloak realm and Grafana | OIDC client secret both sides must share |
| `SAML_APP_SECRET_KEY` | Flask app | Session signing key |

`docker-compose.yml` uses the `${VAR:?message}` form, so Compose refuses to start with a clear message if one is missing. `.env` is git-ignored; never commit it.

---

## Step 2. Start the stack and watch it become healthy

```powershell
docker compose up -d --build
docker compose ps
docker compose logs -f keycloak
```

Start-up order is controlled by `depends_on`: Postgres must report **healthy** (`pg_isready` check every 5 s) before Keycloak starts, and Keycloak must be up before Grafana and `saml-app`. Keycloak runs in `start-dev --import-realm` mode, which imports `keycloak/realm-acme.json` into an empty database on first boot. The log line you wait for says Keycloak started and listens on 8080 (published to your machine as **8081**).

Open <http://localhost:8081> and sign in to the admin console with the bootstrap admin. Switch the realm selector (top left) from `master` to **acme**.

---

## Step 3. Read the realm like a security reviewer

Everything in the realm came from `keycloak/realm-acme.json`. Walk through it in the console while reading the file.

| Setting in the file | Console location | What it does |
|---|---|---|
| `sslRequired: external`, `registrationAllowed: false` | Realm settings > General / Login | HTTPS required off-localhost; nobody can self-register |
| `bruteForceProtected`, `failureFactor: 5`, `maxFailureWaitSeconds: 900` | Realm settings > Security defenses | Locks out guessing after 5 failures, waiting longer each time up to 15 min |
| `passwordPolicy: length(12) and notUsername and passwordHistory(5)` | Authentication > Policies | Long passwords, no username in password, last 5 not reusable |
| `accessTokenLifespan: 300` | Realm settings > Tokens | A stolen access token is useful for 5 minutes only |
| `ssoSessionIdleTimeout: 1800`, `ssoSessionMaxLifespan: 36000` | Realm settings > Sessions | 30 min idle, 10 h absolute |
| `otpPolicy*` and `webAuthnPolicy*` | Authentication > Policies | TOTP (6 digits, 30 s) and WebAuthn security keys with user verification required |
| `groups` | Groups | `staff`, `grafana-admins`, `grafana-editors`, `saml-app-admins` |
| `users` (`alice`, `bob`) | Users | Seed users with **temporary** passwords and required actions `UPDATE_PASSWORD`, `CONFIGURE_TOTP`: they must set a new password and enrol an authenticator on first login |

Look at `alice` > Groups: she is in `staff`, `grafana-admins` and `saml-app-admins`. Bob is in `staff` and `grafana-editors`. These memberships will drive roles in the next steps.

---

## Step 4. OIDC with Grafana

Open <http://localhost:3000> and click **Sign in with Keycloak**. Log in as `alice` (the seed password is in the realm file and is temporary), choose a new password, and register a TOTP app when asked.

What just happened, and where it is configured:

1. **Authorization request.** Grafana redirected your browser to `GF_AUTH_GENERIC_OAUTH_AUTH_URL` (`http://localhost:8081/realms/acme/protocol/openid-connect/auth`) with `client_id=grafana`, the scopes `openid profile email`, and a PKCE challenge. PKCE (`GF_AUTH_GENERIC_OAUTH_USE_PKCE=true`, and `pkce.code.challenge.method: S256` on the client) stops an intercepted authorization code from being redeemed by anyone else.
2. **Login at Keycloak** with password and TOTP. The page is Keycloak's, not Grafana's.
3. **Code exchange.** Keycloak redirected back to `redirectUris: http://localhost:3000/login/generic_oauth` (an *exact* match is required) with a one-time code. Grafana's server then called `GF_AUTH_GENERIC_OAUTH_TOKEN_URL` **inside the Docker network** (`http://keycloak:8080/...`), presented its client secret, and received tokens. Browser-facing URLs use `localhost:8081`; server-to-server URLs use the container name. This split is the most common source of confusion in local OIDC labs.
4. **Groups claim.** The client has a protocol mapper `oidc-group-membership-mapper` with `claim.name: groups` and `full.path: false`, so the token contains `"groups": ["staff", "grafana-admins", ...]`.
5. **Role mapping.** `GF_AUTH_GENERIC_OAUTH_ROLE_ATTRIBUTE_PATH` is a JMESPath expression: if `groups` contains `grafana-admins` then `Admin`, else if it contains `grafana-editors` then `Editor`, else `Viewer`. `GF_AUTH_GENERIC_OAUTH_ALLOW_ASSIGN_GRAFANA_ADMIN=false` means nobody becomes a Grafana *server* admin through SSO.

**Check it:** in Grafana open your profile, you should be an organisation Admin. Sign out, then repeat as `bob`: you should be an Editor. Add a third user in Keycloak with no groups: they get Viewer.

---

## Step 5. SAML with the Flask app

Open <http://localhost:5000> and sign in. This time the protocol is SAML 2.0, which is XML-based and still common in enterprise software.

- Config: `IDP_METADATA_URL` points at Keycloak's descriptor (`/realms/acme/protocol/saml/descriptor`), which contains Keycloak's signing certificate and endpoints. `SP_BASE_URL` is the app's own address.
- The realm's second client has `clientId: http://localhost:5000/saml/metadata`. For SAML the client ID is the **entity ID** of the service provider and must match exactly.
- The app sends an AuthnRequest, you authenticate at Keycloak, and Keycloak returns a **signed assertion** to the app's assertion consumer URL. The app verifies the signature with Keycloak's certificate, reads the multi-valued `groups` attribute, and maps `saml-app-admins` to its admin role.

**Check it:** `alice` gets the app's `admin` role; `bob` gets `user`.

---

## Step 6. Debug like an operator

| Symptom | Where to look | Likely cause |
|---|---|---|
| `invalid_redirect_uri` in Keycloak events | Client > Valid redirect URIs | URI is not an exact match (trailing slash, port) |
| `invalid_client_credentials` | `.env` vs realm | `GRAFANA_CLIENT_SECRET` differs between Grafana and Keycloak |
| Grafana login loops back with no session | `docker compose logs grafana` | Browser URL (`localhost:8081`) and server URL (`keycloak:8080`) swapped |
| SAML `NotOnOrAfter` error | Clock on the host | Clock skew over about 2 minutes |
| Wrong role in the app | Decode the token or assertion | Missing group membership or mapper not on the client |

To inspect a SAML response, capture it with the SAML-tracer browser extension or a HAR file and run `python scripts/decode_saml.py` (install `defusedxml` first). For OIDC, paste the ID token into a JWT decoder **only for lab tokens** and check the `groups` claim.

---

## Step 7. Add your own application

1. Create a client in the realm (OIDC *or* SAML). Prefer editing `keycloak/realm-acme.json` and re-importing into a clean realm so the change is reviewed in Git.
2. Add the `groups` mapper to the client.
3. Give the app the discovery URL (`/realms/acme/.well-known/openid-configuration`) or the SAML descriptor.
4. Register the redirect URI exactly, no wildcards.
5. Decide the role mapping and test with one admin and one ordinary user.

## Step 8. Optional edge rule

`proxy/nginx.conf` shows a country allow-list in front of Keycloak. It only trusts the `X-Geo-Country` header from private ranges (the `geo $from_edge` block) because that header is trivially forged from the internet. Requests with no tag are allowed in the lab; the file comments say to remove that line in production.

## Step 9. Clean up

```powershell
docker compose down -v
```

`-v` also deletes the database volume, so the realm is imported fresh next time.
