import { func, string } from "prop-types"
import { useContext } from "react"

import { setMetricAttribute } from "../api/metric"
import { DataModelContext } from "../context/DataModel"
import { accessGranted, EDIT_REPORT_PERMISSION, PermissionsContext } from "../context/Permissions"
import { TextField } from "../fields/TextField"
import { metricPropType, targetType } from "../sharedPropTypes"
import { formatMetricDirection, formatMetricScaleAndUnit, formatMetricValue, getMetricScale } from "../utils"

export function Target({ metric, metricUuid, reload, targetType }) {
    const dataModel = useContext(DataModelContext)
    const permissions = useContext(PermissionsContext)
    const disabled = !accessGranted(permissions, [EDIT_REPORT_PERMISSION])
    const metricDirection = formatMetricDirection(metric, dataModel)
    const targetValue = metric[targetType]
    const scale = getMetricScale(metric, dataModel)
    const metricType = dataModel.metrics[metric.type]
    const defaultTarget = metricType[targetType]
    const targetTypeLabel = { debt_target: "technical debt target", near_target: "near target", target: "target" }[
        targetType
    ]
    let helperText =
        defaultTarget === metric[targetType] || defaultTarget === undefined
            ? ""
            : `Default ${targetTypeLabel}: ${formatMetricValue(scale, defaultTarget)} ${formatMetricScaleAndUnit(metric, dataModel, defaultTarget)}`
    if (targetType === "debt_target") {
        helperText = "Accept technical debt if the metric value is equal to or better than the technical debt target."
    }
    if (scale === "version_number") {
        return (
            <TextField
                disabled={disabled}
                label={`Metric ${targetTypeLabel}`}
                startAdornment={metricDirection}
                onChange={(value) => setMetricAttribute(metricUuid, targetType, value, reload)}
                value={targetValue}
            />
        )
    } else {
        // Ratings are decimal numbers between 0.5 and 5.5 stars, other scales are whole numbers
        const isRating = scale === "float_rating"
        const max = { float_rating: 5.5, percentage: 100 }[scale] ?? null
        return (
            <TextField
                disabled={disabled}
                endAdornment={formatMetricScaleAndUnit(metric, dataModel, targetValue)}
                helperText={helperText}
                label={`Metric ${targetTypeLabel}`}
                max={max}
                min={isRating ? 0.5 : 0}
                step={isRating ? 0.1 : 1}
                onChange={(value) => setMetricAttribute(metricUuid, targetType, value, reload)}
                startAdornment={metricDirection}
                type="number"
                value={targetValue}
            />
        )
    }
}
Target.propTypes = {
    metric: metricPropType,
    metricUuid: string,
    reload: func,
    targetType: targetType,
}
