"""Unit tests for the GitLab issue tracker model class."""

import unittest
from unittest.mock import Mock, patch

import requests

from model.issue_tracker import (
    GitLabIssueTracker,
    IssueParameters,
    IssueSuggestion,
    IssueTrackerCredentials,
    Option,
)
from utils.type import URL

from shared_test_code import disable_logging


class GitLabIssueTrackerTest(unittest.TestCase):
    """Unit tests for the GitLab issue tracker."""

    PROJECT = "my-group/my-project"
    ISSUES_API = "https://gitlab/api/v4/projects/my-group%2Fmy-project/issues"
    PROJECTS_API = (
        "https://gitlab/api/v4/projects?membership=true&min_access_level=10&archived=false&with_issues_enabled=true"
        "&simple=true&per_page=100"
    )
    HEADERS = {"Authorization": "Bearer token"}  # noqa: RUF012

    def issue_tracker(
        self, *, project_key: str = PROJECT, issue_type: str = "issue", issue_labels: list[str] | None = None
    ) -> GitLabIssueTracker:
        """Create an issue tracker."""
        return GitLabIssueTracker(
            URL("https://gitlab/"),
            IssueParameters(project_key, issue_type, issue_labels),
            IssueTrackerCredentials(private_token="token"),  # nosec
        )

    @staticmethod
    def response(json, next_url: str = "") -> Mock:
        """Create a GitLab response."""
        return Mock(json=Mock(return_value=json), links={"next": {"url": next_url}} if next_url else {})

    @staticmethod
    def error_response(json=None, json_error: Exception | None = None) -> Mock:
        """Create a GitLab error response."""
        response = Mock(json=Mock(return_value=json, side_effect=json_error))
        response.raise_for_status.side_effect = requests.HTTPError("400 Client Error", response=response)
        return response

    def test_browse_url(self):
        """Test the URL of an issue."""
        self.assertEqual(
            "https://gitlab/my-group/my-project/-/issues/42",
            self.issue_tracker().browse_url("my-group/my-project#42"),
        )

    def test_format_link(self):
        """Test that links are formatted as Markdown."""
        self.assertEqual("[link](https://example.org)", self.issue_tracker().format_link("link", "https://example.org"))

    def test_normalize_issue_id(self):
        """Test that issue ids without project are expanded and that other issue ids are left alone."""
        for issue_id, expected_issue_id in (
            ("42", "my-group/my-project#42"),
            ("#42", "my-group/my-project#42"),
            (" #42 ", "my-group/my-project#42"),
            ("other/project#42", "other/project#42"),
            ("FOO-42", "FOO-42"),
        ):
            with self.subTest(issue_id=issue_id):
                self.assertEqual(expected_issue_id, self.issue_tracker().normalize_issue_id(issue_id))

    def test_normalize_issue_id_without_project(self):
        """Test that issue ids are not expanded if there is no project for new issues."""
        self.assertEqual("#42", self.issue_tracker(project_key="").normalize_issue_id("#42"))

    @patch("requests.post")
    def test_create_issue(self, requests_post):
        """Test that an issue can be created."""
        requests_post.return_value = self.response({"references": {"full": "my-group/my-project#42"}})
        self.assertEqual(("my-group/my-project#42", ""), self.issue_tracker().create_issue("Summary", "Description"))
        requests_post.assert_called_once_with(
            self.ISSUES_API,
            auth=None,
            headers=self.HEADERS,
            json={"title": "Summary", "description": "Description", "issue_type": "issue"},
            timeout=10,
        )

    @patch("requests.post")
    def test_create_issue_with_labels(self, requests_post):
        """Test that labels are passed as comma-separated list, with spaces left as is."""
        requests_post.return_value = self.response({"references": {"full": "my-group/my-project#42"}})
        self.issue_tracker(issue_labels=["label", "label with spaces"]).create_issue("Summary")
        self.assertEqual("label,label with spaces", requests_post.call_args.kwargs["json"]["labels"])

    @patch("requests.post")
    def test_create_issue_with_incomplete_configuration(self, requests_post):
        """Test that an error message is returned if the issue tracker configuration is incomplete."""
        self.assertEqual(
            ("", "Issue tracker has no issue type configured."),
            self.issue_tracker(issue_type="").create_issue("Summary"),
        )
        requests_post.assert_not_called()

    @disable_logging
    @patch("requests.post")
    def test_create_issue_error_details(self, requests_post):
        """Test that the error details returned by GitLab are included in the error message."""
        for json, expected_error in (
            ({"message": "403 Forbidden"}, "400 Client Error (403 Forbidden)"),
            (
                {"message": {"title": ["is too long", "is odd"], "base": "wrong"}},
                "400 Client Error (title: is too long, is odd; base: wrong)",
            ),
            ({"error": "issue_type is invalid"}, "400 Client Error (issue_type is invalid)"),
            (
                {"error": "insufficient_scope", "error_description": "Higher privileges needed."},
                "400 Client Error (Higher privileges needed.)",
            ),
            ({}, "400 Client Error"),
            (["unexpected"], "400 Client Error"),
        ):
            with self.subTest(json=json):
                requests_post.return_value = self.error_response(json)
                self.assertEqual(("", expected_error), self.issue_tracker().create_issue("Summary"))

    @disable_logging
    @patch("requests.post")
    def test_create_issue_error_without_json(self, requests_post):
        """Test that the error is returned as is if the error response contains no JSON."""
        requests_post.return_value = self.error_response(json_error=requests.JSONDecodeError("Expecting value", "", 0))
        self.assertEqual(("", "400 Client Error"), self.issue_tracker().create_issue("Summary"))

    @disable_logging
    @patch("requests.post", Mock(side_effect=requests.ConnectionError("Failed to resolve")))
    def test_create_issue_connection_error(self):
        """Test that an error message is returned if GitLab can't be reached."""
        self.assertEqual(("", "Failed to resolve"), self.issue_tracker().create_issue("Summary"))

    @patch("requests.get")
    def test_get_options(self, requests_get):
        """Test that the options are returned, with the projects of all pages, sorted by name."""
        next_url = f"{self.PROJECTS_API}&page=2"
        requests_get.side_effect = [
            self.response([{"path_with_namespace": "group/b", "name_with_namespace": "Group / B"}], next_url),
            self.response([{"path_with_namespace": "group/a", "name_with_namespace": "Group / A"}]),
        ]
        options = self.issue_tracker().get_options()
        self.assertEqual([Option("group/a", "Group / A"), Option("group/b", "Group / B")], options.projects)
        self.assertEqual(["issue", "incident", "test_case", "task"], [option.key for option in options.issue_types])
        self.assertEqual([Option("labels", "Labels")], options.fields)
        self.assertEqual([], options.mandatory_fields)
        self.assertEqual([], options.epic_links)
        self.assertEqual([self.PROJECTS_API, next_url], [call.args[0] for call in requests_get.call_args_list])

    @disable_logging
    @patch("requests.get", Mock(side_effect=requests.ConnectionError))
    def test_get_options_connection_error(self):
        """Test that there are no projects if GitLab can't be reached."""
        self.assertEqual([], self.issue_tracker().get_options().projects)

    @patch("requests.get")
    def test_get_suggestions(self, requests_get):
        """Test that issues can be suggested."""
        requests_get.return_value = self.response(
            [{"references": {"full": "my-group/my-project#42"}, "title": "Fix violations"}]
        )
        self.assertEqual(
            [IssueSuggestion("my-group/my-project#42", "Fix violations")],
            self.issue_tracker().get_suggestions("fix viol"),
        )
        requests_get.assert_called_once_with(
            f"{self.ISSUES_API}?search=fix+viol&in=title&order_by=updated_at&per_page=20",
            auth=None,
            headers=self.HEADERS,
            timeout=10,
        )

    @patch("requests.get")
    def test_get_suggestions_without_project(self, requests_get):
        """Test that there are no suggestions if there is no project to search in."""
        self.assertEqual([], self.issue_tracker(project_key="").get_suggestions("fix"))
        requests_get.assert_not_called()

    @patch("model.issue_tracker.gitlab.logger.warning")
    @patch("requests.get", Mock(side_effect=requests.ConnectionError("https://gitlab?search=secret")))
    def test_get_suggestions_connection_error(self, warning):
        """Test that there are no suggestions if GitLab can't be reached, and that the query is not logged."""
        self.assertEqual([], self.issue_tracker().get_suggestions("secret"))
        warning.assert_called_once()
        self.assertNotIn("secret", str(warning.call_args))
