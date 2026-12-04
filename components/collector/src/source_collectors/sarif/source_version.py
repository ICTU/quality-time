"""SARIF JSON source version collector."""

from typing import TYPE_CHECKING, cast

from base_collectors import JSONFileSourceCollector, VersionCollector
from collector_utilities.exceptions import CollectorError
from collector_utilities.type import JSONDict

if TYPE_CHECKING:
    from collections.abc import Sequence

    from packaging.version import Version

    from model import SourceResponses


class SARIFJSONSourceVersion(JSONFileSourceCollector, VersionCollector):
    """SARIF collector for the version of the analysis tool that produced the SARIF report."""

    async def _parse_source_response_versions(self, responses: SourceResponses) -> Sequence[Version]:
        """Override to parse the tool versions from all runs in all responses, so the tool can be selected."""
        runs = await self._runs(responses)
        if not runs:
            message = "The SARIF report contains no runs."
            raise CollectorError(message)
        tool_names: dict[str, str] = {}  # Map normalized tool names to the tool names as found in the report
        for name, _ in runs:
            tool_names.setdefault(self._normalize(name), name)
        tool = self._select_tool(tool_names)
        version_strings = [version for name, version in runs if self._normalize(name) == tool and version]
        if not version_strings:
            message = f"The SARIF report contains no version for tool '{tool_names[tool]}'."
            raise CollectorError(message)
        return [self._parse_version_string(version_string) for version_string in version_strings]

    @staticmethod
    async def _runs(responses: SourceResponses) -> list[tuple[str, str]]:
        """Return the tool name and version string of each run in the responses."""
        runs = []
        for response in responses:
            json = cast(JSONDict, await response.json(content_type=None))
            for run in json.get("runs") or []:
                driver = run["tool"]["driver"]
                version = driver.get("semanticVersion") or driver.get("version") or driver.get("dottedQuadFileVersion")
                runs.append((driver["name"], version or ""))
        return runs

    def _select_tool(self, tool_names: dict[str, str]) -> str:
        """Return the normalized name of the tool selected by the tool name parameter or the only tool present."""
        names_found = ", ".join(sorted(tool_names.values()))
        if tool_name := str(self._parameter("tool_name")).strip():
            if (tool := self._normalize(tool_name)) not in tool_names:
                message = f"The SARIF report contains no runs of tool '{tool_name}'. Tools found: {names_found}."
                raise CollectorError(message)
            return tool
        if len(tool_names) > 1:
            message = (
                f"The SARIF report contains runs of multiple tools ({names_found}). "
                "Use the 'Tool name' parameter to select one."
            )
            raise CollectorError(message)
        return next(iter(tool_names))

    @staticmethod
    def _normalize(tool_name: str) -> str:
        """Normalize the tool name so tool names can be matched ignoring case and surrounding whitespace."""
        return tool_name.strip().casefold()
