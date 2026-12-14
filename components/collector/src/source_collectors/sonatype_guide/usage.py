"""Sonatype Guide usage collector."""

from datetime import UTC, timedelta
from decimal import Decimal
from math import ceil
from typing import cast

from shared.utils.date_time import now

from base_collectors import TokenAuthenticationSourceCollector
from collector_utilities.type import URL
from model import Entities, Entity, SourceMeasurement, SourceResponses


class SonatypeGuideUsage(TokenAuthenticationSourceCollector):
    """Collector to get the number of credits used in the look back period."""

    AUTH_PREFIX = "Bearer "
    API_URL = "https://api.guide.sonatype.com"
    LANDING_URL = "https://guide.sonatype.com"

    async def _api_url(self) -> URL:
        """Override to return the cumulative usage API with the look back period."""
        # Use the UTC date, assuming Sonatype Guide uses UTC dates, so the look back period doesn't shift a day when the
        # local date differs from the UTC date
        end_date = now().astimezone(UTC).date()
        start_date = end_date - timedelta(days=int(cast(str, self._parameter("lookback_days"))) - 1)
        return URL(f"{self.API_URL}/usage/cumulative?startDate={start_date.isoformat()}&endDate={end_date.isoformat()}")

    async def _landing_url(self, responses: SourceResponses) -> URL:
        """Override to return the Sonatype Guide website."""
        return URL(self.LANDING_URL)

    async def _parse_source_responses(self, responses: SourceResponses) -> SourceMeasurement:
        """Override to parse the total number of credits used, rounded up, and the daily usage."""
        usage = await responses[0].json()
        credits_used = Decimal(str(usage["totalCreditsUsed"] or 0))
        entities = Entities(
            Entity(
                key=day["date"],
                date=day["date"],
                daily_usage=str(day["dailyUsage"]),
                cumulative_usage=str(day["cumulativeUsage"]),
                peak_day=str(day["dailyUsage"] == usage.get("peakDay")),
            )
            for day in usage.get("dailyUsage", [])
            if day["dailyUsage"] is not None  # Sonatype Guide returns null for dates without data
        )
        return SourceMeasurement(value=str(ceil(credits_used)), entities=entities)
