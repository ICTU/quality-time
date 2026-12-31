import { vi } from "vitest"

import { dataModelWithCountScale as dataModel, desiredResponseTimes } from "./__fixtures__/fixtures"
import { EDIT_ENTITY_PERMISSION, EDIT_REPORT_PERMISSION } from "./context/Permissions"
import {
    addCounts,
    capitalize,
    copyAllComputedStyles,
    createDragGhost,
    DOCUMENTATION_URL,
    endOfDayFromISODateString,
    formatDays,
    formatMetricValue,
    formatMetricValueWithScale,
    formatParameterValue,
    getFormattedMetricTarget,
    getFormattedMetricTimeLeft,
    getFormattedMetricValue,
    getMetricResponseDeadline,
    getMetricResponseOverrun,
    getMetricTags,
    getMetricTarget,
    getMetricUnit,
    getMetricValue,
    getReportTags,
    getSourceName,
    getSubjectName,
    getSubjectType,
    getSubjectTypeMetrics,
    getUserPermissions,
    identifyingParameterValues,
    isMeasurementOutdated,
    isMeasurementRequested,
    isMeasurementStale,
    isSourceConfigurationComplete,
    nrMetricsInReport,
    nrMetricsInReports,
    referenceDocumentationURL,
    reportUuidFromPath,
    scaledNumber,
    sortWithLocaleCompare,
    sum,
    visibleMetrics,
} from "./utils"

const metric = {
    type: "metric_type",
}

it("returns the report uuid from a pathname", () => {
    expect(reportUuidFromPath("/abc-123")).toBe("abc-123")
})

it("returns an empty string for the root path", () => {
    expect(reportUuidFromPath("/")).toBe("")
})

it("decodes percent-encoded characters in the pathname", () => {
    expect(reportUuidFromPath("/foo%20bar")).toBe("foo bar")
})

it("parses a valid ISO date as end-of-day in the current timezone", () => {
    const date = endOfDayFromISODateString("2020-03-13")
    expect(date.getFullYear()).toBe(2020)
    expect(date.getMonth()).toBe(2)
    expect(date.getDate()).toBe(13)
    expect(date.getHours()).toBe(23)
    expect(date.getMinutes()).toBe(59)
    expect(date.getSeconds()).toBe(59)
})

it("returns null for an empty report date string", () => {
    expect(endOfDayFromISODateString("")).toBeNull()
})

it("returns null for a malformed report date string", () => {
    expect(endOfDayFromISODateString("not-a-date")).toBeNull()
})

it("returns null for a syntactically valid but impossible report date", () => {
    expect(endOfDayFromISODateString("2020-13-99")).toBeNull()
})

it("capitalizes strings", () => {
    expect(capitalize("")).toBe("")
    expect(capitalize("A")).toBe("A")
    expect(capitalize("a")).toBe("A")
    expect(capitalize("ab")).toBe("Ab")
    expect(capitalize("aB")).toBe("AB")
    expect(capitalize("AB")).toBe("AB")
    expect(capitalize("a_b")).toBe("A b")
})

it("adds a scale", () => {
    expect(scaledNumber(1)).toBe("1")
    expect(scaledNumber(12)).toBe("12")
    expect(scaledNumber(123)).toBe("123")
    expect(scaledNumber(1234)).toBe("1k")
    expect(scaledNumber(12345)).toBe("12k")
    expect(scaledNumber(123456)).toBe("123k")
    expect(scaledNumber(1234567)).toBe("1m")
    expect(scaledNumber(12345678)).toBe("12m")
    expect(scaledNumber(123456789)).toBe("123m")
})

it("gives users all permissions if permissions have not been limited", () => {
    const permissions = getUserPermissions("jodoe", "john.doe@example.org", null, {})
    expect(permissions).toStrictEqual([EDIT_REPORT_PERMISSION, EDIT_ENTITY_PERMISSION])
})

it("gives users edit report permissions if edit report permissions have been granted", () => {
    const permissions = getUserPermissions("jodoe", "john.doe@example.org", null, {
        [EDIT_REPORT_PERMISSION]: ["jodoe"],
        [EDIT_ENTITY_PERMISSION]: ["jadoe"],
    })
    expect(permissions).toStrictEqual([EDIT_REPORT_PERMISSION])
})

