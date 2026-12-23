"""Null issue tracker."""

from typing import override

from utils.type import URL

from .base import IssueSuggestion, IssueTracker, Options


class NullIssueTracker(IssueTracker):
    """Issue tracker to use when a report has no, or an unknown, issue tracker configured."""

    @override
    def create_issue(self, summary: str, description: str = "") -> tuple[str, str]:
        """Return an error message because there is no issue tracker to create the issue in."""
        return "", self._configuration_error()

    @override
    def get_options(self) -> Options:
        """Return empty options."""
        return Options()

    @override
    def get_suggestions(self, query: str) -> list[IssueSuggestion]:
        """Return no suggestions."""
        return []  # pragma: no feature-test-cover

    @override
    def browse_url(self, issue_key: str) -> URL:
        """Return an empty URL."""
        return URL("")  # pragma: no feature-test-cover

    @override
    def format_link(self, text: str, url: str) -> str:
        """Return the link as plain text."""
        return f"{text} ({url})"
