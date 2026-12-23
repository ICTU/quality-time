"""Sigrid unit test base classes."""

from typing import TYPE_CHECKING

from tests.source_collectors.source_collector_test_case import SourceCollectorTestCase

API = "https://sigrid/rest/analysis-results/api/v1"


class SigridTestCase(SourceCollectorTestCase):
    """Base class for testing Sigrid collectors."""

    SOURCE_TYPE = "sigrid"

    # The response of the system-level maintainability endpoint, which reports the current ratings of the system
    # itself, with the historic ratings in a list.
    MAINTAINABILITY_JSON = frozendict(
        {
            "customer": "customer",
            "system": "system",
            "maintainability": 4.899287980490165,
            "componentIndependence": 5.5,
            "componentEntanglement": 0.0,
            "duplication": 4.3470119945957495,
            "moduleCoupling": 5.5,
            "unitComplexity": 4.39696937934205,
            "unitInterfacing": 3.8470119945957495,
            "unitSize": 4.44468885204366,
            "volumeInLoc": 1879,
            "maintainabilityDate": "2026-12-08",
            "allRatings": [
                {"maintainability": 4.880211785990587, "maintainabilityDate": "2026-12-01", "duplication": 1.0},
            ],
        }
    )

    # The response format that the Sigrid API documentation documents, as returned by the portfolio-level endpoint,
    # where the systems are nested in a list and only the historic ratings have the system properties.
    DOCUMENTED_MAINTAINABILITY_JSON = frozendict(
        {
            "customer": "customer",
            "systems": [
                {
                    "system": "system",
                    "customer": "customer",
                    "maintainability": 5.24,
                    "maintainabilityDate": "2022-02-08",
                    "allRatings": [
                        {
                            "maintainability": 4.96,
                            "maintainabilityDate": "2022-02-06",
                            "duplication": 3.8219019076088467,
                        },
                        {
                            "maintainability": 4.12,
                            "maintainabilityDate": "2021-12-24",
                            "duplication": 1.0,
                        },
                    ],
                },
            ],
        }
    )

    def setUp(self):
        """Extend to set the customer and system that the collectors under test report on."""
        super().setUp()
        self.set_source_parameter("customer", "Customer")
        self.set_source_parameter("system", "System")


class SigridMaintainabilityRatingTestCase(SigridTestCase):
    """Base class for testing the collectors of the ratings that the Sigrid maintainability endpoint reports."""

    RATING = ""  # Subclass responsibility: the key of the rating in the response of the maintainability endpoint
    RATING_NAME = ""  # Subclass responsibility: the name of the rating, as used in error messages

    def maintainability_json(self, rating: float | str) -> dict:
        """Return a response of the maintainability endpoint, with the given rating for the system under test."""
        return dict(self.MAINTAINABILITY_JSON, **{self.RATING: rating})

    def not_rated_error(self) -> str:
        """Return the error message that Quality-time reports when Sigrid did not rate the system."""
        return f"Sigrid {self.RATING_NAME} rating for system 'System' not found"


class CommonSigridMaintainabilityRatingTestsMixin(
    SigridMaintainabilityRatingTestCase if TYPE_CHECKING else object,  # type: ignore[misc]
):
    """Unit tests that should succeed for each of the ratings that the Sigrid maintainability endpoint reports."""

    async def test_customer_and_system_are_lower_cased_and_quoted(self):
        """Test that the customer and system name are lower cased and quoted, as the Sigrid API expects."""
        self.set_source_parameter("system", "My System")
        response = await self.collect_measurement(get_request_json_return_value=self.maintainability_json(4.2))
        self.assert_measurement(response, value="4.2", api_url=f"{API}/maintainability/customer/my+system")

    async def test_system_without_ratings(self):
        """Test that an error is reported when Sigrid does not know the system."""
        response = await self.collect_measurement(get_request_json_return_value={"customer": "customer", "systems": []})
        self.assert_measurement(response, parse_error=self.not_rated_error())

    async def test_system_without_rating(self):
        """Test that an error is reported when the system has neither a current nor a historic rating."""
        response = await self.collect_measurement(get_request_json_return_value={"system": "system", "allRatings": []})
        self.assert_measurement(response, parse_error=self.not_rated_error())

    async def test_historic_ratings_without_rating(self):
        """Test that an error is reported when the most recent historic ratings do not have the rating either."""
        maintainability = {"system": "system", "allRatings": [{"maintainabilityDate": "2022-02-06"}]}
        response = await self.collect_measurement(get_request_json_return_value=maintainability)
        self.assert_measurement(response, parse_error=self.not_rated_error())

    async def test_rating_from_most_recent_historic_ratings(self):
        """Test that the rating is taken from the most recent historic ratings, if the system itself has none."""
        maintainability = {
            "system": "system",
            "allRatings": [
                {"maintainabilityDate": "2022-02-06", self.RATING: 4.2},
                {"maintainabilityDate": "2021-12-24", self.RATING: 1.0},
            ],
        }
        response = await self.collect_measurement(get_request_json_return_value=maintainability)
        self.assert_measurement(response, value="4.2")

    async def test_aspect_that_sigrid_did_not_rate(self):
        """Test that a current rating of 0 stars is reported as not rated, also when the system has historic ratings.

        A rating of 0 stars is outside the range of star ratings, and the historic ratings say nothing about how
        Sigrid rates the system now.
        """
        response = await self.collect_measurement(get_request_json_return_value=self.maintainability_json(0.0))
        self.assert_measurement(response, parse_error=self.not_rated_error())

    async def test_lowest_and_highest_rating(self):
        """Test that the lowest and highest star ratings are reported, as they are valid ratings."""
        for rating in ("0.5", "5.5"):
            with self.subTest(rating=rating):
                maintainability = self.maintainability_json(float(rating))
                response = await self.collect_measurement(get_request_json_return_value=maintainability)
                self.assert_measurement(response, value=rating)

    async def test_rating_above_the_highest_rating(self):
        """Test that a rating above the highest star rating is reported as not rated."""
        response = await self.collect_measurement(get_request_json_return_value=self.maintainability_json(6.0))
        self.assert_measurement(response, parse_error=self.not_rated_error())

    async def test_non_numeric_rating(self):
        """Test that an error is reported when the rating is not a number."""
        response = await self.collect_measurement(get_request_json_return_value=self.maintainability_json("N/A"))
        self.assert_measurement(response, parse_error=self.not_rated_error())

    async def test_private_token_is_passed_as_bearer_token(self):
        """Test that the private token is passed in the Authorization header."""
        self.set_source_parameter("private_token", "token")
        _, get, _ = await self.collect_measurement_and_mocks(
            get_request_json_return_value=self.maintainability_json(4.2),
        )
        self.assertEqual({"Authorization": "Bearer token"}, get.call_args.kwargs["headers"])
