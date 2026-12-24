import dayjs from "dayjs"
import localizedFormat from "dayjs/plugin/localizedFormat"
import { arrayOf, number, objectOf, oneOf, string } from "prop-types"

dayjs.extend(localizedFormat)

import { PERMISSIONS } from "./context/Permissions"
import { STATUSES_NOT_REQUIRING_ACTION } from "./metric/status"
import {
    dataModelPropType,
    datePropType,
    metricPropType,
    metricsPropType,
    metricsToHidePropType,
    reportPropType,
    reportsPropType,
    scalePropType,
    stringsPropType,
    subjectTypePropType,
} from "./sharedPropTypes"

export const DOCUMENTATION_URL = `https://quality-time.readthedocs.io/en/v${import.meta.env.VITE_APP_VERSION}`
export const REPOSITORY_URL = "https://github.com/ICTU/quality-time"
export const MILLISECONDS_PER_HOUR = 60 * 60 * 1000
const MILLISECONDS_PER_DAY = 24 * MILLISECONDS_PER_HOUR

export const ISSUE_STATUS_COLORS = { todo: "grey", doing: "blue", done: "green", unknown: null }

export function getMetricDirection(metric, dataModel) {
    // Old versions of the data model may contain the unicode version of the direction, be prepared:
    return { "≦": "<", "≧": ">", "<": "<", ">": ">" }[metric.direction || dataModel.metrics[metric.type].direction]
}

export function formatMetricDirection(metric, dataModel) {
    return { "<": "≦", ">": "≧" }[getMetricDirection(metric, dataModel)]
}

export function getMetricTypeName(metric, dataModel) {
    return dataModel.metrics[metric.type].name
}

export function getMetricName(metric, dataModel) {
    return metric.name || getMetricTypeName(metric, dataModel)
}

export function getSourceTypeName(source, dataModel) {
    return dataModel.sources[source.type].name
}

export function getSourceName(source, dataModel) {
    return source.name || dataModel.sources[source.type].name
}

export function formatParameterValue(parameter, value) {
    if (value === undefined || value === null || value === "" || (Array.isArray(value) && value.length === 0)) {
        return null
    }
    if (parameter?.type === "date") {
        const parsed = dayjs(value)
        return parsed.isValid() ? parsed.format("ll") : String(value)
    }
    if (Array.isArray(value)) {
        return value.join(", ")
    }
    if (parameter?.unit) {
        return `${value} ${parameter.unit}`
    }
    return String(value)
}

export function identifyingParameterValues(source, dataModelSource) {
    const keys = dataModelSource?.identifying_parameters ?? []
    return keys
        .map((key) => formatParameterValue(dataModelSource.parameters?.[key], source.parameters?.[key]))
        .filter((value) => value !== null)
}

function allMetrics(subject) {
    // Return all metrics of the subject, recursively
    const metrics = [...(subject.metrics ?? [])]
    Object.values(subject.subjects ?? {}).forEach((childSubject) => metrics.push(...allMetrics(childSubject)))
    return metrics
}

export function getSubjectTypeMetrics(subjectTypeKey, subjects) {
    // Return the metric types supported by the specified subject type
    const metrics = []
    Object.entries(subjects ?? {}).forEach(([key, subject]) => {
        if (key === subjectTypeKey) {
            metrics.push(...allMetrics(subject))
        } else {
            metrics.push(...getSubjectTypeMetrics(subjectTypeKey, subject.subjects))
        }
    })
    return Array.from(new Set(metrics))
}
getSubjectTypeMetrics.propTypes = {
    subjectTypeKey: string,
    subjects: objectOf(subjectTypePropType),
}

function childSubjects(subjects) {
    return Object.values(subjects).filter((subject) => !!subject.subjects)
}
childSubjects.propTypes = {
    subjects: objectOf(subjectTypePropType),
}

export function getSubjectType(subjectTypeKey, subjects) {
    // Return the subject type object
    if (Object.keys(subjects).includes(subjectTypeKey)) {
        return subjects[subjectTypeKey]
    }
    for (const childSubject of childSubjects(subjects)) {
        const result = getSubjectType(subjectTypeKey, childSubject.subjects)
        if (result.name !== "Unknown subject type") {
            return result
        }
    }
    return { name: "Unknown subject type" }
}
getSubjectType.propTypes = {
    subjectTypeKey: string,
    subjects: objectOf(subjectTypePropType),
}

