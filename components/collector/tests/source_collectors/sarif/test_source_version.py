"""Unit tests for the SARIF JSON source version collector."""

import json

from tests.source_collectors.source_collector_test_case import SourceCollectorTestCase


class SARIFJSONSourceVersionTest(SourceCollectorTestCase):
    """Unit tests for the SARIF JSON source version collector."""

    SOURCE_TYPE = "sarif_json"
    METRIC_TYPE = "source_version"

    @staticmethod
    def sarif(*drivers: dict[str, str]) -> dict:
        """Return a SARIF report with one run per tool driver."""
        return {"version": "2.1.0", "runs": [{"tool": {"driver": driver}, "results": []} for driver in drivers]}

    async def collect_zipped_sarif(self, *sarifs: dict):
        """Collect the measurement from a zip archive with one file per SARIF report."""
        self.set_source_parameter("url", "https://example.org/sarif.zip")
        zipfile = self.zipped_report(
            *[(f"report{index}.json", json.dumps(sarif)) for index, sarif in enumerate(sarifs)]
        )
        return await self.collect_measurement(get_request_content=zipfile)

    async def test_version(self):
        """Test that the version of the tool is returned."""
        sarif = self.sarif({"name": "Grype", "version": "0.86.1"})
        measurement = await self.collect_measurement(get_request_json_return_value=sarif)
        self.assert_measurement(measurement, value="0.86.1")

    async def test_semantic_version_is_preferred(self):
        """Test that the semantic version is preferred over the version."""
        sarif = self.sarif({"name": "Grype", "semanticVersion": "0.86.1", "version": "0.86"})
        measurement = await self.collect_measurement(get_request_json_return_value=sarif)
        self.assert_measurement(measurement, value="0.86.1")

    async def test_dotted_quad_file_version(self):
        """Test that the dotted quad file version is used if the tool has no other version."""
        sarif = self.sarif({"name": "Tool", "dottedQuadFileVersion": "1.2.3.4"})
        measurement = await self.collect_measurement(get_request_json_return_value=sarif)
        self.assert_measurement(measurement, value="1.2.3.4")

    async def test_sarif_version_is_not_reported(self):
        """Test that the version of the SARIF format is not reported."""
        sarif = self.sarif({"name": "Grype"})
        measurement = await self.collect_measurement(get_request_json_return_value=sarif)
        self.assert_measurement(measurement, parse_error="The SARIF report contains no version for tool 'Grype'.")

    async def test_version_with_leading_v(self):
        """Test that a leading v in the version is accepted."""
        sarif = self.sarif({"name": "Grype", "version": "v0.86.1"})
        measurement = await self.collect_measurement(get_request_json_return_value=sarif)
        self.assert_measurement(measurement, value="0.86.1")

    async def test_lowest_version_of_one_tool(self):
        """Test that the lowest version is returned if the report contains multiple runs of one tool."""
        sarif = self.sarif({"name": "Grype", "version": "0.86.1"}, {"name": "Grype", "version": "0.85.0"})
        measurement = await self.collect_measurement(get_request_json_return_value=sarif)
        self.assert_measurement(measurement, value="0.85.0")

    async def test_lowest_version_of_one_tool_in_zip(self):
        """Test that the lowest version is returned if a zip contains multiple reports of one tool."""
        measurement = await self.collect_zipped_sarif(
            self.sarif({"name": "Grype", "version": "0.86.1"}),
            self.sarif({"name": "grype", "version": "0.85.0"}),
        )
        self.assert_measurement(measurement, value="0.85.0")

    async def test_multiple_tools_without_tool_name(self):
        """Test that a parse error is returned if the report contains multiple tools and no tool name is given."""
        sarif = self.sarif({"name": "Trivy", "version": "0.58.0"}, {"name": "Grype", "version": "0.86.1"})
        measurement = await self.collect_measurement(get_request_json_return_value=sarif)
        self.assert_measurement(
            measurement,
            parse_error="The SARIF report contains runs of multiple tools (Grype, Trivy). "
            "Use the 'Tool name' parameter to select one.",
        )

    async def test_multiple_tools_with_tool_name(self):
        """Test that the version of the selected tool is returned, ignoring case and surrounding whitespace."""
        self.set_source_parameter("tool_name", " trivy ")
        sarif = self.sarif({"name": "Grype", "version": "0.86.1"}, {"name": "Trivy", "version": "0.58.0"})
        measurement = await self.collect_measurement(get_request_json_return_value=sarif)
        self.assert_measurement(measurement, value="0.58.0")

    async def test_tool_name_without_matching_runs(self):
        """Test that a parse error is returned if the tool name does not match any run."""
        self.set_source_parameter("tool_name", "Semgrep")
        sarif = self.sarif({"name": "Grype", "version": "0.86.1"}, {"name": "Trivy", "version": "0.58.0"})
        measurement = await self.collect_measurement(get_request_json_return_value=sarif)
        self.assert_measurement(
            measurement,
            parse_error="The SARIF report contains no runs of tool 'Semgrep'. Tools found: Grype, Trivy.",
        )

    async def test_tool_name_with_different_tools_in_zip(self):
        """Test that reports of other tools in a zip are ignored if a tool name is given."""
        self.set_source_parameter("tool_name", "Grype")
        measurement = await self.collect_zipped_sarif(
            self.sarif({"name": "Grype", "version": "0.86.1"}),
            self.sarif({"name": "Trivy", "version": "0.58.0"}),
        )
        self.assert_measurement(measurement, value="0.86.1")

    async def test_run_without_version(self):
        """Test that runs without version are ignored."""
        sarif = self.sarif({"name": "Grype"}, {"name": "Grype", "version": "0.86.1"})
        measurement = await self.collect_measurement(get_request_json_return_value=sarif)
        self.assert_measurement(measurement, value="0.86.1")

    async def test_no_runs(self):
        """Test that a parse error is returned if the report contains no runs."""
        for runs in (None, []):
            with self.subTest(runs=runs):
                sarif = {"version": "2.1.0", "runs": runs}
                measurement = await self.collect_measurement(get_request_json_return_value=sarif)
                self.assert_measurement(measurement, parse_error="The SARIF report contains no runs.")

    async def test_invalid_version_without_pattern(self):
        """Test that an invalid version without version number pattern results in a parse error."""
        sarif = self.sarif({"name": "Tool", "version": "0.86.0 (build abc123)"})
        measurement = await self.collect_measurement(get_request_json_return_value=sarif)
        self.assert_measurement(measurement, parse_error="Invalid version")

    async def test_invalid_version_with_pattern(self):
        """Test that the version number pattern is used to extract a valid version from an invalid version."""
        self.set_source_parameter("version_number_pattern", r"\d+(\.\d+)*")
        sarif = self.sarif({"name": "Tool", "version": "0.86.0 (build abc123)"})
        measurement = await self.collect_measurement(get_request_json_return_value=sarif)
        self.assert_measurement(measurement, value="0.86.0")
