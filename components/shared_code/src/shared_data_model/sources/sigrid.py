"""Sigrid source."""

from pydantic import HttpUrl

from shared_data_model.meta.source import Source
from shared_data_model.parameters import (
    URL,
    PrivateToken,
    StringParameter,
)

ALL_SIGRID_METRICS = ["duplication_rating", "maintainability_rating"]

SIGRID_TOKEN_HELP_URL = HttpUrl("https://docs.sigrid-says.com/organization-integration/authentication-tokens.html")

SIGRID = Source(
    name="Sigrid",
    description="Sigrid is the software assurance platform of the Software Improvement Group (SIG). Sigrid analyzes "
    "software and rates its maintainability against the SIG quality model, on a scale of 0.5 to 5.5 stars.",
    url=HttpUrl("https://docs.sigrid-says.com"),
    documentation={
        "duplication_rating": """Quality-time reports the duplication rating that Sigrid assigns to the system, as
reported by the `/maintainability/{customer}/{system}` endpoint of the [Sigrid REST API](\
https://docs.sigrid-says.com/integrations/sigrid-api-documentation.html). Duplication is one of the system
properties that Sigrid rates when it rates the maintainability of a system.

Sigrid rates each system property between 0.5 and 5.5 stars. System properties that Sigrid did not rate, for example
because the property does not apply to the system, are reported with a rating of 0 stars. Quality-time treats these
as not rated and reports an error, instead of reporting a rating of 0 stars that would wrongly suggest that the
system property was rated as bad as possible.
""",
        "maintainability_rating": """Quality-time reports the maintainability rating that Sigrid assigns to the
system, as reported by the `/maintainability/{customer}/{system}` endpoint of the [Sigrid REST API](\
https://docs.sigrid-says.com/integrations/sigrid-api-documentation.html). Sigrid rates the maintainability of a
system by rating system properties such as the duplication and the unit size of its source code, and combining
those ratings into one overall rating.

Sigrid rates maintainability between 0.5 and 5.5 stars. Systems that Sigrid did not rate, for example because it
has not analyzed the system yet, are reported with a rating of 0 stars. Quality-time treats these as not rated and
reports an error, instead of reporting a rating of 0 stars that would wrongly suggest that the maintainability of
the system was rated as bad as possible.
""",
    },
    parameters={
        "url": URL(
            name="Sigrid URL",
            help="URL of the Sigrid instance, with port if necessary, but without path. For example, "
            "'https://sigrid-says.com'.",
            default_value="https://sigrid-says.com",
            validate_on=["private_token"],
            metrics=ALL_SIGRID_METRICS,
        ),
        "customer": StringParameter(
            name="Customer (Sigrid account name)",
            mandatory=True,
            help="The name of your organization's Sigrid account, in lower case. For example, 'acme'.",
            metrics=ALL_SIGRID_METRICS,
        ),
        "system": StringParameter(
            name="System (Sigrid system name)",
            mandatory=True,
            help="The name of the system in Sigrid, in lower case. The system name is part of the URL of the "
            "system in Sigrid: 'https://sigrid-says.com/{customer}/{system}/-/maintainability'.",
            metrics=ALL_SIGRID_METRICS,
        ),
        "private_token": PrivateToken(
            name="Private token (Sigrid authentication token)",
            help_url=SIGRID_TOKEN_HELP_URL,
            metrics=ALL_SIGRID_METRICS,
        ),
    },
)