export function getSubjectTypeName(subject, dataModel) {
    return getSubjectType(subject.type, dataModel.subjects).name
}

export function getSubjectName(subject, dataModel) {
    return subject.name || getSubjectTypeName(subject, dataModel)
}

export function getMetricTarget(metric) {
    return metric.target || "0"
}

export function getMetricUnit(metric, dataModel, value) {
    if (["1", "+1", "-1"].includes(value)) {
        return metric.unit_singular || dataModel.metrics[metric.type].unit_singular || ""
    }
    return metric.unit || dataModel.metrics[metric.type].unit || ""
}

export function isMeasurementOutdated(metric) {
    // Return whether the metric configuration was changed after the most recent measurement,
    // making that measurement outdated
    if (metric.latest_measurement) {
        return metric.latest_measurement.outdated ?? false
    }
    return false
}
isMeasurementOutdated.propTypes = {
    metric: metricPropType,
}

export function isSourceConfigurationComplete(dataModel, metric) {
    // Return whether the metric can be measured, meaning that there is at least one source and all sources have
    // all mandatory parameters configured
    const sources = Object.values(metric.sources ?? {})
    if (sources.length === 0) {
        return false
    }
    return sources.every((source) => {
        const parameters = dataModel.sources[source.type].parameters
        return Object.entries(parameters).every(([parameterKey, parameter]) => {
            if (parameter.mandatory && parameter.metrics.includes(metric.type) && !parameter.default_value) {
                return source?.parameters?.[parameterKey]
            }
            return true
        })
    })
}
isSourceConfigurationComplete.propTypes = {
    dataModel: dataModelPropType,
    metric: metricPropType,
}

export function isMeasurementRequested(metric) {
    if (metric.measurement_requested) {
        if (metric.latest_measurement) {
            return new Date(metric.measurement_requested) >= new Date(metric.latest_measurement.end)
        }
        return true
    }
    return false
}

export function isMeasurementStale(metric, reportDate) {
    if (!metric.latest_measurement) {
        return false
    }
    const end = new Date(metric.latest_measurement.end)
    const now = reportDate ?? new Date()
    return now - end > MILLISECONDS_PER_HOUR // No new measurement for more than one hour means something is wrong
}
isMeasurementStale.propTypes = {
    metric: metricPropType,
    reportDate: datePropType,
}

export function getMetricResponseDeadline(metric, report, dataModel) {
    let deadline = null
    const status = metric.status || "unknown"
    if (status === "debt_target_met") {
        if (metric.debt_end_date) {
            deadline = new Date(metric.debt_end_date)
            deadline.setHours(23, 59, 59)
        }
    } else if (hasDesiredResponseTime(dataModel, status) && metric.status_start) {
        const desiredResponseTime = getDesiredResponseTime(report, status, dataModel)
        if (Number.isInteger(desiredResponseTime)) {
            deadline = new Date(metric.status_start)
            deadline.setDate(deadline.getDate() + desiredResponseTime)
        }
    }
    return deadline
}

export function getMetricResponseTimeLeft(metric, report, dataModel) {
    const deadline = getMetricResponseDeadline(metric, report, dataModel)
    const now = new Date()
    return deadline === null ? null : deadline.getTime() - now.getTime()
}

export function formatDays(numberOfDays) {
    // Format a number of days as e.g. "1 day" or "5 days"
    return `${numberOfDays} ${pluralize("day", numberOfDays)}`
}

export function getFormattedMetricTimeLeft(metric, report, dataModel) {
    // Return the number of days left to address the metric, formatted as e.g. "5 days", or "" if there is no deadline
    const timeLeft = getMetricResponseTimeLeft(metric, report, dataModel)
    return timeLeft === null ? "" : formatDays(days(Math.max(0, timeLeft)))
}

function getMetricResponseOverruns(metricUuid, metric, measurements, dataModel) {
    const scale = getMetricScale(metric, dataModel)
    let previousStatus
    const consolidatedMeasurements = []
    const filteredMeasurements = measurements.filter((measurement) => measurement.metric_uuid === metricUuid)
    filteredMeasurements.forEach((measurement) => {
        const status = measurement?.[scale]?.status || "unknown"
        if (status === previousStatus) {
            consolidatedMeasurements.at(-1).end = measurement.end // Status unchanged so merge this measurement with the previous one
        } else {
            consolidatedMeasurements.push(measurement) // Status changed or first one, so keep this measurement
        }
        previousStatus = status
    })
    return consolidatedMeasurements
}

