#!/usr/bin/env python3
"""Decode and pretty-print a SAMLResponse / SAMLRequest captured from a browser.

    python scripts/decode_saml.py "<base64 string>"
    python scripts/decode_saml.py --har trace.har

Requires: pip install defusedxml
"""
import argparse
import base64
import json
import sys
import urllib.parse
import zlib

from defusedxml import minidom  # pip install defusedxml: captured XML is untrusted input


def decode(blob: str) -> str:
    raw = base64.b64decode(urllib.parse.unquote_plus(blob))
    try:  # HTTP-Redirect binding is deflated
        raw = zlib.decompress(raw, -15)
    except zlib.error:
        pass
    return minidom.parseString(raw).toprettyxml(indent="  ")


def from_har(path: str):
    har = json.load(open(path, encoding="utf-8"))
    for entry in har["log"]["entries"]:
        req = entry["request"]
        for p in (req.get("postData") or {}).get("params", []):
            if p["name"] in ("SAMLResponse", "SAMLRequest"):
                yield f"{req['method']} {req['url']} [{p['name']}]", p["value"]
        for q in req.get("queryString", []):
            if q["name"] in ("SAMLResponse", "SAMLRequest"):
                yield f"{req['method']} {req['url'].split('?')[0]} [{q['name']}]", q["value"]


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("blob", nargs="?")
    ap.add_argument("--har")
    a = ap.parse_args()
    if a.har:
        for label, val in from_har(a.har):
            print(f"===== {label}\n{decode(val)}")
    elif a.blob:
        print(decode(a.blob))
    else:
        ap.print_help()
        sys.exit(2)