it("gives users edit entity permissions if edit entity permissions have been granted", () => {
    const permissions = getUserPermissions("jodoe", "john.doe@example.org", null, {
        [EDIT_REPORT_PERMISSION]: ["jadoe"],
        [EDIT_ENTITY_PERMISSION]: ["jodoe"],
    })
    expect(permissions).toStrictEqual([EDIT_ENTITY_PERMISSION])
})

it("gives users no permissions if they have not logged in", () => {
    const permissions = getUserPermissions(null, null, null, {})
    expect(permissions).toStrictEqual([])
})

it("gives users no permissions if the report date is in the past", () => {
    const permissions = getUserPermissions("jodoe", "john.doe@example.org", new Date(), {})
    expect(permissions).toStrictEqual([])
})

it("gets the metric tags sorted", () => {
    expect(getMetricTags({ tags: ["foo", "bar"] })).toStrictEqual(["bar", "foo"])
})

it("gets the metric tags even if there are none", () => {
    expect(getMetricTags({})).toStrictEqual([])
})

it("gets the metric target", () => {
    expect(getMetricTarget({ target: "2" })).toStrictEqual("2")
})

it("gets the metric target, even if the target is missing", () => {
    expect(getMetricTarget({})).toStrictEqual("0")
})

it("gets the metric value", () => {
    expect(
        getMetricValue({ type: "metric_type", latest_measurement: { count: { value: "42" } } }, dataModel),
    ).toStrictEqual("42")
})

it("returns an empty string by default if the metric has no value", () => {
    expect(getMetricValue({ type: "metric_type" }, dataModel)).toStrictEqual("")
})

it("returns the default value if the metric has no measurement", () => {
    expect(getMetricValue({ type: "metric_type" }, dataModel, "?")).toStrictEqual("?")
})

it("returns the default value if the metric value is empty", () => {
    expect(
        getMetricValue({ type: "metric_type", latest_measurement: { count: { value: "" } } }, dataModel, "?"),
    ).toStrictEqual("?")
})

it("gets the formatted metric value", () => {
    expect(
        getFormattedMetricValue({ type: "metric_type", latest_measurement: { count: { value: "42" } } }, dataModel),
    ).toStrictEqual("42")
})

it("gets the formatted metric value of a percentage metric", () => {
    expect(
        getFormattedMetricValue(
            { scale: "percentage", latest_measurement: { percentage: { value: "42" } } },
            dataModel,
        ),
    ).toStrictEqual("42%")
})

it("gets a question mark as formatted metric value if the metric has no value", () => {
    expect(getFormattedMetricValue({ type: "metric_type" }, dataModel)).toStrictEqual("?")
})

it("gets the formatted metric target, joined with a non-breaking space by default", () => {
    expect(getFormattedMetricTarget({ type: "metric_type", direction: "<", target: "10" }, dataModel)).toStrictEqual(
        "≦\u00a010",
    )
})

it("gets the formatted metric target, joined with the given separator", () => {
    expect(
        getFormattedMetricTarget({ type: "metric_type", direction: "<", target: "10" }, dataModel, " "),
    ).toStrictEqual("≦ 10")
})

it("gets an empty formatted metric target if the metric does not evaluate targets", () => {
    expect(
        getFormattedMetricTarget(
            { type: "metric_type", direction: "<", target: "10", evaluate_targets: false },
            dataModel,
        ),
    ).toStrictEqual("")
})

it("formats a metric value with its scale", () => {
    expect(formatMetricValueWithScale({ type: "metric_type" }, dataModel, "42")).toStrictEqual("42")
    expect(formatMetricValueWithScale({ scale: "percentage" }, dataModel, "42")).toStrictEqual("42%")
})

it("formats a rating with at most one decimal", () => {
    const expected = Number(4.6).toLocaleString()
    expect(formatMetricValue("float_rating", "4.6")).toStrictEqual(expected)
    expect(formatMetricValue("float_rating", "4.611590984421209")).toStrictEqual(expected)
    expect(formatMetricValue("float_rating", "4")).toStrictEqual("4")
    expect(formatMetricValue("float_rating", "?")).toStrictEqual("?")
})

it("formats a number of days, singular and plural", () => {
    expect(formatDays(0)).toStrictEqual("0 days")
    expect(formatDays(1)).toStrictEqual("1 day")
    expect(formatDays(5)).toStrictEqual("5 days")
})

