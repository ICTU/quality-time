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

    async def test_rule_id_without_rules(self):
        """Test that results that refer to rules by id are accepted if the run has no rules metadata."""
        sarif_json = self.sarif_json(rules=[], results=[self.result(ruleId="CVE-2019-18276")])
        measurement = await self.collect_measurement(get_request_json_return_value=sarif_json)
        self.assert_measurement(
            measurement, value="1", entities=[self.entity("CVE-2019-18276", rule="", description="")]
        )

    async def test_hierarchical_rule_id(self):
        """Test that the leading components of a hierarchical rule id are used to look up the rule."""
        rules = [self.rule("CA2101"), self.rule("CA5350")]
        sarif_json = self.sarif_json(rules=rules, results=[self.result(ruleId="CA5350/md5")])
        measurement = await self.collect_measurement(get_request_json_return_value=sarif_json)
        self.assert_measurement(measurement, value="1", entities=[self.entity("CA5350/md5", rule="CA5350")])

    async def test_most_specific_rule_id(self):
        """Test that the rule with the most specific id is used if multiple rules match a hierarchical rule id."""
        rules = [self.rule("CA5350"), self.rule("CA5350/md5")]
        sarif_json = self.sarif_json(rules=rules, results=[self.result(ruleId="CA5350/md5")])
        measurement = await self.collect_measurement(get_request_json_return_value=sarif_json)
        self.assert_measurement(measurement, value="1", entities=[self.entity("CA5350/md5", rule="CA5350/md5")])

    async def test_rule_index_takes_precedence_over_rule_id(self):
        """Test that the rule index is used to look up the rule, because rule ids need not be unique."""
        rules = [self.rule("CA1711", "Suffix not allowed"), self.rule("CA1711", "Suffix has alternative")]
        sarif_json = self.sarif_json(rules=rules, results=[self.result(ruleId="CA1711", ruleIndex=1)])
        measurement = await self.collect_measurement(get_request_json_return_value=sarif_json)
        self.assert_measurement(measurement, value="1", entities=[self.entity("CA1711", rule="Suffix has alternative")])

    async def test_rule_reference(self):
        """Test that the rule can be looked up via the rule reference object."""
        rules = [self.rule("CA2101"), self.rule("CA5350")]
        sarif_json = self.sarif_json(rules=rules, results=[self.result(rule={"id": "CA5350", "index": 1})])
        measurement = await self.collect_measurement(get_request_json_return_value=sarif_json)
        self.assert_measurement(measurement, value="1", entities=[self.entity("CA5350", rule="CA5350")])

    async def test_rule_reference_to_extension(self):
        """Test that the rule index is not used to look up the rule in the driver if the rule is in an extension."""
        rules = [self.rule("CA2101"), self.rule("CA5350")]
        result = self.result(ruleId="EXT001", rule={"index": 1, "toolComponent": {"index": 0}})
        sarif_json = self.sarif_json(rules=rules, results=[result])
        measurement = await self.collect_measurement(get_request_json_return_value=sarif_json)
        self.assert_measurement(measurement, value="1", entities=[self.entity("EXT001", rule="", description="")])

    async def test_invalid_rule_index(self):
        """Test that an invalid rule index is ignored and the rule id is used instead."""
        sarif_json = self.sarif_json(rules=[], results=[self.result(ruleId="CA5350", ruleIndex=0)])
        measurement = await self.collect_measurement(get_request_json_return_value=sarif_json)
        self.assert_measurement(measurement, value="1", entities=[self.entity("CA5350", rule="", description="")])

    async def test_rule_without_descriptions(self):
        """Test that rule descriptions are optional."""
        sarif_json = self.sarif_json(rules=[{"id": "CA5350"}], results=[self.result(ruleIndex=0)])
        measurement = await self.collect_measurement(get_request_json_return_value=sarif_json)
        self.assert_measurement(measurement, value="1", entities=[self.entity("CA5350", rule="", description="")])

    async def test_level_defaults_to_warning(self):
        """Test that the level of a result defaults to warning."""
        sarif_json = self.sarif_json(rules=[self.rule("CA5350")], results=[self.result(level=None, ruleIndex=0)])
        measurement = await self.collect_measurement(get_request_json_return_value=sarif_json)
        self.assert_measurement(measurement, value="1", entities=[self.entity("CA5350", rule="CA5350")])

    async def test_level_defaults_to_rule_default_level(self):
        """Test that the level of a result defaults to the default level of the rule."""
        rule = self.rule("CA5350") | {"defaultConfiguration": {"level": "error"}}
        sarif_json = self.sarif_json(rules=[rule], results=[self.result(level=None, ruleIndex=0)])
        measurement = await self.collect_measurement(get_request_json_return_value=sarif_json)
        self.assert_measurement(measurement, value="1", entities=[self.entity("CA5350", rule="CA5350", level="error")])

    async def test_level_defaults_to_none_if_kind_is_not_fail(self):
        """Test that the level of a result defaults to none if the kind of the result is not fail."""
        result = self.result(level=None, kind="informational", ruleIndex=0)
        sarif_json = self.sarif_json(rules=[self.rule("CA5350")], results=[result])
        measurement = await self.collect_measurement(get_request_json_return_value=sarif_json)
        self.assert_measurement(measurement, value="1", entities=[self.entity("CA5350", rule="CA5350", level="none")])

    @staticmethod
    def rule(rule_id: str, short_description: str = "") -> dict:
        """Create a SARIF rule descriptor."""
        return {
            "id": rule_id,
            "shortDescription": {"text": short_description or rule_id},
            "fullDescription": {"text": "Description"},
        }

    @staticmethod
    def result(level: str | None = "warning", **attributes) -> dict:
        """Create a SARIF result. Pass level=None to create a result without level."""
        location = {"physicalLocation": {"artifactLocation": {"uri": "file.py"}}}
        result = {"message": {"text": "Message"}, "locations": [location], **attributes}
        return result if level is None else result | {"level": level}

    @staticmethod
    def sarif_json(rules: list[dict], results: list[dict]) -> dict:
        """Create a SARIF JSON with one run."""
        return {"runs": [{"tool": {"driver": {"name": "Tool", "rules": rules}}, "results": results}]}

    @staticmethod
    def entity(rule_id: str, rule: str, description: str = "Description", level: str = "warning") -> dict[str, str]:
        """Create the expected entity."""
        return {
            "key": f"{rule_id.replace('/', '-')}@file_py",
            "message": "Message",
            "level": level,
            "locations": "file.py",
            "rule": rule,
            "description": description,
            "url": "",
        }

    async def test_no_rules_and_no_results(self):
        """Test that a run without rules and results, as Grype writes when there are no findings, is accepted."""
        sarif_json = {"runs": [{"tool": {"driver": {"name": "Grype"}}}]}
        measurement = await self.collect_measurement(get_request_json_return_value=sarif_json)
        self.assert_measurement(measurement, value="0", entities=[])
