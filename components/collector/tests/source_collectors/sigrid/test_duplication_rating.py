"""Unit tests for the Sigrid duplication rating collector."""

from .base import API, SigridTestCase


class SigridDuplicationRatingTest(SigridTestCase):
    """Unit tests for the Sigrid duplication rating collector."""

    METRIC_TYPE = "duplication_rating"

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
        """Test that the duplication rating is returned when the systems are nested in a list."""
        response = await self.collect_measurement(
            get_request_json_return_value=self.DOCUMENTED_MAINTAINABILITY_JSON,
        )
        self.assert_measurement(response, value="3.8")

    async def test_customer_and_system_are_lower_cased_and_quoted(self):
        """Test that the customer and system name are lower cased and quoted, as the Sigrid API expects."""
        self.set_source_parameter("system", "My System")
        response = await self.collect_measurement(get_request_json_return_value=self.MAINTAINABILITY_JSON)
        self.assert_measurement(response, value="4.3", api_url=f"{API}/maintainability/customer/my+system")

    async def test_system_without_ratings(self):
        """Test that an error is reported when Sigrid does not know the system."""
        response = await self.collect_measurement(get_request_json_return_value={"customer": "customer", "systems": []})
        self.assert_measurement(response, parse_error="Sigrid duplication rating for system 'System' not found")

    async def test_system_without_duplication_rating(self):
        """Test that an error is reported when the system has no ratings for its system properties."""
        maintainability = {"system": "system", "maintainability": 5.24, "allRatings": []}
        response = await self.collect_measurement(get_request_json_return_value=maintainability)
        self.assert_measurement(response, parse_error="Sigrid duplication rating for system 'System' not found")

    async def test_historic_ratings_without_duplication_rating(self):
        """Test that an error is reported when the most recent historic rating has no duplication rating."""
        maintainability = {
            "system": "system",
            "allRatings": [{"maintainability": 4.96, "maintainabilityDate": "2022-02-06"}],
        }
        response = await self.collect_measurement(get_request_json_return_value=maintainability)
        self.assert_measurement(response, parse_error="Sigrid duplication rating for system 'System' not found")

    async def test_duplication_that_sigrid_did_not_rate(self):
        """Test that a current rating of 0 stars is reported as not rated, also when the system has historic ratings.

        A rating of 0 stars is outside the range of star ratings, and the historic ratings say nothing about how
        Sigrid rates the duplication of the system now.
        """
        maintainability = dict(self.MAINTAINABILITY_JSON, duplication=0.0)
        response = await self.collect_measurement(get_request_json_return_value=maintainability)
        self.assert_measurement(response, parse_error="Sigrid duplication rating for system 'System' not found")