it("gets the formatted time left, clamped to zero for an overdue metric", () => {
    expect(
        getFormattedMetricTimeLeft({ status: "target_not_met", status_start: "2000-01-01" }, {}, dataModel),
    ).toStrictEqual("0 days")
})

it("gets an empty formatted time left if the metric has no deadline", () => {
    expect(getFormattedMetricTimeLeft({}, {}, dataModel)).toStrictEqual("")
})

it("gets the source name", () => {
    expect(getSourceName({ name: "source" }, {})).toStrictEqual("source")
})

it("gets the source name from the data model if the source has no name", () => {
    expect(getSourceName({ type: "source_type" }, { sources: { source_type: { name: "source" } } })).toStrictEqual(
        "source",
    )
})

it("formats a date parameter value", () => {
    expect(formatParameterValue({ type: "date" }, "2026-06-01")).toStrictEqual("Jun 1, 2026")
})

it("falls back to the raw value when a date can not be parsed", () => {
    expect(formatParameterValue({ type: "date" }, "not-a-date")).toStrictEqual("not-a-date")
})

it("formats a numeric parameter value with its unit", () => {
    expect(formatParameterValue({ type: "integer", unit: "days" }, "30")).toStrictEqual("30 days")
})

it("formats a list parameter value as comma-separated", () => {
    expect(formatParameterValue({ type: "multiple_choice_with_defaults" }, ["a", "b"])).toStrictEqual("a, b")
})

it("formats a plain string parameter value as-is", () => {
    expect(formatParameterValue({ type: "string" }, "value")).toStrictEqual("value")
})

it("returns null for an empty parameter value", () => {
    expect(formatParameterValue({ type: "string" }, "")).toBeNull()
    expect(formatParameterValue({ type: "string" }, undefined)).toBeNull()
    expect(formatParameterValue({ type: "multiple_choice_with_defaults" }, [])).toBeNull()
})

it("collects identifying parameter values", () => {
    const source = { parameters: { date: "2026-06-01" } }
    const dataModelSource = { identifying_parameters: ["date"], parameters: { date: { type: "date" } } }
    expect(identifyingParameterValues(source, dataModelSource)).toStrictEqual(["Jun 1, 2026"])
})

it("returns no identifying parameter values when none are configured", () => {
    expect(identifyingParameterValues({}, { parameters: {} })).toStrictEqual([])
})

it("gets the subject type", () => {
    const subject = { name: "Subject" }
    expect(getSubjectType("subject", { subject: subject })).toStrictEqual({ name: "Subject" })
})

it("gets the subject type recursively", () => {
    const subject = { name: "Subject" }
    expect(getSubjectType("subject", { parent: { subjects: { subject: subject } } })).toStrictEqual({
        name: "Subject",
    })
})

it("gets the subject type recursively from the second subject type", () => {
    const subject = { name: "Subject" }
    expect(
        getSubjectType("subject", {
            first: { subjects: { foo: { name: "Foo" } } },
            second: { subjects: { subject: subject } },
        }),
    ).toStrictEqual(subject)
})

it("gets an unknown subject type", () => {
    expect(getSubjectType("other subject", { subject: { name: "Subject" } })).toStrictEqual({
        name: "Unknown subject type",
    })
})

it("gets the subject type metrics", () => {
    expect(getSubjectTypeMetrics("subject", { subject: { metrics: ["metric"] } })).toStrictEqual(["metric"])
})

it("gets the subject type metrics recursively", () => {
    const metrics = getSubjectTypeMetrics("child", {
        parent: { metrics: ["parent metric"], subjects: { child: { metrics: ["child metric"] } } },
    })
    expect(metrics).toStrictEqual(["child metric"])
})

it("gets the subject type metrics recursively, including child metrics", () => {
    const metrics = getSubjectTypeMetrics("parent", {
        parent: { metrics: ["parent metric"], subjects: { child: { metrics: ["child metric"] } } },
    })
    expect(metrics).toStrictEqual(["parent metric", "child metric"])
})

it("gets the subject type metrics recursively from the second subject type", () => {
    const metrics = getSubjectTypeMetrics("child", {
        first: { subjects: { foo: { metrics: ["foo metric"] } } },
        second: { metrics: ["second metric"], subjects: { child: { metrics: ["child metric"] } } },
    })
    expect(metrics).toStrictEqual(["child metric"])
})

