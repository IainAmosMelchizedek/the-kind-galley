"""Exercise IndexNow comparisons and retry behavior without network requests."""

import importlib.util
from pathlib import Path
import unittest
from unittest.mock import patch

spec = importlib.util.spec_from_file_location("indexnow", Path("scripts/indexnow.py"))
indexnow = importlib.util.module_from_spec(spec)
spec.loader.exec_module(indexnow)


class IndexNowTests(unittest.TestCase):
    def test_initial_changed_removed_and_unchanged(self):
        self.assertEqual(indexnow.changed_urls({}, {"a": "1", "b": "2"}), ["a", "b"])
        self.assertEqual(indexnow.changed_urls({"a": "1", "b": "2"}, {"a": "3", "c": "4"}), ["a", "b", "c"])
        self.assertEqual(indexnow.changed_urls({"a": "1"}, {"a": "1"}), [])

    def test_failed_submission_does_not_save_and_retry_submits_again(self):
        google_contents = Path("google5462567198b330d1.html").read_bytes()
        with patch.object(indexnow, "page_hashes", return_value={"a": "new"}), \
             patch.object(indexnow, "verify_public_pages"), \
             patch.object(indexnow, "read_state", return_value=({"a": "old"}, "sha")), \
             patch.object(indexnow, "save_state") as save, \
             patch.object(indexnow, "request", side_effect=[(200, google_contents), (200, indexnow.KEY.encode()), OSError("offline")]):
            with self.assertRaises(OSError):
                indexnow.notify(Path("_site"))
            save.assert_not_called()
        with patch.object(indexnow, "page_hashes", return_value={"a": "new"}), \
             patch.object(indexnow, "verify_public_pages"), \
             patch.object(indexnow, "read_state", return_value=({"a": "old"}, "sha")), \
             patch.object(indexnow, "save_state") as save, \
             patch.object(indexnow, "request", side_effect=[(200, google_contents), (200, indexnow.KEY.encode()), (202, b"")]) as request:
            self.assertIsNone(indexnow.notify(Path("_site")))
            self.assertEqual(request.call_args.args[2]["urlList"], ["a"])
            save.assert_called_once()

    def test_unchanged_does_not_submit(self):
        with patch.object(indexnow, "page_hashes", return_value={"a": "1"}), \
             patch.object(indexnow, "verify_public_pages"), \
             patch.object(indexnow, "read_state", return_value=({"a": "1"}, "sha")), \
             patch.object(indexnow, "save_state") as save, \
             patch.object(indexnow, "request", side_effect=[
                 (200, Path("google5462567198b330d1.html").read_bytes()),
                 (200, indexnow.KEY.encode()),
             ]) as request:
            self.assertIn("no changed URLs", indexnow.notify(Path("_site")))
            self.assertEqual(request.call_count, 2)
            save.assert_not_called()

    def test_removed_urls_are_submitted_and_dropped_from_successful_state(self):
        previous = {"removed": "old", "changed": "old", "unchanged": "same"}
        current = {"changed": "new", "unchanged": "same", "new": "new"}
        with patch.object(indexnow, "page_hashes", return_value=current), \
             patch.object(indexnow, "verify_public_pages") as verify, \
             patch.object(indexnow, "read_state", return_value=(previous, "sha")), \
             patch.object(indexnow, "save_state") as save, \
             patch.object(indexnow, "request", side_effect=[
                 (200, Path("google5462567198b330d1.html").read_bytes()),
                 (200, indexnow.KEY.encode()),
                 (202, b""),
             ]) as request:
            self.assertIsNone(indexnow.notify(Path("_site")))
            verify.assert_called_once_with(current)
            self.assertEqual(request.call_args.args[2]["urlList"], ["changed", "new", "removed"])
            save.assert_called_once_with(current, "sha")

    def test_altered_public_google_file_blocks_notification(self):
        with patch.object(indexnow, "request", return_value=(200, b"altered")) as request:
            with self.assertRaisesRegex(ValueError, "Google verification file failed public check"):
                indexnow.notify(Path("_site"))
            request.assert_called_once()


if __name__ == "__main__":
    unittest.main()
