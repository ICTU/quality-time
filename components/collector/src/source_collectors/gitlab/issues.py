"""GitLab issues collector."""

from typing import TYPE_CHECKING, cast

from collector_utilities.functions import add_query
from model import Entities, Entity, SourceResponses

from .base import GitLabProjectOrGroupBase

if TYPE_CHECKING:
    from collector_utilities.type import URL


class GitLabIssues(GitLabProjectOrGroupBase):
    """Collector for GitLab issues of a project or a group of projects."""

    async def _get_source_responses(self, *urls: URL) -> SourceResponses:
        """Override to get the issues of the project or group, with the filters as query parameters."""
        issues_url = await self._project_or_group_api_url("issues")
        return await super()._get_source_responses(add_query(issues_url, self.PAGE_SIZE, *self._api_filters()))

    def _api_filters(self) -> list[str]:
        """Return the issue filters as API query parameters."""
        # The GitLab API accepts only one value for the state and issue type parameters, so only pass them if the user
        # selected one value. If the user selected multiple values, the issues are filtered in _include_entity().
        filters = []
        if len(states := self._parameter("issue_states")) == 1:
            filters.append(f"state={states[0]}")
        if len(issue_types := self._parameter("issue_types")) == 1:
            filters.append(f"issue_type={issue_types[0]}")
        if labels := self._parameter("labels", quote=True):
            filters.append(f"labels={','.join(labels)}")
        if labels_to_ignore := self._parameter("labels_to_ignore", quote=True):
            filters.append(f"not[labels]={','.join(labels_to_ignore)}")
        if milestone := cast(str, self._parameter("milestone", quote=True)):
            # The milestone parameter only accepts milestone titles and the special values None and Any, while the
            # milestone_id parameter accepts the special values None, Any, Upcoming, and Started
            special_value = milestone.lower() in ("none", "any", "upcoming", "started")
            filters.append(f"{'milestone_id' if special_value else 'milestone'}={milestone}")
        if search := self._parameter("search", quote=True):
            filters.append(f"search={search}")
        return filters

    async def _landing_url(self, responses: SourceResponses) -> URL:
        """Extend to return the issues page of the project or group."""
        project_or_group = cast(str, self._parameter("project_or_group"))
        path = f"groups/{project_or_group}" if await self._project_is_group() else project_or_group
        states = self._parameter("issue_states")
        state = states[0] if len(states) == 1 else "all"
        labels = [f"label_name[]={label}" for label in self._parameter("labels", quote=True)]
        return add_query(await super()._landing_url(responses) / f"{path}/-/issues", f"state={state}", *labels)

    async def _parse_entities(self, responses: SourceResponses) -> Entities:
        """Override to parse the issues from the responses."""
        issues = []
        for response in responses:
            issues.extend(await response.json())
        return Entities(self._create_entity(issue) for issue in issues)

    @staticmethod
    def _create_entity(issue: dict) -> Entity:
        """Create an entity from a GitLab issue."""
        # Use the issue id as entity key because it is unique across the GitLab instance, whereas the issue iid
        # (internal id, shown as #<iid> in the GitLab UI) is only unique within a project
        return Entity(
            key=str(issue["id"]),
            title=issue["title"],
            url=issue["web_url"],
            reference=issue.get("references", {}).get("full", ""),
            state=issue["state"],
            issue_type=issue.get("issue_type", "issue"),
            labels=", ".join(issue.get("labels", [])),
            milestone=(issue.get("milestone") or {}).get("title", ""),
            assignees=", ".join(assignee["username"] for assignee in issue.get("assignees") or []),
            created=issue["created_at"],
            updated=issue["updated_at"],
            closed=issue.get("closed_at") or "",
            due_date=issue.get("due_date") or "",
        )

    def _include_entity(self, entity: Entity) -> bool:
        """Return whether to count the issue."""
        matches_state = entity["state"] in self._parameter("issue_states")
        matches_issue_type = entity["issue_type"] in self._parameter("issue_types")
        return matches_state and matches_issue_type