it("gets the subject type metrics deduplicated", () => {
    const metrics = getSubjectTypeMetrics("parent", {
        parent: { subjects: { child1: { metrics: ["child metric"] }, child2: { metrics: ["child metric"] } } },
    })
    expect(metrics).toStrictEqual(["child metric"])
})

it("gets the subject name", () => {
    expect(getSubjectName({ name: "subject" }, {})).toStrictEqual("subject")
})

it("gets the subject name from the data model if the subject has no name", () => {
    expect(getSubjectName({ type: "subject_type" }, { subjects: { subject_type: { name: "subject" } } })).toStrictEqual(
        "subject",
    )
})

it("returns the metric response deadline", () => {
    expect(getMetricResponseDeadline({}, {}, dataModel)).toBeNull()
})

it("returns the metric response deadline based on the tech debt end date", () => {
    const tomorrow = new Date()
    tomorrow.setDate(tomorrow.getDate() + 1)
    tomorrow.setHours(23, 59, 59)
    expect(
        getMetricResponseDeadline({ status: "debt_target_met", debt_end_date: tomorrow.toISOString() }, {}, dataModel),
    ).toStrictEqual(tomorrow)
})

it("returns the metric response deadline based on the desired response time", () => {
    const statusStart = "2024-01-01"
    const expectedDeadline = new Date(statusStart)
    expectedDeadline.setDate(expectedDeadline.getDate() + desiredResponseTimes.near_target_met)
    expect(
        getMetricResponseDeadline({ status: "near_target_met", status_start: statusStart }, {}, dataModel),
    ).toStrictEqual(expectedDeadline)
})

it("does not return a metric response deadline when the report has been configured not to have a desired response time", () => {
    const report = { desired_response_times: { near_target_met: "" } }
    expect(
        getMetricResponseDeadline({ status: "near_target_met", status_start: "2024-02-02" }, report, dataModel),
    ).toBeNull()
})

it("returns the metric response overrun when there are no measurements", () => {
    expect(getMetricResponseOverrun("uuid", metric, {}, [], dataModel)).toStrictEqual({
        overruns: [],
        totalOverrun: 0,
    })
})

it("returns the metric response overrun when there is no overrun", () => {
    const measurements = [{ metric_uuid: "uuid", start: "2000-01-01", end: "2000-01-04" }]
    expect(getMetricResponseOverrun("uuid", metric, {}, measurements, dataModel)).toStrictEqual({
        overruns: [],
        totalOverrun: 0,
    })
})

it("returns the metric response overrun when there is one long measurement", () => {
    const measurements = [{ metric_uuid: "uuid", start: "2000-01-01", end: "2000-01-31" }]
    expect(getMetricResponseOverrun("uuid", metric, {}, measurements, dataModel)).toStrictEqual({
        overruns: [
            {
                status: "unknown",
                start: "2000-01-01",
                end: "2000-01-31",
                actual_response_time: 30,
                desired_response_time: 3,
                overrun: 27,
            },
        ],
        totalOverrun: 27,
    })
})

it("returns the metric response overrun when there is one long measurement and the report has no desired response times", () => {
    const report = { desired_response_times: { unknown: "" } }
    const measurements = [{ metric_uuid: "uuid", start: "2000-01-01", end: "2000-01-31" }]
    expect(getMetricResponseOverrun("uuid", metric, report, measurements, dataModel)).toStrictEqual({
        overruns: [],
        totalOverrun: 0,
    })
})

it("returns the metric response overrun when there is one long measurement and the report has desired response times", () => {
    const report = { desired_response_times: { unknown: "10" } }
    const measurements = [{ metric_uuid: "uuid", start: "2000-01-01", end: "2000-01-31" }]
    expect(getMetricResponseOverrun("uuid", metric, report, measurements, dataModel)).toStrictEqual({
        overruns: [
            {
                status: "unknown",
                start: "2000-01-01",
                end: "2000-01-31",
                actual_response_time: 30,
                desired_response_time: 10,
                overrun: 20,
            },
        ],
        totalOverrun: 20,
    })
})

it("returns the metric response overrun when the metric status is target met", () => {
    const measurements = [
        {
            metric_uuid: "uuid",
            start: "2000-01-01",
            end: "2000-01-31",
            count: { status: "target_met" },
        },
    ]
    expect(getMetricResponseOverrun("uuid", metric, {}, measurements, dataModel)).toStrictEqual({
        overruns: [],
        totalOverrun: 0,
    })
})

