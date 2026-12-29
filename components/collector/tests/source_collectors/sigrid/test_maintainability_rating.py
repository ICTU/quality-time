"""Unit tests for the Sigrid maintainability rating collector."""

from .base import API, CommonSigridMaintainabilityRatingTestsMixin, SigridMaintainabilityRatingTestCase


class SigridMaintainabilityRatingTest(
    CommonSigridMaintainabilityRatingTestsMixin,
    SigridMaintainabilityRatingTestCase,
):
    """Unit tests for the Sigrid maintainability rating collector."""

    METRIC_TYPE = "maintainability_rating"
    RATING = "maintainability"
    RATING_NAME = "maintainability"

    async def test_maintainability_rating(self):
        """Test that the maintainability rating of the system is returned."""
        response = await self.collect_measurement(get_request_json_return_value=self.MAINTAINABILITY_JSON)
        self.assert_measurement(
            response,
            value="4.9",
            total=None,
            api_url=f"{API}/maintainability/customer/system",
            landing_url="https://sigrid/customer/system/-/maintainability",
        )

    async def test_maintainability_rating_of_documented_response(self):
        """Test that the maintainability rating is returned when the systems are nested in a list."""
        response = await self.collect_measurement(get_request_json_return_value=self.DOCUMENTED_MAINTAINABILITY_JSON)
        self.assert_measurement(response, value="5.2")
