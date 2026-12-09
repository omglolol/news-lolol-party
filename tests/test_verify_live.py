import hashlib
import json
import unittest
from datetime import datetime, timezone
from unittest.mock import patch, MagicMock

from scripts.verify_live import validate, verify


class PublicationTests(unittest.TestCase):
    def setUp(self):
        self.now = datetime(2026, 12, 9, 15, 0, tzinfo=timezone.utc)
        self.edition = {"updated_at": "2026-12-09T14:59:00Z", "articles": [{"primary": {}}],
                        "source_status": [{"status": "ok"}]}

    def encoded(self):
        raw = json.dumps(self.edition).encode()
        return raw, hashlib.sha256(raw).hexdigest()

    def test_exact_fresh_edition(self):
        self.assertEqual(validate(*self.encoded(), now=self.now), self.edition)

    def test_old_cdn_response_is_rejected(self):
        raw, _ = self.encoded()
        with self.assertRaisesRegex(ValueError, "does not match"):
            validate(raw, "0" * 64, now=self.now)

    def test_stale_and_future_editions_are_rejected(self):
        for stamp in ["2026-12-09T01:52:43Z", "2026-12-09T16:00:00Z", "2026-12-09T14:59:00"]:
            with self.subTest(stamp=stamp):
                self.edition["updated_at"] = stamp
                with self.assertRaises(ValueError):
                    validate(*self.encoded(), now=self.now)

    def test_empty_stories_or_no_current_sources_are_rejected(self):
        for key in ["articles", "source_status"]:
            with self.subTest(key=key):
                original = self.edition[key]
                self.edition[key] = []
                with self.assertRaises(ValueError):
                    validate(*self.encoded(), now=self.now)
                self.edition[key] = original

    def test_transient_network_failure_retries_then_succeeds(self):
        raw, digest = self.encoded()
        response = MagicMock()
        response.__enter__.return_value.read.return_value = raw
        with patch("scripts.verify_live.urllib.request.urlopen", side_effect=[OSError("timeout"), response]) as request, \
             patch("scripts.verify_live.validate", return_value=self.edition), \
             patch("scripts.verify_live.time.sleep") as sleep:
            self.assertEqual(verify(digest, attempts=2), self.edition)
            self.assertEqual(request.call_count, 2)
            sleep.assert_called_once_with(10)

    def test_persistent_failure_does_not_pass(self):
        with patch("scripts.verify_live.urllib.request.urlopen", side_effect=OSError("timeout")), \
             patch("scripts.verify_live.time.sleep"):
            with self.assertRaises(OSError):
                verify("0" * 64, attempts=2)


if __name__ == "__main__":
    unittest.main()
