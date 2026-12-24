"""Unit tests for the report model class."""

import unittest

from model.issue_tracker import (
    GitLabIssueTracker,
    IssueParameters,
    IssueTracker,
    IssueTrackerCredentials,
    JiraIssueTracker,
    NullIssueTracker,
)
from model.report import Report
from utils.type import URL


class ReportIssueTrackerTest(unittest.TestCase):
    """Unit tests for the issue tracker of the report."""

    @staticmethod
    def issue_tracker(**report_attributes) -> IssueTracker:
        """Return the issue tracker of a report with the attributes."""
        return Report({}, report_attributes).issue_tracker()

    def test_no_issue_tracker(self):
        """Test that a report without issue tracker has a null issue tracker."""
        self.assertEqual(NullIssueTracker(), self.issue_tracker())

    def test_unknown_issue_tracker_type(self):
        """Test that a report with an empty or unknown issue tracker type has a null issue tracker."""
        for tracker_type in ("", "None", "unknown"):
            with self.subTest(tracker_type=tracker_type):
                issue_tracker_data = {"type": tracker_type, "parameters": {"url": "https://tracker"}}
                self.assertEqual(NullIssueTracker(), self.issue_tracker(issue_tracker=issue_tracker_data))

    def test_jira(self):
        """Test that a report with Jira as issue tracker has a Jira issue tracker."""
        parameters = {
            "url": "https://jira/",
            "api_version": "v3",
            "project_key": "KEY",
            "issue_type": "10001",
            "issue_labels": ["label"],
            "epic_link": "KEY-1",
            "username": "jadoe",
            "password": "secret",  # nosec
            "private_token": "token",  # nosec
        }
        self.assertEqual(
            JiraIssueTracker(
                URL("https://jira"),
                IssueParameters("KEY", "10001", ["label"], "KEY-1"),
                IssueTrackerCredentials("jadoe", "secret", "token"),  # nosec
                "3",
            ),
            self.issue_tracker(issue_tracker={"type": "jira", "parameters": parameters}),
        )

    def test_gitlab(self):
        """Test that a report with GitLab as issue tracker has a GitLab issue tracker, without basic authentication."""
        parameters = {
            "url": "https://gitlab/",
            "project_key": "group/project",
            "issue_type": "issue",
            "issue_labels": ["label"],
            "username": "left over from previous issue tracker",
            "password": "secret",  # nosec
            "private_token": "token",  # nosec
        }
        self.assertEqual(
            GitLabIssueTracker(
                URL("https://gitlab"),
                IssueParameters("group/project", "issue", ["label"]),
                IssueTrackerCredentials(private_token="token"),  # nosec
            ),
            self.issue_tracker(issue_tracker={"type": "gitlab", "parameters": parameters}),
        )
