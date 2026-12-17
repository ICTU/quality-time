"""Unit tests for the Sonatype Guide usage collector."""

from datetime import datetime, timedelta, timezone
from unittest.mock import patch

from dateutil.tz import tzlocal

from tests.source_collectors.source_collector_test_case import SourceCollectorTestCase

CUMULATIVE_USAGE_JSON = {
    "dailyUsage": [
        {"date": "2026-12-12", "dailyUsage": 2398.8, "cumulativeUsage": 2398.8},
        {"date": "2026-12-13", "dailyUsage": 2516.6, "cumulativeUsage": 4915.4},
        {"date": "2026-12-14", "dailyUsage": 1477.1, "cumulativeUsage": 6392.5},
    ],
    "totalCreditsUsed": 6392.5,
    "dailyAverage": 2130.83,
    "peakDay": 2516.6,
    "creditLimit": 100000.0,
}


@patch("source_collectors.sonatype_guide.usage.now", lambda: datetime(2026, 12, 14, 17, 30, tzinfo=tzlocal()))
class SonatypeGuideUsageTest(SourceCollectorTestCase):
    """Unit tests for the Sonatype Guide usage collector."""

    SOURCE_TYPE = "sonatype_guide"
    METRIC_TYPE = "usage"

    def setUp(self):
        """Extend to set the source parameters."""
        super().setUp()
        self.set_source_parameter("private_token", "sonatype_pat_token")
        self.set_source_parameter("lookback_days", "3")

    @staticmethod
    def entity(date: str, daily_usage: str, cumulative_usage: str, peak_day: bool = False) -> dict[str, str]:
        """Return an expected entity."""
        return {
            "key": date,
            "date": date,
            "daily_usage": daily_usage,
            "cumulative_usage": cumulative_usage,
            "peak_day": str(peak_day),
        }

    async def test_usage(self):
        """Test that the number of credits used is returned, rounded up, with the daily usage as entities."""
        measurement, get, _ = await self.collect_measurement_and_mocks(
            get_request_json_return_value=CUMULATIVE_USAGE_JSON
        )
        api_url = "https://api.guide.sonatype.com/usage/cumulative?startDate=2026-12-12&endDate=2026-12-14"
        entities = [
            self.entity("2026-12-12", "2398.8", "2398.8"),
            self.entity("2026-12-13", "2516.6", "4915.4", peak_day=True),
            self.entity("2026-12-14", "1477.1", "6392.5"),
        ]
        self.assert_measurement(
            measurement, value="6393", entities=entities, api_url=api_url, landing_url="https://guide.sonatype.com"
        )
        self.assertEqual("Bearer sonatype_pat_token", get.call_args.kwargs["headers"]["Authorization"])

    async def test_dates_without_data_are_ignored(self):
        """Test that dates without usage data, such as dates in the future, are not returned as entities."""
        usage = {
            "dailyUsage": [
                {"date": "2026-12-14", "dailyUsage": 1477.1, "cumulativeUsage": 1477.1},
                {"date": "2026-12-15", "dailyUsage": None, "cumulativeUsage": None},
            ],
            "totalCreditsUsed": 1477.1,
            "peakDay": 1477.1,
        }
        measurement = await self.collect_measurement(get_request_json_return_value=usage)
        entities = [self.entity("2026-12-14", "1477.1", "1477.1", peak_day=True)]
        self.assert_measurement(measurement, value="1478", entities=entities)

    async def test_whole_number_of_credits_is_not_rounded_up(self):
        """Test that a whole number of credits is not rounded up."""
        measurement = await self.collect_measurement(get_request_json_return_value={"totalCreditsUsed": 100.0})
        self.assert_measurement(measurement, value="100")

    async def test_no_usage(self):
        """Test that zero is returned when no credits have been used."""
        measurement = await self.collect_measurement(get_request_json_return_value={"totalCreditsUsed": 0})
        self.assert_measurement(measurement, value="0")

    async def test_null_usage(self):
        """Test that zero is returned when the credits used are null."""
        measurement = await self.collect_measurement(get_request_json_return_value={"totalCreditsUsed": None})
        self.assert_measurement(measurement, value="0")

    @patch(
        "source_collectors.sonatype_guide.usage.now",
        lambda: datetime(2026, 12, 15, 0, 30, tzinfo=timezone(timedelta(hours=1))),
    )
    async def test_utc_date(self):
        """Test that the UTC date is used to determine the look back period."""
        measurement = await self.collect_measurement(get_request_json_return_value=CUMULATIVE_USAGE_JSON)
        api_url = "https://api.guide.sonatype.com/usage/cumulative?startDate=2026-12-12&endDate=2026-12-14"
        self.assert_measurement(measurement, api_url=api_url)
