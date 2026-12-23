"""Unit tests for the Sigrid duplication rating collector."""

from .base import API, CommonSigridMaintainabilityRatingTestsMixin, SigridMaintainabilityRatingTestCase


class SigridDuplicationRatingTest(CommonSigridMaintainabilityRatingTestsMixin, SigridMaintainabilityRatingTestCase):
    """Unit tests for the Sigrid duplication rating collector."""

    METRIC_TYPE = "duplication_rating"
    RATING = "duplication"
    RATING_NAME = "duplication"

    async def test_duplication_rating(self):
        """Test that the duplication rating of the system is returned."""
        response = await self.collect_measurement(get_request_json_return_value=self.MAINTAINABILITY_JSON)
        self.assert_measurement(
            response,
            value="4.3",
            total=None,
            api_url=f"{API}/maintainability/customer/system",
            landing_url="https://sigrid/customer/system/-/maintainability",
        )

    async def test_duplication_rating_of_documented_response(self):
        """Test that the duplication rating is taken from the most recent historic ratings, if need be."""
        response = await self.collect_measurement(get_request_json_return_value=self.DOCUMENTED_MAINTAINABILITY_JSON)
        self.assert_measurement(response, value="3.8")
