"""Black-box security checks against a running copy of the API (the author's own, local, seeded with the NIU example).

Run it against a server started with ``DJANGO_DEBUG=0`` so error pages are the production ones::

    python scripts/security_scan.py http://localhost:8000 niu

Each check prints PASS or FAIL with what was tried. The exit code is the number of failures.
It only talks to the address it is given; use it on your own installation, never on someone else's.
"""

import base64
import json
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8000"
TENANT = sys.argv[2] if len(sys.argv) > 2 else "niu"
PASSWORD = "Demo@12345"
RESULTS = []


def call(method, path, token=None, body=None, headers=None, tenant=TENANT, raw=False):
    """Send one request and return ``(status, parsed_body_or_text, response_headers)``."""
    h = {"Content-Type": "application/json", **(headers or {})}
    if tenant:
        h["X-University"] = tenant
    if token:
        h["Authorization"] = f"Bearer {token}"
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(BASE + path, data=data, method=method, headers=h)
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:  # noqa: S310 - the address is the one given on the command line
            status, text, hdrs = resp.status, resp.read().decode(errors="replace"), resp.headers
    except urllib.error.HTTPError as err:
        status, text, hdrs = err.code, err.read().decode(errors="replace"), err.headers
    if raw:
        return status, text, hdrs
    try:
        return status, json.loads(text), hdrs
    except ValueError:
        return status, text, hdrs


def login(email):
    """Return an access token for ``email``."""
    status, body, _ = call("POST", "/api/auth/login/", body={"email": email, "password": PASSWORD})
    assert status == 200, (email, status, body)
    return body["access"]


def check(name, ok, detail=""):
    """Record and print one result."""
    RESULTS.append((name, ok, detail))
    print(("PASS " if ok else "FAIL ") + name + (f"  [{detail}]" if detail else ""))


def forge(token, mutate, alg="HS256", signature=None):
    """Return a copy of ``token`` with its payload changed (and optionally its algorithm and signature)."""
    head, payload, sig = token.split(".")
    pad = lambda s: s + "=" * (-len(s) % 4)  # noqa: E731
    p = json.loads(base64.urlsafe_b64decode(pad(payload)))
    mutate(p)
    h = json.loads(base64.urlsafe_b64decode(pad(head)))
    h["alg"] = alg
    enc = lambda o: base64.urlsafe_b64encode(json.dumps(o).encode()).rstrip(b"=").decode()  # noqa: E731
    return f"{enc(h)}.{enc(p)}.{sig if signature is None else signature}"


