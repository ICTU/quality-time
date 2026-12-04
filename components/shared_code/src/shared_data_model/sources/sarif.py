"""SARIF JSON source."""

from pydantic import HttpUrl

from shared_data_model.meta.entity import Color, Entity, EntityAttribute
from shared_data_model.meta.source import Source
from shared_data_model.parameters import Severities, access_parameters

ALL_SARIF_METRICS = ["security_warnings", "source_up_to_dateness", "violations"]

SARIF_ATTRIBUTES = [
    EntityAttribute(name="Message"),
    EntityAttribute(name="Level", color={"error": Color.NEGATIVE, "warning": Color.WARNING, "note": Color.ACTIVE}),
    EntityAttribute(name="Locations"),
    EntityAttribute(name="Rule", url="url"),
    EntityAttribute(name="Description"),
]

SARIF_SOURCE_UP_TO_DATENESS_DOCUMENTATION = """
*Quality-time* determines the up-to-dateness of a SARIF report from the invocations of each run in the report. For
each invocation, *Quality-time* uses the `endTimeUtc` field or, if that is missing, the `startTimeUtc` field. The time
of a run is the most recent time of its invocations. Runs without invocation times are ignored. If the report has more
than one run, or if the source URL points to a zip file with more than one SARIF report, *Quality-time* uses the oldest
time.

Not all tools that produce SARIF reports add invocations with start or end times. Grype, for example, does not. If
*Quality-time* reports that the SARIF file has no invocation start or end time, add an invocation with the current time
to each run after the analysis has finished. For example, with [jq](https://jqlang.org):

```console
jq --arg now "$(date -u +%Y-%m-%dT%H:%M:%SZ)" \\
   '.runs[].invocations += [{"executionSuccessful": true, "endTimeUtc": $now}]' \\
   report.sarif > report-with-timestamp.sarif
```

This adds the invocation to the invocations already in the report, if any.

```{tip}
When combining SARIF reports, make sure the `invocations` of each run are retained in the JSON.
```
"""

SARIF_JSON = Source(
    name="SARIF",
    description="A Static Analysis Results Interchange Format (SARIF) vulnerability report in JSON format.",
    url=HttpUrl("https://www.oasis-open.org/committees/tc_home.php?wg_abbrev=sarif"),
    documentation={"source_up_to_dateness": SARIF_SOURCE_UP_TO_DATENESS_DOCUMENTATION},
    parameters={
        "levels": Severities(
            name="Levels",
            placeholder="all levels",
            help="If provided, only count entities with the selected levels.",
            values=["none", "note", "warning", "error"],
            metrics=["security_warnings", "violations"],
        ),
        **access_parameters(
            ALL_SARIF_METRICS,
            source_type="SARIF vulnerability report",
            source_type_format="JSON",
        ),
    },
    entities={
        "security_warnings": Entity(name="security warning", attributes=SARIF_ATTRIBUTES),
        "violations": Entity(name="violation", attributes=SARIF_ATTRIBUTES),
    },
)