export function getMetricResponseOverrun(metricUuid, metric, report, measurements, dataModel) {
    const consolidatedMeasurements = getMetricResponseOverruns(metricUuid, metric, measurements, dataModel)
    const scale = getMetricScale(metric, dataModel)
    let totalOverrun = 0 // Amount of time the desired response time was not achieved for this metric
    const overruns = []
    consolidatedMeasurements.forEach((measurement) => {
        const status = measurement?.[scale]?.status || "unknown"
        if (hasDesiredResponseTime(dataModel, status)) {
            let desiredResponseTime = getDesiredResponseTime(report, status, dataModel)
            if (Number.isInteger(desiredResponseTime)) {
                desiredResponseTime *= MILLISECONDS_PER_DAY
                const actualResponseTime = new Date(measurement.end).getTime() - new Date(measurement.start).getTime()
                const overrun = Math.max(0, actualResponseTime - desiredResponseTime)
                if (overrun > 0) {
                    overruns.push({
                        status: status,
                        start: measurement.start,
                        end: measurement.end,
                        desired_response_time: days(desiredResponseTime),
                        actual_response_time: days(actualResponseTime),
                        overrun: days(overrun),
                    })
                    totalOverrun += overrun
                }
            }
        }
    })
    return { totalOverrun: days(totalOverrun), overruns: overruns }
}

function hasDesiredResponseTime(dataModel, status) {
    // Return whether the status has a default desired response time, i.e. whether the status requires action
    return status in (dataModel?.config?.desired_response_times ?? {})
}

export function getDesiredResponseTime(report, status, dataModel) {
    // Precondition: status has a default desired response time in the data model
    const desiredResponseTime = report?.desired_response_times?.[status]
    if (desiredResponseTime === undefined) {
        return dataModel?.config?.desired_response_times?.[status] ?? null
    }
    return desiredResponseTime === null ? null : Number.parseInt(desiredResponseTime)
}

export function getMetricValue(metric, dataModel, defaultValue = "") {
    const scale = getMetricScale(metric, dataModel)
    // Return the default value if the metric has no value, including an empty string value
    return metric?.latest_measurement?.[scale]?.value || defaultValue
}

export function getFormattedMetricValue(metric, dataModel, defaultValue = "?") {
    // Return the metric's latest measurement value, formatted with its scale (e.g. "42", "50%", or "?")
    return formatMetricValueWithScale(metric, dataModel, getMetricValue(metric, dataModel, defaultValue))
}

export function formatMetricValueWithScale(metric, dataModel, value) {
    // Format a value with the metric's scale, e.g. "42" (count) or "42%" (percentage)
    return `${formatMetricValue(getMetricScale(metric, dataModel), value)}${formatMetricScale(metric, dataModel)}`
}

export function getFormattedMetricTarget(metric, dataModel, separator = "\u00a0") {
    // Return the metric's target, formatted with its direction and scale (e.g. "≦ 10" or "≧ 50%"), or "" if the
    // metric does not evaluate targets. The separator
    // defaults to "\u00a0" (a non-breaking space, i.e. &nbsp;) so the direction and value don't wrap to separate lines.
    if (metric?.evaluate_targets === false) {
        return ""
    }
    const direction = formatMetricDirection(metric, dataModel)
    return `${direction}${separator}${formatMetricValueWithScale(metric, dataModel, getMetricTarget(metric))}`
}

export function getMetricComment(metric) {
    return metric.comment ?? ""
}

export function getMetricScale(metric, dataModel) {
    return metric.scale || dataModel.metrics[metric.type].default_scale || "count"
}
getMetricScale.propTypes = {
    metric: metricPropType,
    dataModel: dataModelPropType,
}

export function getMetricStatus(metric) {
    return metric.status ?? "unknown"
}

export function getMetricTags(metric) {
    const tags = metric.tags ?? []
    sortWithLocaleCompare(tags)
    return tags
}
getMetricTags.propTypes = {
    metric: metricPropType,
}

export function sortWithLocaleCompare(strings) {
    strings.sort((string1, string2) => string1.localeCompare(string2))
}
sortWithLocaleCompare.propTypes = {
    strings: stringsPropType,
}

