"""Smoke-test the live HTTP connection between the web app and the API."""

import argparse
import json
from html.parser import HTMLParser
from urllib.error import HTTPError, URLError
from urllib.request import urlopen


class HealthPanelParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.in_health_response = False
        self.parts: list[str] = []

    def handle_starttag(self, tag, attrs):
        if tag == "pre" and dict(attrs).get("aria-label") == "API health response":
            self.in_health_response = True

    def handle_endtag(self, tag):
        if tag == "pre":
            self.in_health_response = False

    def handle_data(self, data):
        if self.in_health_response:
            self.parts.append(data)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--frontend-url", default="http://localhost:3000")
    parser.add_argument("--backend-url", default="http://127.0.0.1:8002")
    parser.add_argument(
        "--require-ready",
        action="store_true",
        help="Also require the release stack's readiness endpoint to report ready.",
    )
    args = parser.parse_args()

    with urlopen(f"{args.backend_url.rstrip('/')}/api/v1/health", timeout=10) as response:
        health = json.load(response)
        if health.get("status") != "ok" or not response.headers.get("X-Request-ID"):
            raise SystemExit("The API did not return a successful health record and request ID.")

    panel = HealthPanelParser()
    diagnostics_url = f"{args.frontend_url.rstrip('/')}/diagnostics"
    with urlopen(diagnostics_url, timeout=30) as response:
        panel.feed(response.read().decode("utf-8"))

    if not panel.parts or json.loads("".join(panel.parts)) != health:
        raise SystemExit("The frontend health payload did not match the live API response.")
    print("PASS: live frontend health payload matches FastAPI.")

    if args.require_ready:
        readiness_url = f"{args.backend_url.rstrip('/')}/api/v1/health/ready"
        try:
            with urlopen(readiness_url, timeout=10) as response:
                readiness = json.load(response)
                if response.status == 200 and readiness.get("status") == "ready":
                    print("PASS: FastAPI reports the configured release stack ready.")
                    return
        except HTTPError as error:
            raise SystemExit(f"FastAPI readiness failed with HTTP {error.code}.") from error
        except (URLError, TimeoutError, ValueError) as error:
            raise SystemExit("FastAPI readiness could not be verified.") from error
        raise SystemExit("FastAPI readiness did not report ready.")


if __name__ == "__main__":
    main()
