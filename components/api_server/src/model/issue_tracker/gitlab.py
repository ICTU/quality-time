"""GitLab issue tracker."""

import re
from operator import attrgetter
from typing import cast, override
from urllib.parse import quote, urlencode

from utils.log import get_logger
from utils.type import URL

from .base import IssueSuggestion, IssueTracker, Option, Options


logger = get_logger()


class GitLabIssueTracker(IssueTracker):
    """GitLab issue tracker.

    Issues are identified by their full reference, for example "my-group/my-project#42".

    Like the other issue trackers, the private token is passed as bearer token. The GitLab collectors use the
    Private-Token header instead. GitLab accepts personal, project, and group access tokens in both headers, see
    https://docs.gitlab.com/api/rest/authentication/.
    """

    # The issue types that the GitLab API accepts, see https://docs.gitlab.com/api/issues/#create-an-issue
    ISSUE_TYPES = (
        Option("issue", "Issue"),
        Option("incident", "Incident"),
        Option("test_case", "Test case"),
        Option("task", "Task"),
    )

    @override
    def create_issue(self, summary: str, description: str = "") -> tuple[str, str]:
        """Create a new issue and return its reference or an error message if creating the issue failed."""
        if configuration_error := self._configuration_error():
            return "", configuration_error
        issue = {"title": summary, "description": description, "issue_type": self.issue_parameters.issue_type}
        if labels := self.issue_parameters.issue_labels:
            issue["labels"] = ",".join(labels)  # pragma: no feature-test-cover
        try:
            response_json = self._post_json(self.issues_api, issue)
        except Exception as reason:
            error = self._error_message(reason, self.__error_details)
            logger.warning("Creating a new issue at %s failed: %s", self.issues_api, error)
            return "", error
        return self.__issue_reference(response_json), ""  # pragma: no feature-test-cover

    @override
    def get_options(self) -> Options:  # pragma: no feature-test-cover
        """Return the possible values for the issue tracker attributes."""
        return Options(
            projects=self.__get_project_options(),
            issue_types=list(self.ISSUE_TYPES),
            fields=[Option("labels", "Labels")],
        )

    @override
    def get_suggestions(self, query: str) -> list[IssueSuggestion]:  # pragma: no feature-test-cover
        """Get a list of issue reference suggestions based on the query string."""
        if not self.issue_parameters.project_key:
            return []
        parameters = {"search": query, "in": "title", "order_by": "updated_at", "per_page": "20"}
        try:
            issues = self._get_json(f"{self.issues_api}?{urlencode(parameters)}")
        except Exception as reason:
            # Don't log the reason, because it may contain the URL, including the query
            message = "Retrieving issue id suggestions from %s failed: %s"
            logger.warning(message, self.issues_api, reason.__class__.__name__)
            return []
        return [IssueSuggestion(self.__issue_reference(issue), str(issue["title"])) for issue in issues]

    @override
    def browse_url(self, issue_key: str) -> URL:  # pragma: no feature-test-cover
        """Return a URL to a human readable version of the issue."""
        project, _, issue_iid = issue_key.partition("#")
        return URL(f"{self.url}/{project}/-/issues/{issue_iid}")

    @override
    def format_link(self, text: str, url: str) -> str:
        """Return the link in Markdown syntax."""
        return f"[{text}]({url})"

    @override
    def normalize_issue_id(self, issue_id: str) -> str:
        """Extend to expand issue ids without project, such as "42" and "#42", to full references."""
        issue_id = super().normalize_issue_id(issue_id).strip()
        project = self.issue_parameters.project_key
        if project and re.fullmatch(r"#?\d+", issue_id):
            return f"{project}#{issue_id.removeprefix('#')}"
        return issue_id

    @staticmethod
    def __issue_reference(issue: dict) -> str:  # pragma: no feature-test-cover
        """Return the full reference of the issue."""
        return str(issue["references"]["full"])

    @staticmethod
    def __error_details(json: dict) -> str:  # pragma: no feature-test-cover
        """Return the error messages from the GitLab error response, if any."""
        # See https://docs.gitlab.com/api/rest/troubleshooting/ for the error format. The message is either a text or,
        # in case of validation errors, a mapping of attributes to lists of messages.
        message = json.get("message") or json.get("error_description") or json.get("error") or ""
        if isinstance(message, dict):
            return "; ".join(
                f"{key}: {', '.join(map(str, value)) if isinstance(value, list) else value}"
                for key, value in message.items()
            )
        return str(message)

    def __get_project_options(self) -> list[Option]:  # pragma: no feature-test-cover
        """Return the projects that the user can create issues in, given the current credentials."""
        projects: list[dict[str, str]] = []
        api_url = self.projects_api
        try:
            while api_url:
                response = self._get(api_url)
                projects.extend(cast(list[dict[str, str]], response.json()))
                api_url = response.links.get("next", {}).get("url", "")
        except Exception as reason:
            logger.warning("Getting issue tracker project options at %s failed: %s", self.projects_api, reason)
        options = [Option(project["path_with_namespace"], project["name_with_namespace"]) for project in projects]
        return sorted(options, key=attrgetter("name"))

    @property
    def projects_api(self) -> str:  # pragma: no feature-test-cover
        """Return the endpoint for the projects that the user can create issues in."""
        # Guests, access level 10, and up can create issues
        filters = "membership=true&min_access_level=10&archived=false&with_issues_enabled=true"
        return f"{self.url}/api/v4/projects?{filters}&simple=true&per_page=100"

    @property
    def issues_api(self) -> str:
        """Return the endpoint for the issues of the project for new issues."""
        return f"{self.url}/api/v4/projects/{quote(self.issue_parameters.project_key, safe='')}/issues"