it("returns the metric response overrun when the metric status is target not met", () => {
    const measurements = [
        {
            metric_uuid: "uuid",
            start: "2000-01-01",
            end: "2000-01-31",
            count: { status: "target_not_met" },
        },
    ]
    expect(getMetricResponseOverrun("uuid", metric, {}, measurements, dataModel)).toStrictEqual({
        overruns: [
            {
                status: "target_not_met",
                start: "2000-01-01",
                end: "2000-01-31",
                actual_response_time: 30,
                desired_response_time: 7,
                overrun: 23,
            },
        ],
        totalOverrun: 23,
    })
})

it("returns the metric response overrun when there are two consecutive measurements that together overrun", () => {
    const measurements = [
        { metric_uuid: "uuid", start: "2000-01-01", end: "2000-01-03" },
        { metric_uuid: "uuid", start: "2000-01-03", end: "2000-01-05" },
    ]
    expect(getMetricResponseOverrun("uuid", metric, {}, measurements, dataModel)).toStrictEqual({
        overruns: [
            {
                status: "unknown",
                start: "2000-01-01",
                end: "2000-01-05",
                actual_response_time: 4,
                desired_response_time: 3,
                overrun: 1,
            },
        ],
        totalOverrun: 1,
    })
})

it("returns the metric response overrun when there are two measurements with different statuses", () => {
    const measurements = [
        { metric_uuid: "uuid", start: "2000-01-01", end: "2000-01-03" },
        {
            metric_uuid: "uuid",
            start: "2000-01-03",
            end: "2000-01-05",
            count: { status: "target_met" },
        },
    ]
    expect(getMetricResponseOverrun("uuid", metric, {}, measurements, dataModel)).toStrictEqual({
        overruns: [],
        totalOverrun: 0,
    })
})

describe("getReportsTags", () => {
    it("returns an empty list of tags if the report is null", () => {
        expect(getReportTags(null)).toStrictEqual([])
    })

    it("returns the tags of an empty report", () => {
        expect(getReportTags({ subjects: {} })).toStrictEqual([])
    })

    it("returns the tags of a report with one tag", () => {
        expect(
            getReportTags({
                subjects: { subject_uud: { metrics: { metric_uuid: { tags: ["tag"] } } } },
            }),
        ).toStrictEqual(["tag"])
    })

    it("does not return hidden tags", () => {
        expect(
            getReportTags(
                {
                    subjects: {
                        subject_uud: { metrics: { metric_uuid: { tags: ["tag", "hidden"] } } },
                    },
                },
                ["hidden"],
            ),
        ).toStrictEqual(["tag"])
    })
})

it("hides metrics not requiring action or without issues", () => {
    expect(visibleMetrics({}, "no_action_required", [])).toStrictEqual({})
    expect(visibleMetrics({}, "no_issues", [])).toStrictEqual({})
    expect(visibleMetrics({}, "all", [])).toStrictEqual({})
    expect(visibleMetrics({}, "none", [])).toStrictEqual({})
    const metricNotRequiringAction = { metric_uuid: { status: "informative" } }
    expect(visibleMetrics(metricNotRequiringAction, "no_action_required", [])).toStrictEqual({})
    expect(visibleMetrics(metricNotRequiringAction, "no_issues", [])).toStrictEqual({})
    expect(visibleMetrics(metricNotRequiringAction, "all", [])).toStrictEqual({})
    expect(visibleMetrics(metricNotRequiringAction, "none", [])).toStrictEqual(metricNotRequiringAction)
    const metricRequiringAction = { metric_uuid: { status: "target_not_met" } }
    expect(visibleMetrics(metricRequiringAction, "no_action_required", [])).toStrictEqual(metricRequiringAction)
    expect(visibleMetrics(metricRequiringAction, "no_issues", [])).toStrictEqual({})
    expect(visibleMetrics(metricRequiringAction, "none", [])).toStrictEqual(metricRequiringAction)
    expect(visibleMetrics(metricRequiringAction, "all", [])).toStrictEqual({})
    const metricWithIssue = { metric_uuid: { status: "target_met", issue_ids: ["ID-1"] } }
    expect(visibleMetrics(metricWithIssue, "no_action_required", [])).toStrictEqual({})
    expect(visibleMetrics(metricWithIssue, "no_issues", [])).toStrictEqual(metricWithIssue)
    expect(visibleMetrics(metricWithIssue, "none", [])).toStrictEqual(metricWithIssue)
    expect(visibleMetrics(metricWithIssue, "all", [])).toStrictEqual({})
    const metricWithRemovedIssue = { metric_uuid: { status: "target_met", issue_ids: [] } }
    expect(visibleMetrics(metricWithRemovedIssue, "no_action_required", [])).toStrictEqual({})
    expect(visibleMetrics(metricWithRemovedIssue, "no_issues", [])).toStrictEqual({})
    expect(visibleMetrics(metricWithRemovedIssue, "none", [])).toStrictEqual(metricWithRemovedIssue)
    expect(visibleMetrics(metricWithRemovedIssue, "all", [])).toStrictEqual({})
})

