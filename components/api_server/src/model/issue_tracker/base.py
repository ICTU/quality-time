"""Issue tracker base classes."""

from abc import ABC, abstractmethod
from dataclasses import asdict, dataclass, field
from typing import Any, cast, TYPE_CHECKING

import requests

from utils.type import URL

if TYPE_CHECKING:
    from collections.abc import Callable


@dataclass
class AsDictMixin:
    """Mixin class to give data classes an as_dict method."""

    def as_dict(self) -> dict[str, str]:
        """Convert data class to dict."""
        return cast(dict[str, str], asdict(self))  # pragma: no feature-test-cover


@dataclass
class IssueSuggestion(AsDictMixin):
    """Issue suggestion."""

    key: str
    text: str


@dataclass(frozen=True)
class IssueTrackerCredentials:
    """Issue tracker credentials needed to create issues."""

    username: str = ""
    password: str = ""
    private_token: str = ""

    def basic_auth_credentials(self) -> tuple[str, str] | None:
        """Return the basic authentication credentials, if any."""
        return (self.username, self.password) if self.username or self.password else None

    def auth_headers(self) -> dict[str, str]:
        """Return the authorization headers, if any."""
        return {"Authorization": f"Bearer {self.private_token}"} if self.private_token else {}


@dataclass
class IssueParameters:
    """Parameters to create issues with."""

    project_key: str = ""
    issue_type: str = ""
    issue_labels: list[str] | None = None
    epic_link: str = ""


@dataclass
class Option(AsDictMixin):
    """Option for a single choice issue tracker attribute."""

    key: str
    name: str


@dataclass
class Options(AsDictMixin):
    """Options for an issue tracker. Issue trackers leave the options for concepts they don't support empty."""

    projects: list[Option] = field(default_factory=list)
    issue_types: list[Option] = field(default_factory=list)
    fields: list[Option] = field(default_factory=list)
    mandatory_fields: list[Option] = field(default_factory=list)
    epic_links: list[Option] = field(default_factory=list)


@dataclass
class IssueTracker(ABC):
    """Abstract base class for issue trackers."""

    url: URL = field(default_factory=lambda: URL(""))
    issue_parameters: IssueParameters = field(default_factory=IssueParameters)
    credentials: IssueTrackerCredentials = field(default_factory=IssueTrackerCredentials)

    def __post_init__(self) -> None:
        """Strip any trailing slash from the URL so we can add paths without worrying about double slashes."""
        self.url = URL(str(self.url).rstrip("/"))

    @abstractmethod
    def create_issue(self, summary: str, description: str = "") -> tuple[str, str]:
        """Create a new issue and return its key or an error message if creating the issue failed."""

    @abstractmethod
    def get_options(self) -> Options:
        """Return the possible values for the issue tracker attributes."""

    @abstractmethod
    def get_suggestions(self, query: str) -> list[IssueSuggestion]:
        """Get a list of issue id suggestions based on the query string."""

    @abstractmethod
    def browse_url(self, issue_key: str) -> URL:
        """Return a URL to a human readable version of the issue."""

    @abstractmethod
    def format_link(self, text: str, url: str) -> str:
        """Return the link in the format that the issue tracker supports in issue descriptions."""

    def normalize_issue_id(self, issue_id: str) -> str:
        """Return the issue id in the format used to store it. Can be overridden to expand abbreviated issue ids."""
        return issue_id

    def _configuration_error(self) -> str:
        """Return an error message if the configuration needed to create issues is incomplete."""
        for attribute, name in [
            (self.url, "URL"),
            (self.issue_parameters.project_key, "project key"),
            (self.issue_parameters.issue_type, "issue type"),
        ]:
            if not attribute:
                return f"Issue tracker has no {name} configured."
        return ""

    def _get_json(self, api_url: str) -> Any:  # noqa: ANN401 # pragma: no feature-test-cover
        """Get a response from the API endpoint and return the response JSON."""
        return self._get(api_url).json()

    def _get(self, api_url: str) -> requests.Response:  # pragma: no feature-test-cover
        """Get a response from the API endpoint."""
        auth, headers = self.credentials.basic_auth_credentials(), self.credentials.auth_headers()
        response = requests.get(api_url, auth=auth, headers=headers, timeout=10)
        response.raise_for_status()
        return response

    def _post_json(self, api_url: str, json) -> dict[str, Any]:  # pragma: no feature-test-cover
        """Post the JSON to the API endpoint and return the response JSON."""
        auth, headers = self.credentials.basic_auth_credentials(), self.credentials.auth_headers()
        response = requests.post(api_url, auth=auth, headers=headers, json=json, timeout=10)
        response.raise_for_status()
        return cast(dict[str, Any], response.json())

    @staticmethod
    def _error_message(reason: Exception, parse_error_details: Callable[[dict], str]) -> str:
        """Return the error message for the exception, including the error details returned by the tracker, if any."""
        error = str(reason) or reason.__class__.__name__
        if not isinstance(reason, requests.HTTPError) or reason.response is None:
            return error
        try:  # pragma: no feature-test-cover
            json = reason.response.json()
        except ValueError:  # pragma: no feature-test-cover
            return error
        details = parse_error_details(json) if isinstance(json, dict) else ""  # pragma: no feature-test-cover
        return f"{error} ({details})" if details else error  # pragma: no feature-test-cover