function hideMetric(metric, metricsToHide, hiddenTags) {
    const hideBecauseNoActionNeeded =
        metricsToHide === "no_action_required" && STATUSES_NOT_REQUIRING_ACTION.includes(metric.status)
    const hideBecauseNoIssues = metricsToHide === "no_issues" && !metric?.issue_ids?.length
    const hideBecauseTagIsHidden =
        hiddenTags?.length > 0 &&
        hiddenTags?.filter((hiddenTag) => metric.tags?.includes(hiddenTag)).length >= metric.tags?.length
    return hideBecauseNoActionNeeded || hideBecauseNoIssues || hideBecauseTagIsHidden
}
hideMetric.propTypes = {
    metric: metricPropType,
    metricsToHide: metricsToHidePropType,
    hiddenTags: stringsPropType,
}

export function visibleMetrics(metrics, metricsToHide, hiddenTags) {
    if (metricsToHide === "all") {
        return {}
    }
    return Object.fromEntries(
        Object.entries(metrics).filter(([_, metric]) => !hideMetric(metric, metricsToHide, hiddenTags)),
    )
}
visibleMetrics.propTypes = {
    metrics: metricsPropType,
    metricsToHide: metricsToHidePropType,
    hiddenTags: stringsPropType,
}

export function getReportTags(report, hiddenTags) {
    if (!report) {
        return []
    }
    const tags = new Set()
    Object.values(report.subjects).forEach((subject) => {
        Object.values(subject.metrics).forEach((metric) => {
            getMetricTags(metric).forEach((tag) => {
                if (!(hiddenTags ?? []).includes(tag)) {
                    tags.add(tag)
                }
            })
        })
    })
    const sortedTags = Array.from(tags)
    sortWithLocaleCompare(sortedTags)
    return sortedTags
}

export function getReportsTags(reports) {
    const tags = new Set()
    reports.forEach((report) => {
        getReportTags(report).forEach((tag) => tags.add(tag))
    })
    const sortedTags = Array.from(tags)
    sortWithLocaleCompare(sortedTags)
    return sortedTags
}

export function nrMetricsInReport(report) {
    let nrMetrics = 0
    Object.values(report.subjects).forEach((subject) => {
        nrMetrics += Object.keys(subject.metrics).length
    })
    return nrMetrics
}
nrMetricsInReport.propTypes = {
    report: reportPropType,
}

export function nrMetricsInReports(reports) {
    let nrMetrics = 0
    reports.forEach((report) => {
        nrMetrics += nrMetricsInReport(report)
    })
    return nrMetrics
}
nrMetricsInReport.propTypes = {
    reports: reportsPropType,
}

export function getMetricIssueIds(metric) {
    let issueIds = metric.issue_ids ?? []
    sortWithLocaleCompare(issueIds)
    return issueIds
}
getMetricIssueIds.propTypes = {
    metric: metricPropType,
}

export function capitalize(string) {
    return string.charAt(0).toUpperCase() + string.slice(1).replaceAll("_", " ")
}

export function pluralize(word, count) {
    // Pluralize (naively; it doesn't work for words like sheep) the word if count > 1
    return word + (count === 1 ? "" : "s")
}

export function scaledNumber(number) {
    const scale = ["", "k", "m"]
    const exponent = Math.floor(Math.log(number) / Math.log(1000))
    return (number / Math.pow(1000, exponent)).toFixed(0) + scale[exponent]
}

export function formatMetricValue(scale, value) {
    if (value === "?") {
        return value
    }
    if (scale === "count") {
        const number = Math.round(Number(value))
        return number.toLocaleString(undefined, { useGrouping: true })
    }
    if (scale === "float_rating") {
        return Number(value).toLocaleString(undefined, { maximumFractionDigits: 1 })
    }
    return value
}
formatMetricValue.propTypes = {
    scale: scalePropType,
    value: string,
}

export function formatMetricScale(metric, dataModel) {
    const scale = getMetricScale(metric, dataModel)
    return scale === "percentage" ? "%" : ""
}
formatMetricScale.propTypes = {
    metric: metricPropType,
    dataModel: dataModelPropType,
}

