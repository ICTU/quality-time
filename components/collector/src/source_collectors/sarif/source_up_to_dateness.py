"""SARIF JSON source up-to-dateness collector."""

from typing import TYPE_CHECKING

from shared.utils.date_time import parse_datetime

from base_collectors import JSONFileSourceCollector, TimePassedCollector
from collector_utilities.exceptions import CollectorError

if TYPE_CHECKING:
    from datetime import datetime

    from collector_utilities.type import Response


class SARIFJSONSourceUpToDateness(JSONFileSourceCollector, TimePassedCollector):
    """SARIF JSON collector for source up-to-dateness."""

    async def _parse_source_response_date_time(self, response: Response) -> datetime:
        """Override to parse the date of the oldest run in the SARIF JSON."""
        json = await response.json(content_type=None)
        run_date_times = [
            run_date_time for run in json.get("runs") or [] if (run_date_time := self._run_date_time(run))
        ]
        if not run_date_times:
            message = (
                "The SARIF file has no invocation start or end time. See the Quality-time documentation of the SARIF "
                "source, on how to add it."
            )
            raise CollectorError(message)
        return min(run_date_times)

    @staticmethod
    def _run_date_time(run: dict) -> datetime | None:
        """Return the most recent invocation end time, or start time if absent, of the run."""
        date_times = [
            parse_datetime(timestamp)
            for invocation in run.get("invocations") or []
            if (timestamp := invocation.get("endTimeUtc") or invocation.get("startTimeUtc"))
        ]
        return max(date_times, default=None)
