"""Regression checks for safe revision reporting in Streamlit."""
import subprocess
import unittest
from unittest.mock import patch
import release_info


class ReleaseInfoTests(unittest.TestCase):
    def tearDown(self):
        release_info.deployed_revision.cache_clear()

    def test_valid_commit_hash_is_displayed(self):
        completed = subprocess.CompletedProcess(
            args=["git"], returncode=0, stdout="ab12cd34\n", stderr=""
        )
        with patch("release_info.subprocess.run", return_value=completed):
            self.assertEqual(release_info.deployed_revision(), "ab12cd34")

    def test_git_missing_does_not_crash_app(self):
        with patch("release_info.subprocess.run", side_effect=FileNotFoundError):
            self.assertEqual(release_info.deployed_revision(), "chưa xác định")

    def test_invalid_or_sensitive_output_is_not_displayed(self):
        completed = subprocess.CompletedProcess(
            args=["git"], returncode=0, stdout="secret-key-or-token\n", stderr=""
        )
        with patch("release_info.subprocess.run", return_value=completed):
            self.assertEqual(release_info.deployed_revision(), "chưa xác định")

    def test_timeout_does_not_crash_app(self):
        with patch("release_info.subprocess.run", side_effect=subprocess.TimeoutExpired("git", 2)):
            self.assertEqual(release_info.deployed_revision(), "chưa xác định")


if __name__ == "__main__":
    unittest.main()
