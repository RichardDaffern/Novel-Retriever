import io
import socket
import unittest
from pathlib import Path
from unittest.mock import patch
from zipfile import ZipFile, ZipInfo
from tools.archive_safety import validate_zip, read_member
from tools.novel_covers import connect_public, CoverError
from tools.trusted_artifacts import trusted_run, REPOSITORY


class SecurityBoundaryTests(unittest.TestCase):
    def test_trusted_run_rejects_fork_pr_and_unrelated_workflow(self):
        run = {"event": "workflow_dispatch", "head_branch": "main", "status": "completed",
               "head_repository": {"full_name": REPOSITORY}, "repository": {"full_name": REPOSITORY},
               "path": ".github/workflows/library-bulk-download.yml"}
        self.assertTrue(trusted_run(run))
        for change in ({"event": "pull_request"}, {"head_branch": "feature"},
                       {"head_repository": {"full_name": "untrusted/fork"}},
                       {"path": ".github/workflows/ci.yml"}, {"status": "in_progress"}):
            self.assertFalse(trusted_run({**run, **change}))

    def test_cover_dns_rejects_private_and_mixed_resolutions_before_connect(self):
        private = (socket.AF_INET, socket.SOCK_STREAM, 6, "", ("127.0.0.1", 443))
        public = (socket.AF_INET, socket.SOCK_STREAM, 6, "", ("1.1.1.1", 443))
        for answers in ([private], [public, private]):
            with patch("tools.novel_covers.socket.getaddrinfo", return_value=answers), \
                 patch("tools.novel_covers.socket.socket") as sock:
                with self.assertRaises(CoverError):
                    connect_public(("example.com", 443), 1)
                sock.assert_not_called()

    def test_cover_connects_to_approved_numeric_address(self):
        public = (socket.AF_INET, socket.SOCK_STREAM, 6, "", ("1.1.1.1", 443))
        with patch("tools.novel_covers.socket.getaddrinfo", return_value=[public]), \
             patch("tools.novel_covers.socket.socket") as sock:
            connect_public(("example.com", 443), 1)
            sock.return_value.connect.assert_called_once_with(("1.1.1.1", 443))

    def test_archive_rejects_aliases_and_traversal(self):
        for names in (["../outside"], ["a", "A"], ["a\\b"], ["a/../b"]):
            buffer = io.BytesIO()
            with ZipFile(buffer, "w") as archive:
                for name in names:
                    # ZipInfo constructor normalises platform separators on Windows.
                    # Explicitly retain the raw attacker-controlled member name.
                    member = ZipInfo(name)
                    member.filename = name
                    archive.writestr(member, "synthetic")
            with ZipFile(buffer) as archive, self.assertRaises(ValueError):
                validate_zip(archive)

    def test_bounded_archive_member(self):
        buffer = io.BytesIO()
        with ZipFile(buffer, "w") as archive:
            archive.writestr("page.xhtml", "12345")
        with ZipFile(buffer) as archive:
            validate_zip(archive)
            with self.assertRaises(ValueError):
                read_member(archive, "page.xhtml", 4)
            with patch("tools.archive_safety.MAX_TOTAL_BYTES", 4):
                with self.assertRaises(ValueError):
                    validate_zip(archive)

    def test_workflow_write_permission_is_confined_to_publication(self):
        for name in ("download-novel", "freewebnovel-download", "readnovelfull-download",
                     "wuxiaclick-download", "scribblehub-download"):
            source = Path(".github/workflows", name + ".yml").read_text()
            before, after = source.split("  publish-registry:\n")
            self.assertNotIn("contents: write", before)
            self.assertNotIn("pull-requests: write", before)
            self.assertIn("persist-credentials: false", before)
            self.assertIn("contents: write", after)
            self.assertIn("artifact-ids:", after)
            self.assertIn("runner.temp", after)
