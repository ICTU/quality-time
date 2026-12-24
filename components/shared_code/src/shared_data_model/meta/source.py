"""Data model source model."""

from typing import TYPE_CHECKING, Self

from pydantic import Field, HttpUrl, SerializeAsAny, model_validator

from .base import DescribedModel, NamedModel
from .parameter import DEFAULT_PARAMETER_LAYOUT, Parameter, ParameterGroup, ParameterType

if TYPE_CHECKING:
    from .entity import Entity


# The keys of the fields that the frontend can show in the issue tracker form of reports
ISSUE_TRACKER_PARAMETERS = frozenset(
    {
        "api_version",
        "epic_link",
        "issue_labels",
        "issue_type",
        "password",
        "private_token",
        "project_key",
        "story_points_field",
        "url",
        "username",
    }
)


class Configuration(NamedModel):
    """Configuration for specific metrics."""

    metrics: list[str] = Field(..., min_length=1)
    value: list[str] = Field(..., min_length=1)


class Source(DescribedModel):
    """The source model extends the base model with source parameters and measurement entities."""

    url: HttpUrl | None = None
    repository_url: HttpUrl | None = None  # Source repository of the source, for example https://github.com/org/repo
    documentation: dict[str, str] | None = None  # Key is the metric type, value is the documentation in Markdown format
    configuration: dict[str, Configuration] = {}
    parameters: dict[str, SerializeAsAny[Parameter]]
    parameter_layout: dict[str, ParameterGroup] = DEFAULT_PARAMETER_LAYOUT
    identifying_parameters: list[str] = Field(default_factory=list)  # Show these in the frontend alongside the source
    entities: dict[str, Entity] = {}
    issue_tracker: bool | None = False
    issue_tracker_parameters: list[str] = Field(default_factory=list)  # Show these in the issue tracker form of reports
    issue_labels_help: str | None = None  # Help text for the issue labels in the issue tracker form of reports
    private_token_help: str | None = None  # Help text for the private token in the issue tracker form of reports
    project_key_help: str | None = None  # Explains which projects are listed in the issue tracker form of reports
    supported_versions_description: str | None = None  # The source versions that Quality-time supports, e.g. "≥10.2"
    deprecated: bool | None = False
    deprecation_url: HttpUrl | None = None  # URL to a GitHub issue

    @model_validator(mode="after")
    def check_parameters(self) -> Self:
        """Check the consistency of the source parameters."""
        if "landing_url" in self.parameters and "url" not in self.parameters:
            msg = f"Source {self.name} has a landing URL but no URL"
            raise ValueError(msg)
        for parameter_key, parameter in self.parameters.items():
            for parameter_to_validate_on in parameter.validate_on or []:
                if parameter_to_validate_on not in self.parameters:
                    msg = (
                        f"Source {self.name} should validate parameter {parameter_key} when parameter "
                        f"{parameter_to_validate_on} changes, but source {self.name} has no parameter "
                        f"{parameter_to_validate_on}"
                    )
                    raise ValueError(msg)
        if self.repository_url and "github_pat" not in self.parameters:
            msg = f"Source {self.name} has a repository URL but no GitHub personal access token parameter."
            raise ValueError(msg)
        if "github_pat" in self.parameters and not self.repository_url:
            msg = f"Source {self.name} has a GitHub personal access token parameter but no repository URL."
            raise ValueError(msg)
        return self

    @model_validator(mode="after")
    def check_identifying_parameters(self) -> Self:
        """Check that identifying parameters exist and are not passwords."""
        for key in self.identifying_parameters:
            if key not in self.parameters:
                msg = f"Source {self.name} has identifying parameter {key} but no parameter {key}"
                raise ValueError(msg)
            if self.parameters[key].type == ParameterType.PASSWORD:
                msg = f"Source {self.name} has identifying parameter {key} but parameter {key} is a password"
                raise ValueError(msg)
        return self

    @model_validator(mode="after")
    def check_issue_tracker_parameters(self) -> Self:
        """Check that only issue trackers have issue tracker parameters and that the parameters are known."""
        if self.issue_tracker_parameters and not self.issue_tracker:
            msg = f"Source {self.name} has issue tracker parameters but is not an issue tracker"
            raise ValueError(msg)
        for key in self.issue_tracker_parameters:
            if key not in ISSUE_TRACKER_PARAMETERS:
                msg = f"Source {self.name} has unknown issue tracker parameter {key}"
                raise ValueError(msg)
        return self

    @model_validator(mode="after")
    def check_deprecation_url(self) -> Self:
        """Check that deprecated sources have a deprecation URL."""
        if self.deprecated and self.deprecation_url is None:
            msg = f"Source {self.name} is deprecated but has no deprecation URL"
            raise ValueError(msg)
        return self
