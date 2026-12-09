"""Verify the actual published edition, not just a successful Pages API response."""
import argparse
import hashlib
import json
import time
import urllib.request
from datetime import datetime, timezone

URL = "https://news.lolol.party/data/news.json"
MAX_BYTES = 16 * 1024 * 1024


def validate(raw, expected_sha256, now=None):
    if hashlib.sha256(raw).hexdigest() != expected_sha256:
        raise ValueError("The public edition does not match the built edition")
    edition = json.loads(raw)
    updated = datetime.fromisoformat(edition["updated_at"].replace("Z", "+00:00"))
    if updated.tzinfo is None:
        raise ValueError("The edition timestamp has no timezone")
    age = ((now or datetime.now(timezone.utc)) - updated).total_seconds()
    if not -300 <= age <= 3600:
        raise ValueError("The edition timestamp is stale or in the future")
    if not edition.get("articles"):
        raise ValueError("The edition has no stories")
    if not any(item.get("status") == "ok" for item in edition.get("source_status", [])):
        raise ValueError("No source supplied current articles")
    return edition


def verify(expected_sha256, attempts=8, delay=10):
    for attempt in range(1, attempts + 1):
        try:
            # A fresh query avoids a previously cached edition during Pages propagation.
            request = urllib.request.Request(
                f"{URL}?verify={expected_sha256}&attempt={attempt}",
                headers={"Cache-Control": "no-cache", "User-Agent": "NewsLolol/1.0 verification"},
            )
            with urllib.request.urlopen(request, timeout=15) as response:
                raw = response.read(MAX_BYTES + 1)
            if len(raw) > MAX_BYTES:
                raise ValueError("The public edition exceeded the verification size limit")
            edition = validate(raw, expected_sha256)
            print(f"Verified {URL}: {edition['updated_at']}, {len(edition['articles'])} stories")
            return edition
        except (OSError, ValueError, KeyError, TypeError) as error:
            print(f"Verification {attempt}/{attempts}: {error}", flush=True)
            if attempt == attempts:
                raise
            time.sleep(delay)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--expected-sha256", required=True)
    args = parser.parse_args()
    if len(args.expected_sha256) != 64 or any(c not in "0123456789abcdef" for c in args.expected_sha256):
        parser.error("--expected-sha256 must be a lowercase SHA-256 digest")
    verify(args.expected_sha256)