def main():
    """Run every check."""
    sarah, brian = login("student@niu.test"), login("brian.ssemakula@niu.test")
    lect, reg, admin = login("lecturer@niu.test"), login("registrar@niu.test"), login("admin@niu.test")

    # 1. Authentication is required --------------------------------------------------------------
    for path in ["/api/me/", "/api/students/", "/api/invoices/", "/api/settings/", "/api/me/documents/", "/api/applications/",
                 "/api/modules/", "/api/registrations/pending/", "/api/payment-channels/", "/api/results/"]:
        status, _, _ = call("GET", path)
        check(f"anonymous request refused: {path}", status in (401, 403), status)

    # 2. Token tampering --------------------------------------------------------------------------
    status, _, _ = call("GET", "/api/me/", forge(sarah, lambda p: p.update(user_id=1)))
    check("token with edited payload refused", status == 401, status)
    status, _, _ = call("GET", "/api/me/", forge(sarah, lambda p: None, alg="none", signature=""))
    check("token with alg=none refused", status == 401, status)
    status, _, _ = call("GET", "/api/me/", sarah[:-4] + "AAAA")
    check("token with broken signature refused", status == 401, status)
    status, _, _ = call("GET", "/api/me/", sarah, tenant="demo")
    check("token from one university refused at another", status in (401, 403), status)

    # 3. Horizontal access (one student reaching another's data) -----------------------------------
    _, sdocs, _ = call("GET", "/api/me/documents/", sarah)
    _, sinv, _ = call("GET", "/api/me/invoices/", sarah)
    _, sreg, _ = call("GET", "/api/me/registrations/", sarah)
    sinv, sreg = sinv.get("results", sinv) if isinstance(sinv, dict) else sinv, sreg.get("results", sreg) if isinstance(sreg, dict) else sreg
    if sinv:
        status, _, _ = call("POST", f"/api/me/invoices/{sinv[0]['id']}/prn/", brian, {"amount": "1000"})
        check("student cannot generate a PRN on another student's invoice", status in (403, 404), status)
    if sreg:
        status, _, _ = call("POST", f"/api/registrations/{sreg[0]['id']}/drop/", brian)
        check("student cannot drop another student's registration", status in (403, 404), status)
        status, _, _ = call("POST", f"/api/registrations/{sreg[0]['id']}/accept/", brian)
        check("student cannot accept an offer made to another student", status in (403, 404), status)
    status, body, _ = call("GET", "/api/me/student/", brian)
    status2, _, _ = call("GET", f"/api/students/{body.get('id', 1)}/transcript/", brian)
    check("student cannot read a transcript through the staff route", status2 in (403, 404), status2)

    # 4. Vertical access (a lower role using a higher role's endpoints) ----------------------------
    for who, token in (("student", brian), ("lecturer", lect)):
        for method, path, data in [("GET", "/api/payment-channels/", None), ("PATCH", "/api/settings/", {"registration.mode": "self"}),
                                   ("PUT", "/api/modules/", {"enabled": []}), ("GET", "/api/applications/", None),
                                   ("POST", "/api/coordination/assign/", {"offerings": [1], "programme": 1}),
                                   ("POST", "/api/coordination/curriculum/", {"programme": 1, "modules": [{"code": "X"}]})]:
            status, _, _ = call(method, path, token, data)
            check(f"{who} refused: {method} {path}", status in (403, 404), status)
    status, _, _ = call("PUT", "/api/modules/", reg, {"enabled": []})
    check("registrar cannot switch modules off (administrator only)", status == 403, status)

    # 5. Mass assignment ---------------------------------------------------------------------------
    status, body, _ = call("PATCH", "/api/me/student/", sarah, {"phone": "0700000000", "status": "graduated", "programme": 1, "student_number": "HACK"})
    _, mine, _ = call("GET", "/api/me/student/", sarah)
    check("student cannot change status, programme or number through their profile",
          mine.get("status") == "active" and mine.get("student_number") != "HACK", mine.get("status"))
    status, _, _ = call("PATCH", "/api/me/", sarah, {"is_staff": True, "is_superuser": True})
    _, me, _ = call("GET", "/api/me/", sarah)
    check("no way to grant oneself staff or permissions", "*" not in me.get("permissions", []) and not me.get("assignments"), me.get("permissions"))

    # 6. Sign-in abuse -----------------------------------------------------------------------------
    status, body, _ = call("POST", "/api/auth/login/", body={"email": "nobody@niu.test", "password": "x"})
    status2, body2, _ = call("POST", "/api/auth/login/", body={"email": "student@niu.test", "password": "wrong"})
    check("sign-in does not reveal whether an account exists", status == status2 and body == body2, f"{status}/{status2}")
    codes = [call("POST", "/api/auth/login/", body={"email": "ivan.mukasa@niu.test", "password": f"wrong{i}"})[0] for i in range(15)]
    check("repeated wrong passwords are throttled", 429 in codes, f"statuses {sorted(set(codes))}")

    # 7. Injection and hostile input ---------------------------------------------------------------
    payloads = ["' OR '1'='1", "1; DROP TABLE academics_student;--", "<script>alert(1)</script>", "../../etc/passwd", "%00", "{{7*7}}"]
    bad = []
    for payload in payloads:
        q = urllib.parse.quote(payload, safe="")
        for path in [f"/api/students/?search={q}", f"/api/courses/?search={q}", f"/api/verify/{q}/"]:
            status, text, _ = call("GET", path, reg, raw=True)
            if status >= 500 or "Traceback" in text or "49" == text.strip():
                bad.append((path, status))
    check("hostile query strings never cause a server error or leak", not bad, bad[:3])
    status, body, _ = call("POST", "/api/me/tickets/", sarah, {"subject": "<img src=x onerror=alert(1)>", "message": "' OR 1=1 --", "category": "other"})
    check("hostile ticket text is accepted as plain data (the interface escapes it) or refused cleanly", status in (200, 201, 400), status)
    status, _, _ = call("POST", "/api/channel/applications/", headers={"Authorization": "Channel ' OR '1'='1"}, body={})
    check("injection in a channel key is refused", status in (400, 401, 403), status)

    # 8. Public verification page ------------------------------------------------------------------
    codes = [call("GET", f"/api/verify/AAAA-BBBB-{i:04d}/", tenant=TENANT)[0] for i in range(40)]
    check("code guessing on the public page is throttled", 429 in codes, f"statuses {sorted(set(codes))}")
    time.sleep(1)

    # 9. Partner keys ------------------------------------------------------------------------------
    status, _, _ = call("POST", "/api/channel/payments/", headers={"Authorization": "Channel not-a-key"}, body={"prn": "1", "amount": "1", "reference": "r"})
    check("unknown partner key refused", status in (401, 403), status)
    status, body, _ = call("POST", "/api/payment-channels/", admin, {"name": "scan-portal", "kind": "admissions"})
    if status == 201:
        key = body.get("key") or body.get("secret")
        status, _, _ = call("POST", "/api/channel/payments/", headers={"Authorization": f"Channel {key}"}, body={"prn": "1", "amount": "1", "reference": "r"})
        check("an admission-portal key cannot report payments", status in (401, 403), status)

    # 10. Browser-facing protections ---------------------------------------------------------------
    _, _, hdrs = call("GET", "/api/me/", sarah, raw=True)
    check("X-Content-Type-Options: nosniff", hdrs.get("X-Content-Type-Options") == "nosniff", hdrs.get("X-Content-Type-Options"))
    check("clickjacking protection (X-Frame-Options)", (hdrs.get("X-Frame-Options") or "").upper() in ("DENY", "SAMEORIGIN"), hdrs.get("X-Frame-Options"))
    check("referrer policy set", bool(hdrs.get("Referrer-Policy")), hdrs.get("Referrer-Policy"))
    _, _, hdrs = call("OPTIONS", "/api/me/", headers={"Origin": "https://evil.example", "Access-Control-Request-Method": "GET"}, raw=True)
    check("CORS does not allow an unknown website", hdrs.get("Access-Control-Allow-Origin") not in ("*", "https://evil.example"), hdrs.get("Access-Control-Allow-Origin"))
    status, text, _ = call("GET", "/api/does-not-exist/", sarah, raw=True)
    check("error pages do not show code, settings or paths", "Traceback" not in text and "settings" not in text.lower() and "/home/" not in text, status)
    status, text, _ = call("GET", "/api/me/", headers={"Host": "evil.example"}, tenant=None, raw=True)
    check("an unknown host name is not served", status in (400, 404), status)

    # 11. Weak passwords ---------------------------------------------------------------------------
    status, body, _ = call("POST", "/api/auth/change-password/", sarah, {"old_password": PASSWORD, "new_password": "123"})
    check("a weak new password is refused", status == 400, status)

    failed = [r for r in RESULTS if not r[1]]
    print(f"\n{len(RESULTS) - len(failed)} passed, {len(failed)} failed")
    sys.exit(len(failed))


if __name__ == "__main__":
    main()
