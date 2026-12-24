"""Unit tests for the GitLab issue status collector."""

from .base import GitLabTestCase


class GitLabIssueStatusTest(GitLabTestCase):
    """Unit tests for the GitLab issue status collector."""

    METRIC_TYPE = "issue_status"
    ISSUE_ID = "my-group/my-project#42"
    API_URL = "https://gitlab/api/v4/projects/my-group%2Fmy-project/issues/42"
    LANDING_URL = "https://gitlab/my-group/my-project/-/work_items/42"
    CREATED = "2026-12-01T10:00:00.000Z"
    UPDATED = "2026-12-02T10:00:00.000Z"

    def setUp(self):
        """Extend to replace the metric sources with an issue tracker."""
        super().setUp()
        self.metric["sources"] = {}
        parameters = {"url": "https://gitlab/", "private_token": "token"}  # nosec
        self.metric["issue_tracker"] = {"type": "gitlab", "parameters": parameters}
        self.metric["issue_ids"] = [self.ISSUE_ID]
        self.expected_issue_status = {
            "issue_id": self.ISSUE_ID,
            "name": "opened",
            "status_category": "todo",
            "summary": "Issue title",
            "created": self.CREATED,
            "updated": self.UPDATED,
            "api_url": self.API_URL,
            "landing_url": self.LANDING_URL,
        }

    def issue_json(self, **attributes) -> dict:
        """Return the GitLab issue JSON."""
        return {
            "state": "opened",
            "title": "Issue title",
            "created_at": self.CREATED,
            "updated_at": self.UPDATED,
            "due_date": None,
            "milestone": None,
            "web_url": self.LANDING_URL,
            **attributes,
        }

    async def assert_issue_status(self, issue_json: dict, **expected_attributes) -> None:
        """Collect the issue status and check that it has the expected attributes."""
        measurement = await self.collect_measurement(get_request_json_return_value=issue_json)
        self.assertEqual([self.expected_issue_status | expected_attributes], measurement.as_dict()["issue_status"])

    async def test_opened_issue(self):
        """Test an opened issue, without any of the optional attributes."""
        await self.assert_issue_status(self.issue_json())

    async def test_closed_issue(self):
        """Test a closed issue."""
        await self.assert_issue_status(self.issue_json(state="closed"), name="closed", status_category="done")

    async def test_private_token(self):
        """Test that the private token is passed to GitLab."""
        _, get, _ = await self.collect_measurement_and_mocks(get_request_json_return_value=self.issue_json())
        get.assert_called_once_with(self.API_URL, allow_redirects=True, headers={"Private-Token": "token"})

    async def test_due_date(self):
        """Test an issue with due date."""
        await self.assert_issue_status(self.issue_json(due_date="2026-12-31"), duedate="2026-12-31")

    async def test_milestone(self):
        """Test that the milestone is used as release."""
        for state, released in (("active", False), ("closed", True)):
            with self.subTest(state=state):
                await self.assert_issue_status(
                    self.issue_json(milestone={"title": "v1.0", "state": state, "due_date": "2026-12-31"}),
                    release_name="v1.0",
                    release_released=released,
                    release_date="2026-12-31",
                )

    async def test_iteration(self):
        """Test that the iteration is used as sprint."""
        for state, sprint_state in ((1, "future"), (2, "active"), (3, "closed")):
            with self.subTest(state=state):
                iteration = {
                    "title": "Sprint 1",
                    "state": state,
                    "start_date": "2026-12-13",
                    "due_date": "2026-12-26",
                }
                await self.assert_issue_status(
                    self.issue_json(iteration=iteration),
                    sprint_name="Sprint 1",
                    sprint_state=sprint_state,
                    sprint_enddate="2026-12-26",
                )

    async def test_iteration_without_title(self):
        """Test that the period is used as sprint name if the iteration has no title."""
        iteration = {"title": None, "state": 2, "start_date": "2026-12-13", "due_date": "2026-12-26"}
        await self.assert_issue_status(
            self.issue_json(iteration=iteration),
            sprint_name="2026-12-13 - 2026-12-26",
            sprint_state="active",
            sprint_enddate="2026-12-26",
        )

    async def test_weight(self):
        """Test that the weight is used as story points, including a weight of zero."""
        for weight in (0, 3):
            with self.subTest(weight=weight):
                await self.assert_issue_status(self.issue_json(weight=weight), story_points=float(weight))

    async def test_invalid_reference(self):
        """Test that an invalid issue reference results in an error message."""
        for issue_id in ("42", "#42", "FOO-42", "project#42", "my-group/my-project#", "my-group/my-project#42a"):
            with self.subTest(issue_id=issue_id):
                self.metric["issue_ids"] = [issue_id]
                measurement = await self.collect_measurement()
                issue_status = measurement.as_dict()["issue_status"][0]
                self.assertIn(f"'{issue_id}' is not a valid GitLab issue reference", issue_status["connection_error"])
                self.assertEqual("https://gitlab", issue_status["landing_url"].rstrip("/"))

    async def test_nested_groups(self):
        """Test an issue of a project in a nested group."""
        self.metric["issue_ids"] = ["group/sub-group/project#42"]
        await self.assert_issue_status(
            self.issue_json(),
            issue_id="group/sub-group/project#42",
            api_url="https://gitlab/api/v4/projects/group%2Fsub-group%2Fproject/issues/42",
        )

    async def test_connection_error(self):
        """Test that a connection error is reported."""
        measurement = await self.collect_measurement(get_request_side_effect=BrokenPipeError)
        issue_status = measurement.as_dict()["issue_status"][0]
        self.assertIn("BrokenPipeError", issue_status["connection_error"])
        self.assertEqual(self.API_URL, issue_status["api_url"])

    async def test_parse_error(self):
        """Test that a parse error is reported."""
        measurement = await self.collect_measurement(get_request_json_return_value={})
        issue_status = measurement.as_dict()["issue_status"][0]
        self.assertIn("KeyError", issue_status["parse_error"])
        self.assertEqual(self.API_URL, issue_status["landing_url"])