it("hides metrics with hidden tags", () => {
    expect(visibleMetrics({}, false, [])).toStrictEqual({})
    expect(visibleMetrics({}, false, ["hidden"])).toStrictEqual({})
    const metricWithoutTags = { metric_uuid: { tags: [] } }
    expect(visibleMetrics(metricWithoutTags, false, [])).toStrictEqual(metricWithoutTags)
    expect(visibleMetrics(metricWithoutTags, false, ["hidden"])).toStrictEqual({})
    const metricWithHiddenTag = { metric_uuid: { tags: ["hidden"] } }
    expect(visibleMetrics(metricWithHiddenTag, false, [])).toStrictEqual(metricWithHiddenTag)
    expect(visibleMetrics(metricWithHiddenTag, false, ["hidden"])).toStrictEqual({})
    const metricWithMultipleTags = { metric_uuid: { tags: ["hidden", "maybe hidden"] } }
    expect(visibleMetrics(metricWithMultipleTags, false, [])).toStrictEqual(metricWithMultipleTags)
    expect(visibleMetrics(metricWithMultipleTags, false, ["hidden"])).toStrictEqual(metricWithMultipleTags)
    expect(visibleMetrics(metricWithMultipleTags, false, ["hidden", "maybe hidden"])).toStrictEqual({})
})

it("sorts strings with locale compare", () => {
    const strings = ["b", "a", "c"]
    sortWithLocaleCompare(strings)
    expect(strings).toStrictEqual(["a", "b", "c"])
    const emptyArray = []
    sortWithLocaleCompare(emptyArray)
    expect(emptyArray).toStrictEqual([])
})

it("gets the number of reports in a report", () => {
    expect(nrMetricsInReport({ subjects: {} })).toBe(0)
    expect(nrMetricsInReport({ subjects: { subject_uuid: { metrics: {} } } })).toBe(0)
    expect(nrMetricsInReport({ subjects: { subject_uuid: { metrics: { metric_uuid: {} } } } })).toBe(1)
})

it("gets the number of reports in reports", () => {
    expect(nrMetricsInReports([{ subjects: {} }])).toBe(0)
    expect(nrMetricsInReports([{ subjects: { subject_uuid: { metrics: { metric_uuid: {} } } } }])).toBe(1)
})

it("adds counts", () => {
    expect(addCounts({}, {})).toStrictEqual({})
    expect(addCounts({ red: 1 }, { red: 0 })).toStrictEqual({ red: 1 })
    expect(addCounts({ red: 1, green: 3 }, { red: 2, green: 3 })).toStrictEqual({ red: 3, green: 6 })
    expect(() => addCounts({}, { red: 1 })).toThrow()
})

it("sums numbers", () => {
    const array = new Array()
    expect(sum(array)).toBe(0)
    array.push(1)
    expect(sum(array)).toBe(1)
    array.push(2)
    expect(sum(array)).toBe(3)
    expect(sum([])).toBe(0)
    expect(sum([1])).toBe(1)
    expect(sum([1, 2])).toBe(3)
    expect(sum({})).toBe(0)
    expect(sum({ a: 1 })).toBe(1)
    expect(sum({ a: 1, b: 2 })).toBe(3)
})

