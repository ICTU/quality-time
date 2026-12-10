"""Sigrid collector base classes."""

from abc import ABC
from typing import TYPE_CHECKING, Any, cast
from urllib.parse import quote_plus

from base_collectors import TokenAuthenticationSourceCollector

if TYPE_CHECKING:
    from collector_utilities.type import JSON, URL
    from model import SourceResponses

# Path of the Sigrid REST API, relative to the Sigrid URL. See
# https://docs.sigrid-says.com/integrations/sigrid-api-documentation.html.
API = "rest/analysis-results/api/v1"

# The Sigrid API endpoint that reports the maintainability ratings of a system, relative to the API path above.
MAINTAINABILITY_ENDPOINT = "maintainability"

# The page in the Sigrid user interface that shows the maintainability ratings, relative to
# 'https://sigrid-says.com/{customer}/{system}/-/'.
MAINTAINABILITY_PAGE = "maintainability"


def maintainability_system(json: JSON) -> dict[str, Any]:
    """Return the system from the response of the maintainability endpoint.

    The system-level endpoint returns the system itself, with its current ratings and analysis date. The API
    documentation documents a response with a list of systems, as returned by the portfolio-level endpoint, so
    support that response format as well.
    """
    system = cast("dict[str, Any]", json)
    if (systems := system.get("systems")) is None:
        return system
    return systems[0] if systems else {}


class SigridBase(TokenAuthenticationSourceCollector, ABC):
    """Base class for Sigrid collectors."""

    AUTH_PREFIX = "Bearer "

    def _basic_auth_credentials(self) -> tuple[str, str] | None:
        """Override to return None, as the token is passed as bearer token in the Authorization header."""
        return None

    def _customer_and_system(self) -> str:
        """Return the path with the customer and system name.

        The Sigrid API expects the customer and system name to be lower case and URL-quoted.
        """
        customer = quote_plus(str(self._parameter("customer")).lower())
        system = quote_plus(str(self._parameter("system")).lower())
        return f"{customer}/{system}"

    async def _api_url(self) -> URL:
        """Extend to add the API path, the endpoint, and the customer and system name."""
        url = await super()._api_url()
        return url / API / MAINTAINABILITY_ENDPOINT / self._customer_and_system()

    async def _landing_url(self, responses: SourceResponses) -> URL:
        """Override to return the URL of the page in Sigrid that shows the rating."""
        return await super()._landing_url(responses) / self._customer_and_system() / "-" / MAINTAINABILITY_PAGE
