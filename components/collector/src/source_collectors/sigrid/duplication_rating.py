"""Sigrid duplication rating collector."""

from typing import TYPE_CHECKING, cast

from collector_utilities.exceptions import NotFoundError
from model import SourceMeasurement, SourceResponses

from .base import SigridBase, maintainability_system

if TYPE_CHECKING:
    from collector_utilities.type import JSON

# The system property that Sigrid rates the duplication of a system with. See
# https://docs.sigrid-says.com/integrations/sigrid-api-documentation.html.
DUPLICATION = "duplication"

# Number of decimals to report ratings with. Sigrid returns ratings with full precision, but shows one decimal.
PRECISION = 1

# Sigrid star ratings range from 0.5 to 5.5 stars, inclusive. Sigrid reports 0.0 for system properties that it did
# not rate, for example because the property does not apply to the system, so treat ratings outside this range as
# not rated. See the objectives in
# https://docs.sigrid-says.com/integrations/sigrid-api-documentation.html#defining-and-editing-system-objectives.
MIN_RATING = 0.5
MAX_RATING = 5.5


class SigridDuplicationRatingNotFoundError(NotFoundError):
    """Sigrid did not report the duplication rating."""

    def __init__(self, system: str) -> None:
        tip = (
            "Sigrid rates the duplication of each system it measures between 0.5 and 5.5 stars. Please check that "
            "the system exists in Sigrid and that Sigrid has analyzed its maintainability"
        )
        super().__init__("Sigrid duplication rating for system", system, extra=tip)


class SigridDuplicationRating(SigridBase):
    """Collector to get the duplication rating of a system from Sigrid."""

    async def _parse_source_responses(self, responses: SourceResponses) -> SourceMeasurement:
        """Override to parse the duplication rating from the response."""
        json = await responses[0].json(content_type=None)
        value = self.__parse_duplication_rating(json)
        if value is None:
            raise SigridDuplicationRatingNotFoundError(str(self._parameter("system")))
        return SourceMeasurement(value=str(round(value, PRECISION)), total=None)

    def __parse_duplication_rating(self, json: JSON) -> float | None:
        """Return the duplication rating.

        The system reports its current ratings, both the overall maintainability rating and the ratings of the
        individual system properties. Fall back to the most recent of the historic ratings, because the API
        documentation documents a response format in which the system itself only has the overall rating.
        """
        system = maintainability_system(json)
        if DUPLICATION in system:
            return self.__as_rating(system[DUPLICATION])
        if not (all_ratings := system.get("allRatings")):
            return None
        most_recent = max(all_ratings, key=lambda ratings: str(ratings.get("maintainabilityDate", "")))
        return self.__as_rating(most_recent.get(DUPLICATION))

    @staticmethod
    def __as_rating(value: object) -> float | None:
        """Return the value as star rating, or None if it is not a number or not a rating that Sigrid determined."""
        try:
            rating = float(cast(str, value))
        except TypeError, ValueError:
            return None
        return rating if MIN_RATING <= rating <= MAX_RATING else None