it("returns whether a measurement is requested for the metric", () => {
    // Measurement is not requested when the metric has no measurement requested timestamp:
    expect(isMeasurementRequested({})).toBe(false)
    // Measurement is requested when the metric has a measurement requested timestamp and no latest measurement:
    expect(isMeasurementRequested({ measurement_requested: "2000-01-01" })).toBe(true)
    const latest = { end: "2024-01-01" }
    // Measurement is not requested when the measurement requested timestamp is older than the latest measurement:
    expect(isMeasurementRequested({ measurement_requested: "2023-01-01", latest_measurement: latest })).toBe(false)
    // Measurement is requested when the measurement requested timestamp is newer than the latest measurement:
    expect(isMeasurementRequested({ measurement_requested: "2025-01-01", latest_measurement: latest })).toBe(true)
})

it("returns whether a metric's measurement is stale", () => {
    // A metric without measurements is not stale:
    expect(isMeasurementStale({})).toBe(false)
    // A metric with an old measurement and report date 'now' is stale:
    expect(isMeasurementStale({ latest_measurement: { end: "2024-09-23" } })).toBe(true)
    // A metric with measurement older than the report date is stale:
    expect(isMeasurementStale({ latest_measurement: { end: "2024-09-23" } }, new Date("2024-09-24"))).toBe(true)
    // A metric with measurement nwwer than the report date is not stale:
    expect(isMeasurementStale({ latest_measurement: { end: "2024-09-24" } }, new Date("2024-09-23"))).toBe(false)
})

it("returns whether a metric's measurement is outdated", () => {
    // A metric without measurements and without sources is not outdated:
    expect(isMeasurementOutdated({})).toBe(false)
    // A metric without measurements with an empty collection of sources is not outdated:
    expect(isMeasurementOutdated({ sources: {} })).toBe(false)
    // A metric without measurements but with a source is not outdated:
    expect(isMeasurementOutdated({ sources: { source_uuid: {} } })).toBe(false)
    // A metric with an up-to-date measurement is not outdated:
    expect(isMeasurementOutdated({ latest_measurement: {} })).toBe(false)
    // A metric with an outdated measurement is outdated:
    expect(isMeasurementOutdated({ latest_measurement: { outdated: true } })).toBe(true)
})

it("returns whether a metric can be measured", () => {
    const dataModel = {
        sources: { source_type: { parameters: { url: { mandatory: true, metrics: ["metric_type"] } } } },
    }
    const metric = { type: "metric_type" }
    // A metric without sources is not measurable:
    expect(isSourceConfigurationComplete(dataModel, metric)).toBe(false)
    // A metric with a source without parameters is not measurable:
    metric.sources = { source_uuid: { type: "source_type" } }
    expect(isSourceConfigurationComplete(dataModel, metric)).toBe(false)
    // A metric with a source with empty parameters is measurable:
    metric.sources["source_uuid"].parameters = {}
    expect(isSourceConfigurationComplete(dataModel, metric)).toBe(false)
    // A metric with a source with mandatory parameters configured is measurable:
    metric.sources["source_uuid"].parameters["url"] = "https://example.org"
    expect(isSourceConfigurationComplete(dataModel, metric)).toBe(true)
    // Non-mandatory parameters that are not configured don't make the metric unmeasurable:
    dataModel.sources["source_type"].parameters["username"] = { mandatory: false, metrics: ["metric_type"] }
    expect(isSourceConfigurationComplete(dataModel, metric)).toBe(true)
    // Mandatory parameters for other metrics that are not configured don't make the metric unmeasurable:
    metric.sources["source_uuid"].parameters["password"] = { mandatory: true, metrics: ["other_metric_type"] }
    expect(isSourceConfigurationComplete(dataModel, metric)).toBe(true)
    // A metric with a source with mandatory parameters that has a default value for a mandatory parameter is
    // measurable:
    dataModel.sources["source_type"].parameters["url"]["default_value"] = "https://example.org"
    metric.sources["source_uuid"].parameters = {}
    expect(isSourceConfigurationComplete(dataModel, metric)).toBe(true)
})

it("returns the reference documentation URL", () => {
    const url = `${DOCUMENTATION_URL}/reference.html`
    // Simple name
    expect(referenceDocumentationURL("name")).toBe(`${url}#name`)
    // Name with spaces
    expect(referenceDocumentationURL("name with space")).toBe(`${url}#name-with-space`)
    // Name with underscores
    expect(referenceDocumentationURL("name_with_underscore")).toBe(`${url}#name-with-underscore`)
    // Name with brackets
    expect(referenceDocumentationURL("(bracketed)")).toBe(`${url}#bracketed`)
    // Name with forward slash
    expect(referenceDocumentationURL("forward/slash")).toBe(`${url}#forwardslash`)
})

