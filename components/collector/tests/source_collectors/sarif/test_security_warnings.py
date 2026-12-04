"""Unit tests for the SARIF JSON security warnings collector."""

from .base import SARIFJSONTestCase


class SARIFJSONSecurityWarningsTest(SARIFJSONTestCase):
    """Unit tests for the security warning metric."""

    METRIC_TYPE = "security_warnings"

    async def test_warnings(self):
        """Test the number of security warnings."""
        run = self.VULNERABILITIES_JSON["runs"][0]
        rule = run["tool"]["driver"]["rules"][0]
        results = run["results"]
        expected_entities = [
            {
                "key": "CVE-2019-18276@docker_io-ictu-quality-time_database",
                "message": results[0]["message"]["text"],
                "level": results[0]["level"],
                "locations": results[0]["locations"][0]["physicalLocation"]["artifactLocation"]["uri"],
                "rule": rule["shortDescription"]["text"],
                "description": rule["fullDescription"]["text"],
                "url": rule["helpUri"],
            },
            {
                "key": "CVE-2019-18276@docker_io-ictu-quality-time_server",
                "message": results[1]["message"]["text"],
                "level": results[1]["level"],
                "locations": results[1]["locations"][0]["physicalLocation"]["artifactLocation"]["uri"],
                "rule": rule["shortDescription"]["text"],
                "description": rule["fullDescription"]["text"],
                "url": rule["helpUri"],
            },
        ]
        measurement = await self.collect_measurement(get_request_json_return_value=self.VULNERABILITIES_JSON)
        self.assert_measurement(measurement, value="2", entities=expected_entities)

    async def test_warning_levels(self):
        """Test the number of security warnings when specifying a level."""
        run = self.VULNERABILITIES_JSON["runs"][0]
        rule = run["tool"]["driver"]["rules"][0]
        result = run["results"][0]
        self.set_source_parameter("levels", ["warning", "error"])
        expected_entities = [
            {
                "key": "CVE-2019-18276@docker_io-ictu-quality-time_database",
                "message": result["message"]["text"],
                "level": result["level"],
                "locations": result["locations"][0]["physicalLocation"]["artifactLocation"]["uri"],
                "rule": rule["shortDescription"]["text"],
                "description": rule["fullDescription"]["text"],
                "url": rule["helpUri"],
            },
        ]
        measurement = await self.collect_measurement(get_request_json_return_value=self.VULNERABILITIES_JSON)
        self.assert_measurement(measurement, value="1", entities=expected_entities)
