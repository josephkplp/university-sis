"""Measure response times of a running local API.

Usage (server started with ``ALLOW_TENANT_HEADER=1``, demonstration data loaded)::

    python scripts/measure_response_times.py

Prints a markdown table with the median and 95th percentile per request.
Sign-in is repeated only a few times because login is throttled.
"""

import json
import statistics
import time
import urllib.request

BASE = "http://localhost:8000/api"
HEADERS = {"X-University": "demo", "Content-Type": "application/json"}


def call(method, path, body=None, token=None):
    """Send one request and return ``(milliseconds, parsed JSON)``."""
    headers = dict(HEADERS)
    if token:
        headers["Authorization"] = "Bearer " + token
    data = json.dumps(body).encode() if body else None
    request = urllib.request.Request(BASE + path, data=data, headers=headers, method=method)
    started = time.perf_counter()
    with urllib.request.urlopen(request) as response:
        payload = response.read()
    return (time.perf_counter() - started) * 1000, json.loads(payload)


def percentile(values, p):
    """Return the p-th percentile (nearest rank) of ``values``."""
    ordered = sorted(values)
    return ordered[min(len(ordered) - 1, round(p / 100 * (len(ordered) - 1)))]


def main():
    """Run the measurements and print the table."""
    credentials = {"email": "admin@demo.edu", "password": "Demo@12345"}
    results = {}
    logins = []
    for _ in range(5):
        elapsed, data = call("POST", "/auth/login/", credentials)
        logins.append(elapsed)
    token = data["access"]
    results["Sign-in"] = logins
    for name, path in [
        ("Profile", "/me/"),
        ("Course offerings", "/offerings/"),
        ("Student list", "/students/"),
        ("University structure tree", "/org-units/tree/"),
        ("Settings", "/settings/"),
        ("Roles", "/roles/"),
    ]:
        call("GET", path, token=token)  # warm-up
        results[name] = [call("GET", path, token=token)[0] for _ in range(100)]
    print("| Request | Median (ms) | 95th percentile (ms) | Runs |")
    print("| --- | --- | --- | --- |")
    for name, values in results.items():
        print(f"| {name} | {statistics.median(values):.0f} | {percentile(values, 95):.0f} | {len(values)} |")


if __name__ == "__main__":
    main()
