"""Minimal SAML 2.0 service provider used to verify Keycloak federation."""
import os
import time

from flask import Flask, redirect, render_template_string, request, session, url_for
from onelogin.saml2.auth import OneLogin_Saml2_Auth
from onelogin.saml2.idp_metadata_parser import OneLogin_Saml2_IdPMetadataParser

BASE = os.environ.get("SP_BASE_URL", "http://localhost:5000")
IDP_METADATA_URL = os.environ["IDP_METADATA_URL"]
ADMIN_GROUP = os.environ.get("ADMIN_GROUP", "saml-app-admins")

app = Flask(__name__)
app.secret_key = os.environ["SAML_APP_SECRET_KEY"]
app.config.update(SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE="Lax")


def _idp_settings(retries: int = 30):
    last = None
    for _ in range(retries):  # Keycloak may still be importing the realm
        try:
            return OneLogin_Saml2_IdPMetadataParser.parse_remote(IDP_METADATA_URL, timeout=5)
        except Exception as exc:  # noqa: BLE001
            last = exc
            time.sleep(2)
    raise RuntimeError(f"cannot load IdP metadata from {IDP_METADATA_URL}: {last}")


def saml_settings():
    if not hasattr(saml_settings, "_cached"):
        idp = _idp_settings()
        sp = {
            "strict": True,
            "debug": False,
            "sp": {
                "entityId": f"{BASE}/saml/metadata",
                "assertionConsumerService": {
                    "url": f"{BASE}/saml/acs",
                    "binding": "urn:oasis:names:tc:SAML:2.0:bindings:HTTP-POST",
                },
                "NameIDFormat": "urn:oasis:names:tc:SAML:1.1:nameid-format:emailAddress",
            },
            "security": {"wantAssertionsSigned": True, "wantMessagesSigned": False, "authnRequestsSigned": False},
        }
        saml_settings._cached = OneLogin_Saml2_IdPMetadataParser.merge_settings(sp, idp)
    return saml_settings._cached


def _auth():
    req = {
        "https": "on" if request.scheme == "https" else "off",
        "http_host": request.host,
        "script_name": request.path,
        "get_data": request.args.copy(),
        "post_data": request.form.copy(),
    }
    return OneLogin_Saml2_Auth(req, saml_settings())


PAGE = """
<h1>SAML demo app</h1>
{% if user %}
  <p>Signed in as <b>{{ user }}</b> - app role: <b>{{ role }}</b></p>
  <p>Groups: {{ groups|join(", ") or "(none)" }}</p>
  <p><a href="{{ url_for('logout') }}">Sign out</a></p>
{% else %}
  <p><a href="{{ url_for('login') }}">Sign in with SSO</a></p>
{% endif %}
"""


@app.get("/")
def index():
    groups = session.get("groups", [])
    role = "admin" if ADMIN_GROUP in groups else "user"
    return render_template_string(PAGE, user=session.get("user"), groups=groups, role=role)


@app.get("/healthz")
def healthz():
    return {"status": "ok"}


@app.get("/saml/login")
def login():
    return redirect(_auth().login(return_to=url_for("index")))


@app.post("/saml/acs")
def acs():
    auth = _auth()
    auth.process_response()
    errors = auth.get_errors()
    if errors or not auth.is_authenticated():
        return {"error": errors, "reason": auth.get_last_error_reason()}, 403
    session["user"] = auth.get_nameid()
    session["groups"] = auth.get_attributes().get("groups", [])
    return redirect(url_for("index"))


@app.get("/saml/metadata")
def metadata():
    from onelogin.saml2.settings import OneLogin_Saml2_Settings

    s = OneLogin_Saml2_Settings(saml_settings(), sp_validation_only=True)
    return s.get_sp_metadata(), 200, {"Content-Type": "text/xml"}


@app.get("/logout")
def logout():
    session.clear()
    return redirect(url_for("index"))
