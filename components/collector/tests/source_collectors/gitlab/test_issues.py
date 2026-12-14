"""Unit tests for the GitLab issues collector."""

from http import HTTPStatus

from .base import FakeResponse, GitLabProjectOrGroupTestCase


class GitLabIssuesTest(GitLabProjectOrGroupTestCase):
    """Unit tests for the issues metric."""

    METRIC_TYPE = "issues"
    PROJECT_API_URL = "https://gitlab/api/v4/projects/namespace%2Fproject/issues?per_page=100"
    GROUP_API_URL = "https://gitlab/api/v4/groups/namespace%2Fproject/issues?per_page=100"
    PROJECT_LANDING_URL = "https://gitlab/namespace/project/-/issues?state=all"
    GROUP_LANDING_URL = "https://gitlab/groups/namespace/project/-/issues?state=all"

    def setUp(self):
        """Extend to setup fixtures."""
        super().setUp()
        self.set_source_parameter("project_or_group", "namespace/project")
        self.open_issue = self.create_issue(1, state="opened", labels=["bug", "urgent"], milestone="v1.0")
        self.closed_incident = self.create_issue(2, state="closed", issue_type="incident", assignees=["alice", "bob"])
        self.test_case = self.create_issue(3, state="opened", issue_type="test_case")
        self.issues = [self.open_issue, self.closed_incident, self.test_case]
        self.open_issue_entity = self.create_entity(
            1, state="opened", labels="bug, urgent", milestone="v1.0", due_date="2026-12-31"
        )
        self.closed_incident_entity = self.create_entity(
            2, state="closed", issue_type="incident", assignees="alice, bob", closed="2026-12-02T10:00:00Z"
        )
        self.test_case_entity = self.create_entity(3, state="opened", issue_type="test_case")
        self.entities = [self.open_issue_entity, self.closed_incident_entity, self.test_case_entity]

    @staticmethod
    def create_issue(  # noqa: PLR0913
        issue_id: int,
        *,
        state: str,
        issue_type: str = "issue",
        labels: list[str] | None = None,
        milestone: str = "",
        assignees: list[str] | None = None,
        project: str = "namespace/project",
    ) -> dict:
        """Create a GitLab issue as returned by the API."""
        return {
            "id": issue_id,
            "iid": 1,  # Use the same iid for all issues to check that the issue id is used as entity key
            "title": f"Issue {issue_id}",
            "web_url": f"https://gitlab/{project}/-/issues/{issue_id}",
            "references": {"full": f"{project}#{issue_id}"},
            "state": state,
            "issue_type": issue_type,
            "labels": labels or [],
            "milestone": {"title": milestone} if milestone else None,
            "assignees": [{"username": username} for username in assignees or []],
            "created_at": "2026-12-01T10:00:00Z",
            "updated_at": "2026-12-01T11:00:00Z",
            "closed_at": "2026-12-02T10:00:00Z" if state == "closed" else None,
            "due_date": "2026-12-31" if milestone else None,
        }

    @staticmethod
    def create_entity(  # noqa: PLR0913
        issue_id: int,
        *,
        state: str,
        issue_type: str = "issue",
        labels: str = "",
        milestone: str = "",
        assignees: str = "",
        closed: str = "",
        due_date: str = "",
        project: str = "namespace/project",
    ) -> dict[str, str]:
        """Create an expected entity."""
        return {
            "key": str(issue_id),
            "title": f"Issue {issue_id}",
            "url": f"https://gitlab/{project}/-/issues/{issue_id}",
            "reference": f"{project}#{issue_id}",
            "state": state,
            "issue_type": issue_type,
            "labels": labels,
            "milestone": milestone,
            "assignees": assignees,
            "created": "2026-12-01T10:00:00Z",
            "updated": "2026-12-01T11:00:00Z",
            "closed": closed,
            "due_date": due_date,
        }

    async def collect_project_issues(self, *issue_pages: FakeResponse):
        """Collect the issues of a project."""
        responses = [self.group_does_not_exist(), *issue_pages]
        return await self.collect_measurement(get_request_side_effect=responses)

    async def test_project_issues(self):
        """Test that the number of issues of a project can be measured."""
        measurement = await self.collect_project_issues(FakeResponse(self.issues))
        self.assert_measurement(
            measurement,
            value="3",
            entities=self.entities,
            api_url=self.PROJECT_API_URL,
            landing_url=self.PROJECT_LANDING_URL,
        )

    async def test_group_issues(self):
        """Test that the number of issues of a group of projects can be measured."""
        other_project_issue = self.create_issue(4, state="opened", project="namespace/other-project")
        other_project_entity = self.create_entity(4, state="opened", project="namespace/other-project")
        responses = [self.group_exists(), FakeResponse([*self.issues, other_project_issue])]
        measurement = await self.collect_measurement(get_request_side_effect=responses)
        self.assert_measurement(
            measurement,
            value="4",
            entities=[*self.entities, other_project_entity],
            api_url=self.GROUP_API_URL,
            landing_url=self.GROUP_LANDING_URL,
        )

    async def test_no_issues(self):
        """Test that the number of issues is zero if there are no issues."""
        measurement = await self.collect_project_issues(FakeResponse([]))
        self.assert_measurement(measurement, value="0", entities=[])

    async def test_pagination(self):
        """Test that pagination works when getting the issues."""
        page1 = FakeResponse(self.issues[:2], links={"next": {"url": "https://gitlab/next_page"}})
        page2 = FakeResponse(self.issues[2:])
        measurement = await self.collect_project_issues(page1, page2)
        self.assert_measurement(measurement, value="3", entities=self.entities)

    async def test_filter_by_state(self):
        """Test that issues can be filtered by state."""
        self.set_source_parameter("issue_states", ["closed"])
        measurement = await self.collect_project_issues(FakeResponse(self.issues))
        self.assert_measurement(
            measurement,
            value="1",
            api_url=self.PROJECT_API_URL + "&state=closed",
            landing_url="https://gitlab/namespace/project/-/issues?state=closed",
        )

    async def test_filter_by_issue_type(self):
        """Test that issues can be filtered by type."""
        self.set_source_parameter("issue_types", ["test case"])
        measurement = await self.collect_project_issues(FakeResponse(self.issues))
        self.assert_measurement(
            measurement,
            value="1",
            entities=[self.test_case_entity],
            api_url=self.PROJECT_API_URL + "&issue_type=test_case",
        )

    async def test_filter_by_multiple_issue_types(self):
        """Test that issues are filtered client-side if multiple issue types are selected."""
        self.set_source_parameter("issue_types", ["issue", "incident"])
        measurement = await self.collect_project_issues(FakeResponse(self.issues))
        self.assert_measurement(
            measurement,
            value="2",
            entities=[self.open_issue_entity, self.closed_incident_entity],
            api_url=self.PROJECT_API_URL,
        )

    async def test_filter_by_labels(self):
        """Test that the labels are passed to the API and the landing URL."""
        self.set_source_parameter("labels", ["bug", "needs review"])
        measurement = await self.collect_project_issues(FakeResponse([self.open_issue]))
        self.assert_measurement(
            measurement,
            value="1",
            api_url=self.PROJECT_API_URL + "&labels=bug,needs%20review",
            landing_url=self.PROJECT_LANDING_URL + "&label_name[]=bug&label_name[]=needs%20review",
        )

    async def test_filter_by_labels_to_ignore(self):
        """Test that the labels to ignore are passed to the API."""
        self.set_source_parameter("labels_to_ignore", ["wontfix", "duplicate"])
        measurement = await self.collect_project_issues(FakeResponse(self.issues))
        self.assert_measurement(measurement, value="3", api_url=self.PROJECT_API_URL + "&not[labels]=wontfix,duplicate")

    async def test_filter_by_milestone(self):
        """Test that the milestone is passed to the API."""
        self.set_source_parameter("milestone", "v1.0")
        measurement = await self.collect_project_issues(FakeResponse([self.open_issue]))
        self.assert_measurement(measurement, value="1", api_url=self.PROJECT_API_URL + "&milestone=v1.0")

    async def test_filter_by_special_milestone_value(self):
        """Test that special milestone values are passed to the API as milestone id."""
        for special_value in ("None", "Any", "Upcoming", "started"):
            with self.subTest(special_value=special_value):
                self.set_source_parameter("milestone", special_value)
                measurement = await self.collect_project_issues(FakeResponse([self.open_issue]))
                api_url = self.PROJECT_API_URL + f"&milestone_id={special_value}"
                self.assert_measurement(measurement, value="1", api_url=api_url)

    async def test_filter_by_search_text(self):
        """Test that the search text is passed to the API."""
        self.set_source_parameter("search", "login fails")
        measurement = await self.collect_project_issues(FakeResponse(self.issues))
        self.assert_measurement(measurement, value="3", api_url=self.PROJECT_API_URL + "&search=login%20fails")

    async def test_groups_endpoint_failure(self):
        """Test that a groups endpoint failure results in a failed measurement."""
        measurement = await self.collect_measurement(
            get_request_side_effect=[self.response_error(HTTPStatus.FORBIDDEN)]
        )
        self.assert_measurement(measurement, connection_error="403")
