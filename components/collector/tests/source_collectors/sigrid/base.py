"""Sigrid unit test base classes."""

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