export function formatMetricScaleAndUnit(metric, dataModel, value) {
    const scale = formatMetricScale(metric, dataModel)
    const unit = getMetricUnit(metric, dataModel, value)
    const sep = unit ? " " : ""
    return `${scale}${sep}${unit}`
}
formatMetricScaleAndUnit.propTypes = {
    metric: metricPropType,
    dataModel: dataModelPropType,
    value: string,
}

export function days(timeInMs) {
    return Math.round(timeInMs / MILLISECONDS_PER_DAY)
}

export function reportUuidFromPath(pathname) {
    return decodeURI(pathname.slice(1))
}

export function isValidISODate(string) {
    if (/^\d{4}-\d{2}-\d{2}$/.test(string)) {
        const millisecondsSinceEpoch = Date.parse(string)
        return !Number.isNaN(millisecondsSinceEpoch)
    }
    return false
}

export function endOfDayFromISODateString(isoString) {
    if (!isValidISODate(isoString)) {
        return null
    }
    const date = new Date(isoString)
    date.setHours(23, 59, 59)
    return date
}

export function toISODateStringInCurrentTZ(date) {
    // Return an ISO date string without changing the timezone to UTC as Date.toISOString does
    return `${String(date.getFullYear())}-${String(date.getMonth() + 1).padStart(2, "0")}-${String(date.getDate()).padStart(2, "0")}`
}

export function getUserPermissions(username, email, reportDate, permissions) {
    if (username === null || reportDate !== null) {
        return []
    }
    return PERMISSIONS.filter((permission) => {
        const permittedUsers = permissions?.[permission] ?? []
        return permittedUsers.length === 0 ? true : permittedUsers.includes(username) || permittedUsers.includes(email)
    })
}

export function dropdownOptions(options) {
    return options.map((option) => ({ key: option, text: option, value: option }))
}

export function referenceDocumentationURL(name) {
    // Return a URL to the documentation for the metric/subject/source name
    const slug = `${name?.toLowerCase().replaceAll(/[\s_]/g, "-").replaceAll(/[()/]/g, "")}`
    return `${DOCUMENTATION_URL}/reference.html#${slug}`
}

export function addCounts(object1, object2) {
    // Assuming object1 and object2 are objects of the form {key1: count1, key2: count2, ...}, add them together
    if (JSON.stringify(Object.keys(object1)) !== JSON.stringify(Object.keys(object2))) {
        throw new Error("Can't add the counts of objects with different keys")
    }
    const result = {}
    Object.keys(object1).forEach((key) => {
        result[key] = object1[key] + object2[key]
    })
    return result
}

export function sum(object) {
    const list = Object.values(object) // Works for both arrays and objects
    return list.reduce((a, b) => a + b, 0)
}
sum.propTypes = {
    object: oneOf([arrayOf(number), objectOf(number)]),
}

export function copyAllComputedStyles(sourceNode, targetNode) {
    const sourceStyles = getComputedStyle(sourceNode)
    for (let i = 0; i < sourceStyles.length; i++) {
        const property = sourceStyles.item(i)
        targetNode.style[property] = sourceStyles.getPropertyValue(property)
    }

    // Recursively copy to children
    const sourceChildren = Array.from(sourceNode.children)
    const targetChildren = Array.from(targetNode.children)
    for (let i = 0; i < sourceChildren.length; i++) {
        copyAllComputedStyles(sourceChildren[i], targetChildren[i])
    }
}

export function createDragGhost(rowRef, event) {
    // ideally this helper function should be e2e tested
    if (!rowRef?.current) return

    const clonedRow = rowRef.current.cloneNode(true)
    copyAllComputedStyles(rowRef.current, clonedRow)

    const wrapper = document.createElement("table")
    const tbody = document.createElement("tbody")

    wrapper.appendChild(tbody)
    tbody.appendChild(clonedRow)

    wrapper.style.position = "absolute"
    wrapper.style.borderCollapse = "collapse"
    wrapper.style.tableLayout = "auto"
    wrapper.style.width = `${rowRef.current.offsetWidth}px`

    document.body.appendChild(wrapper)

    const rowRect = rowRef.current.getBoundingClientRect()
    const offsetX = event.clientX - rowRect.left
    const offsetY = event.clientY - rowRect.top
    const adjustedOffsetX = Math.max(0, offsetX)

    event.dataTransfer.setDragImage(wrapper, adjustedOffsetX, offsetY)

    setTimeout(() => {
        wrapper.remove()
    }, 0)
}
