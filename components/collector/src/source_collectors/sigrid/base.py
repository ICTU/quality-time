"""Sigrid collector base classes."""

from abc import ABC
from typing import TYPE_CHECKING, Any, cast
from urllib.parse import quote_plus

from base_collectors import TokenAuthenticationSourceCollector
from collector_utilities.exceptions import NotFoundError
from model import SourceMeasurement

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

# Number of decimals to report ratings with. Sigrid returns ratings with full precision, but shows one decimal.
PRECISION = 1

# Sigrid star ratings range from 0.5 to 5.5 stars, inclusive. Sigrid reports 0.0 for aspects that it did not rate,
# for example because the aspect does not apply to the system, so treat ratings outside this range as not rated.
# See the objectives in
# https://docs.sigrid-says.com/integrations/sigrid-api-documentation.html#defining-and-editing-system-objectives.
MIN_RATING = 0.5
MAX_RATING = 5.5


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


class SigridRatingNotFoundError(NotFoundError):
    """Sigrid did not report the rating."""

    def __init__(self, rating: str, system: str) -> None:
        tip = (
            f"Sigrid rates the {rating} of each system it measures between 0.5 and 5.5 stars. Please check that "
            "the system exists in Sigrid and that Sigrid has analyzed its maintainability"
        )
        super().__init__(f"Sigrid {rating} rating for system", system, extra=tip)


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


class SigridMaintainabilityRatingBase(SigridBase, ABC):
    """Base class for collectors that report a rating from the Sigrid maintainability endpoint."""

    RATING = ""  # Subclass responsibility: the key of the rating in the response of the maintainability endpoint
    RATING_NAME = ""  # Subclass responsibility: the name of the rating, as used in error messages

    async def _parse_source_responses(self, responses: SourceResponses) -> SourceMeasurement:
        """Override to parse the rating from the response."""
        json = await responses[0].json(content_type=None)
        value = self.__parse_rating(json)
        if value is None:
            raise SigridRatingNotFoundError(self.RATING_NAME, str(self._parameter("system")))
        return SourceMeasurement(value=str(round(value, PRECISION)), total=None)

    def __parse_rating(self, json: JSON) -> float | None:
        """Return the rating.

        The system reports its current ratings, both the overall maintainability rating and the ratings of the
        individual system properties. Fall back to the most recent of the historic ratings, because the API
        documentation documents a response format in which the system itself only has the overall rating.
        """
        system = maintainability_system(json)
        if self.RATING in system:
            return self.__as_rating(system[self.RATING])
        if not (all_ratings := system.get("allRatings")):
            return None
        most_recent = max(all_ratings, key=lambda ratings: str(ratings.get("maintainabilityDate", "")))
        return self.__as_rating(most_recent.get(self.RATING))

    @staticmethod
    def __as_rating(value: object) -> float | None:
        """Return the value as star rating, or None if it is not a number or not a rating that Sigrid determined."""
        try:
            rating = float(cast(str, value))
        except TypeError, ValueError:
            return None
        return rating if MIN_RATING <= rating <= MAX_RATING else None