it("copies styles from source to target", () => {
    const source = document.createElement("div")
    const target = document.createElement("div")

    source.style.color = "red"
    source.style.margin = "10px"

    // Add a computedStyle shim because jsdom doesn't implement computed styles
    globalThis.getComputedStyle = (el) => ({
        length: 2,
        0: "color",
        1: "margin",
        item: (i) => (i === 0 ? "color" : "margin"),
        getPropertyValue: (prop) => el.style[prop],
    })

    copyAllComputedStyles(source, target)

    expect(target.style.color).toBe("red")
    expect(target.style.margin).toBe("10px")
})

it("recursively copies child styles", () => {
    const source = document.createElement("div")
    const child = document.createElement("div")
    child.style.fontSize = "12px"
    source.appendChild(child)

    const target = document.createElement("div")
    const targetChild = document.createElement("div")
    target.appendChild(targetChild)

    globalThis.getComputedStyle = (el) => ({
        length: 1,
        0: "fontSize",
        item: () => "fontSize",
        getPropertyValue: (prop) => el.style[prop],
    })

    copyAllComputedStyles(source, target)

    expect(targetChild.style.fontSize).toBe("12px")
})

describe("createDragGhost", () => {
    beforeEach(() => {
        // Mock getComputedStyle to simulate a CSSStyleDeclaration-like object
        globalThis.getComputedStyle = vi.fn().mockImplementation((el) => ({
            length: 2,
            0: "color",
            1: "margin",
            getPropertyValue: (prop) => el.style[prop] || "",
            item: (i) => (i === 0 ? "color" : "margin"),
        }))

        vi.useFakeTimers()
    })

    afterEach(() => {
        vi.clearAllMocks()
        vi.useRealTimers()
    })

    it("creates and removes a ghost drag image", () => {
        const row = document.createElement("tr")
        row.style.color = "red"
        row.style.margin = "10px"
        row.getBoundingClientRect = () => ({ left: 10, top: 20 })
        Object.defineProperty(row, "offsetWidth", { value: 120 })

        const rowRef = { current: row }

        const setDragImage = vi.fn()
        const event = {
            clientX: 30,
            clientY: 40,
            dataTransfer: { setDragImage, effectAllowed: "" },
        }

        const appendChild = vi.spyOn(document.body, "appendChild")
        const removeChild = vi.spyOn(Element.prototype, "remove")

        createDragGhost(rowRef, event)

        expect(appendChild).toHaveBeenCalled()
        expect(setDragImage).toHaveBeenCalledWith(expect.any(HTMLElement), 20, 20)

        // Fast-forward the timeout to remove the wrapper
        vi.runAllTimers()
        expect(removeChild).toHaveBeenCalled()
    })

    it("does nothing when rowRef is null", () => {
        const setDragImage = vi.fn()
        const event = { dataTransfer: { setDragImage } }

        createDragGhost(null, event)
        expect(setDragImage).not.toHaveBeenCalled()
    })
})

describe("getMetricUnit", () => {
    it("gets the singular unit from the metric", () => {
        expect(getMetricUnit({ unit_singular: "violation" }, {}, "1")).toEqual("violation")
    })

    it("gets the singular unit from the data model", () => {
        expect(
            getMetricUnit({ type: "violations" }, { metrics: { violations: { unit_singular: "violation" } } }, "1"),
        ).toEqual("violation")
    })

    it("defaults to empty string if the singular unit cannot be found", () => {
        expect(getMetricUnit({ type: "violations" }, { metrics: { violations: {} } }, "1")).toEqual("")
    })

    it("gets the plural unit from the metric", () => {
        expect(getMetricUnit({ unit: "violations" }, {}, "2")).toEqual("violations")
    })

    it("gets the plural unit from the data model", () => {
        expect(getMetricUnit({ type: "violations" }, { metrics: { violations: { unit: "violations" } } }, "2")).toEqual(
            "violations",
        )
    })

    it("defaults to empty string if the plural unit cannot be found", () => {
        expect(getMetricUnit({ type: "violations" }, { metrics: { violations: {} } }, "2")).toEqual("")
    })
})
