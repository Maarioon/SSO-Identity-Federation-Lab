# Manual test plan

| # | Scenario | Expected |
|---|---|---|
| 1 | `alice` signs in to Grafana for the first time | Forced password change, TOTP enrolment, lands in Grafana as **Admin** |
| 2 | `bob` signs in to Grafana | Role **Editor** |
| 3 | A user in no mapped group signs in | Role **Viewer** |
| 4 | `alice` opens the SAML app | No second login prompt (SSO session), shows `role: admin` |
| 5 | `bob` opens the SAML app | `role: user` |
| 6 | Sign out of Grafana | Keycloak session ends; next SAML app visit prompts for login |
| 7 | 6 wrong passwords for `bob` | Account temporarily locked |
| 8 | Replay an old `SAMLResponse` | Rejected (`InResponseTo` / `NotOnOrAfter`) |
| 9 | Change redirect URI in a crafted authorize request | Keycloak shows `Invalid parameter: redirect_uri` |
