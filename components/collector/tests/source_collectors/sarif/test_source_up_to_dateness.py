"""Unit tests for the SARIF JSON source up-to-dateness collector."""

import json

from shared.utils.date_time import parse_datetime

from collector_utilities.date_time import days_ago

from .base import SARIFJSONTestCase


class SARIFJSONSourceUpToDatenessTest(SARIFJSONTestCase):
    """Unit tests for the source up-to-dateness metric."""

    METRIC_TYPE = "source_up_to_dateness"
    OLD = "2025-01-01T10:00:00Z"
    NEW = "2025-02-01T10:00:00Z"
    NO_TIMESTAMP_ERROR = "The SARIF file has no invocation start or end time"

    def sarif_json(self, *invocations_per_run: list[dict]) -> dict:
        """Return a SARIF JSON with one run per list of invocations."""
        run = self.VULNERABILITIES_JSON["runs"][0]
        return {"runs": [run | {"invocations": invocations} for invocations in invocations_per_run]}

    @staticmethod
    def expected_value(timestamp: str) -> str:
        """Return the expected measurement value."""
        return str(days_ago(parse_datetime(timestamp)))

    async def test_end_time(self):
        """Test that the end time of the invocation is used."""
        sarif_json = self.sarif_json([{"startTimeUtc": self.OLD, "endTimeUtc": self.NEW}])
        measurement = await self.collect_measurement(get_request_json_return_value=sarif_json)
        self.assert_measurement(measurement, value=self.expected_value(self.NEW))

    async def test_start_time(self):
        """Test that the start time of the invocation is used if the end time is missing."""
        sarif_json = self.sarif_json([{"startTimeUtc": self.OLD}])
        measurement = await self.collect_measurement(get_request_json_return_value=sarif_json)
        self.assert_measurement(measurement, value=self.expected_value(self.OLD))

    async def test_multiple_invocations(self):
        """Test that the most recent invocation of a run is used."""
        sarif_json = self.sarif_json([{"endTimeUtc": self.OLD}, {"endTimeUtc": self.NEW}])
        measurement = await self.collect_measurement(get_request_json_return_value=sarif_json)
        self.assert_measurement(measurement, value=self.expected_value(self.NEW))

    async def test_multiple_runs(self):
        """Test that the oldest run is used."""
        sarif_json = self.sarif_json([{"endTimeUtc": self.NEW}], [{"endTimeUtc": self.OLD}])
        measurement = await self.collect_measurement(get_request_json_return_value=sarif_json)
        self.assert_measurement(measurement, value=self.expected_value(self.OLD))

    async def test_run_without_timestamp(self):
        """Test that runs without timestamp are ignored."""
        sarif_json = self.sarif_json([{"endTimeUtc": self.NEW}], [{"executionSuccessful": True}], [])
        measurement = await self.collect_measurement(get_request_json_return_value=sarif_json)
        self.assert_measurement(measurement, value=self.expected_value(self.NEW))

    async def test_no_invocations(self):
        """Test that an error is reported if the runs have no invocations."""
        measurement = await self.collect_measurement(get_request_json_return_value=self.VULNERABILITIES_JSON)
        self.assert_measurement(measurement, parse_error=self.NO_TIMESTAMP_ERROR)

    async def test_no_runs(self):
        """Test that an error is reported if there are no runs."""
        for runs in (None, []):
            with self.subTest(runs=runs):
                measurement = await self.collect_measurement(get_request_json_return_value={"runs": runs})
                self.assert_measurement(measurement, parse_error=self.NO_TIMESTAMP_ERROR)

    async def test_invalid_timestamp(self):
        """Test that an error is reported if the timestamp can't be parsed."""
        sarif_json = self.sarif_json([{"endTimeUtc": "not a timestamp"}])
        measurement = await self.collect_measurement(get_request_json_return_value=sarif_json)
        self.assert_measurement(measurement, parse_error="ParserError")

    async def test_zipped_reports(self):
        """Test that the oldest report in a zip file is used."""
        self.set_source_parameter("url", "sarif.zip")
        zipfile = self.zipped_report(
            ("new.json", json.dumps(self.sarif_json([{"endTimeUtc": self.NEW}]))),
            ("old.json", json.dumps(self.sarif_json([{"endTimeUtc": self.OLD}]))),
        )
        measurement = await self.collect_measurement(get_request_content=zipfile)
        self.assert_measurement(measurement, value=self.expected_value(self.OLD))
