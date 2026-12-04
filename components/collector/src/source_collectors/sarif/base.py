"""SARIF JSON collector."""

from typing import cast

from base_collectors import JSONFileSourceCollector
from collector_utilities.type import JSON, JSONDict
from model import Entities, Entity


class SARIFJSONBase(JSONFileSourceCollector):
    """Base class for collectors that read SARIF JSON files."""

    def _parse_json(self, json: JSON, filename: str) -> Entities:
        """Override to parse the analysis results from the SARIF JSON."""
        entities = Entities()
        runs = cast(JSONDict, json).get("runs", [])
        for run in runs:
            rules = run["tool"]["driver"].get("rules", [])
            for result in run.get("results", []):
                rule = self._lookup_violated_rule(result, rules)
                locations = [
                    location["physicalLocation"]["artifactLocation"]["uri"] for location in result["locations"]
                ]
                rule_id = result.get("ruleId", rule["id"])
                entities.append(
                    Entity(
                        key=f"{rule_id}@{','.join(locations)}",
                        message=result["message"]["text"],
                        level=self._level(result, rule),
                        locations=", ".join(locations),
                        rule=rule.get("shortDescription", {}).get("text", ""),
                        description=rule.get("fullDescription", {}).get("text", ""),
                        url=rule.get("helpUri", ""),
                    ),
                )
        return entities

    @staticmethod
    def _lookup_violated_rule(result: dict, rules: list[dict]) -> dict:
        """Return the rule that was violated.

        Prefer the rule index, because rule ids need not be unique. Rule ids may be hierarchical, e.g. "CA5350/md5",
        with the leading components identifying the rule. Rules metadata is optional, so if the rule can't be found,
        return a rule with only the rule id.
        """
        rule_reference = result.get("rule", {})
        rule_id = result.get("ruleId", rule_reference.get("id", ""))
        rule_index = result.get("ruleIndex", rule_reference.get("index", -1))
        # If the rule reference refers to a tool extension, the index is not an index into the driver rules:
        if "toolComponent" not in rule_reference and 0 <= rule_index < len(rules):
            return cast(dict, rules[rule_index])
        matching_rules = [rule for rule in rules if rule_id == rule["id"] or rule_id.startswith(f"{rule['id']}/")]
        # Prefer the most specific rule, e.g. the rule with id "CA5350/md5" over the rule with id "CA5350":
        return max(matching_rules, key=lambda rule: len(rule["id"]), default={"id": rule_id})

    @staticmethod
    def _level(result: dict, rule: dict) -> str:
        """Return the level of the result, using the defaults specified by SARIF if the result has no level."""
        if "level" in result:
            return str(result["level"])
        if result.get("kind", "fail") != "fail":
            return "none"
        return str(rule.get("defaultConfiguration", {}).get("level", "warning"))

    def _include_entity(self, entity: Entity) -> bool:
        """Return whether to include the entity in the measurement."""
        levels = self._parameter("levels")
        return entity["level"] in levels
