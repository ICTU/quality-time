"""GitLab issue status collector."""

import re
from typing import ClassVar
from urllib.parse import quote

from collector_utilities.exceptions import CollectorError
from collector_utilities.type import URL
from model import Issue, IssueRelease, IssueSprint, IssueStatus, IssueStatusCategory, SourceResponses

from .base import GitLabBase


class InvalidIssueReferenceError(CollectorError):
    """The issue identifier is not a full GitLab issue reference."""

    def __init__(self, issue_id: str) -> None:
        super().__init__(
            f"'{issue_id}' is not a valid GitLab issue reference. Please use the full reference of the issue, "
            "including the project, for example 'my-group/my-project#42'."
        )


class GitLabIssueStatus(GitLabBase):
    """GitLab issue status collector."""

    # Map the GitLab iteration states, the keys, to the sprint states shown to the user, the values. The GitLab API
    # documentation doesn't list the iteration states, but they are 1 = upcoming, 2 = current, and 3 = closed.
    ITERATION_STATE_MAPPING: ClassVar[dict[int, str]] = {1: "future", 2: "active", 3: "closed"}

    async def _api_url(self) -> URL:
        """Extend to add the project and the issue iid (the id of the issue within the project)."""
        if not (match := re.fullmatch(r"(?P<project>[^\s#/]+(?:/[^\s#/]+)+)#(?P<iid>\d+)", self._issue_id)):
            raise InvalidIssueReferenceError(self._issue_id)
        project = quote(match["project"], safe="")
        return await super()._api_url() / f"api/v4/projects/{project}/issues/{match['iid']}"

    async def _landing_url(self, responses: SourceResponses) -> URL:
        """Extend to return the URL of the issue, or the URL of the GitLab instance if there is no issue."""
        return URL((await responses[0].json())["web_url"]) if responses else await super()._landing_url(responses)

    async def _parse_issue_status(self, responses: SourceResponses) -> IssueStatus:
        """Override to get the issue status from the responses."""
        json = await responses[0].json()
        weight = json.get("weight")  # Only available in GitLab Premium and Ultimate
        issue = Issue(
            name=json["state"],
            summary=json["title"],
            created=json["created_at"],
            updated=json.get("updated_at"),
            duedate=json.get("due_date"),
            release=self.__parse_issue_release(json),
            sprint=self.__parse_issue_sprint(json),
            story_points=None if weight is None else float(weight),
        )
        # GitLab issues are either opened or closed, so there's no way to tell whether an issue is being worked on
        status_category: IssueStatusCategory = "done" if json["state"] == "closed" else "todo"
        return IssueStatus(self._issue_id, issue=issue, status_category=status_category)

    @staticmethod
    def __parse_issue_release(json: dict) -> IssueRelease | None:
        """Parse the release from the milestone of the issue, if any."""
        if not (milestone := json.get("milestone")):
            return None
        return IssueRelease(milestone["title"], milestone["state"] == "closed", milestone.get("due_date"))

    def __parse_issue_sprint(self, json: dict) -> IssueSprint | None:
        """Parse the sprint from the iteration of the issue, if any."""
        if not (iteration := json.get("iteration")):  # Only available in GitLab Premium and Ultimate
            return None
        # Iterations that are created automatically have no title. Use the period as name, like the GitLab UI does.
        name = iteration.get("title") or f"{iteration['start_date']} - {iteration['due_date']}"
        return IssueSprint(name, self.ITERATION_STATE_MAPPING.get(iteration["state"]), iteration["due_date"])
