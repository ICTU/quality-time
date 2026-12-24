"""Unit tests for the null issue tracker model class."""

import unittest

from model.issue_tracker import NullIssueTracker, Options


class NullIssueTrackerTest(unittest.TestCase):
    """Unit tests for the null issue tracker."""

    def setUp(self) -> None:
        """Set up the issue tracker."""
        self.issue_tracker = NullIssueTracker()

    def test_create_issue(self):
        """Test that creating an issue returns an error message."""
        self.assertEqual(("", "Issue tracker has no URL configured."), self.issue_tracker.create_issue("Summary"))

    def test_get_options(self):
        """Test that there are no options."""
        self.assertEqual(Options([], [], [], [], []), self.issue_tracker.get_options())

    def test_get_suggestions(self):
        """Test that there are no suggestions."""
        self.assertEqual([], self.issue_tracker.get_suggestions("Query"))

    def test_browse_url(self):
        """Test that the browse URL is empty."""
        self.assertEqual("", self.issue_tracker.browse_url("FOO-42"))

    def test_format_link(self):
        """Test that links are formatted as plain text."""
        self.assertEqual("link (https://example.org)", self.issue_tracker.format_link("link", "https://example.org"))
