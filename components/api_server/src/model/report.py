"""Report model class."""

from datetime import timedelta

from shared.model.report import Report as SharedReport
from shared.utils.date_time import now

from .issue_tracker import (
    GitLabIssueTracker,
    IssueParameters,
    IssueTracker,
    IssueTrackerCredentials,
    JiraIssueTracker,
    NullIssueTracker,
)


class Report(SharedReport):
    """Subclass the shared report class to add methods specific for the API-server."""

    def issue_tracker(self) -> IssueTracker:
        """Return the issue tracker of the report."""
        issue_tracker_data = self.get("issue_tracker", {})
        issue_tracker_type = issue_tracker_data.get("type")
        if issue_tracker_type not in ("gitlab", "jira"):
            return NullIssueTracker()
        parameters = issue_tracker_data.get("parameters", {})
        url = parameters.get("url", "")
        issue_parameters = IssueParameters(
            parameters.get("project_key", ""),
            parameters.get("issue_type", ""),
            parameters.get("issue_labels", []),
            parameters.get("epic_link", ""),
        )
        private_token = parameters.get("private_token", "")
        if issue_tracker_type == "gitlab":
            # Ignore the username and password that may be left over from a previously configured issue tracker, because
            # basic authentication would take precedence over the private token
            return GitLabIssueTracker(url, issue_parameters, IssueTrackerCredentials(private_token=private_token))
        credentials = IssueTrackerCredentials(
            parameters.get("username", ""), parameters.get("password", ""), private_token
        )
        api_version = parameters.get("api_version", "v2")
        return JiraIssueTracker(url, issue_parameters, credentials, api_version)

    def deadline(self, status: str) -> str | None:
        """Return the deadline for metrics or measurement entities with the given status."""
        desired_response_time = self.desired_response_time(status)
        return None if desired_response_time is None else str((now() + timedelta(days=desired_response_time)).date())
