import { string } from "prop-types"
import { Fragment } from "react"

import { StatusIcon } from "../measurement/StatusIcon"
import { childrenPropType, entityAttributePropType, entityPropType } from "../sharedPropTypes"
import { formatMetricValue } from "../utils"
import { HyperLink } from "../widgets/HyperLink"
import { TimeAgoWithDate } from "../widgets/TimeAgoWithDate"

function formatBoolean(value) {
    return value.toLowerCase() === "true" ? "✅" : ""
}
formatBoolean.propTypes = {
    value: string.isRequired,
}

function DateAttribute({ cellContents, type }) {
    return <TimeAgoWithDate dateFirst noTime={type === "date"} date={cellContents} />
}
DateAttribute.propTypes = {
    cellContents: string.isRequired,
    type: string.isRequired,
}

function PreWrapped({ children }) {
    return (
        <pre data-testid="pre-wrapped" style={{ whiteSpace: "pre-wrap", wordBreak: "break-word" }}>
            {children}
        </pre>
    )
}
PreWrapped.propTypes = {
    children: childrenPropType,
}

function BreakWord({ children }) {
    return <div style={{ wordBreak: "break-word" }}>{children}</div>
}
BreakWord.propTypes = {
    children: childrenPropType,
}

function formatValue(value, type) {
    // See the data model (components/shared_code/src/shared_data_model/meta/entity.py) for possible entity attribute
    // types. Note that if entity attribute types are removed old types need to be supported to allow for time travel.
    let formattedValue = value
    if (value) {
        if (type.includes("integer")) {
            formattedValue = formatMetricValue("count", value)
        }
        if (type.includes("percentage")) {
            formattedValue = formattedValue + "%"
        }
        if (type.includes("date")) {
            formattedValue = <DateAttribute cellContents={value} type={type} />
        }
        if (type === "float") {
            const number = Math.round(10 * Number(value)) / 10
            formattedValue = number.toLocaleString(undefined, { useGrouping: true })
        }
        if (type === "status") {
            formattedValue = <StatusIcon status={value} />
        }
    }
    if (type === "boolean") {
        formattedValue = formatBoolean(value)
    }
    return formattedValue
}

function formatAndLinkValue(value, url, type) {
    const formattedValue = formatValue(value, type)
    return url ? <HyperLink url={url}>{formattedValue}</HyperLink> : formattedValue
}

export function SourceEntityAttribute({ entity, entityAttribute }) {
    // Entity attribute values and URLs are strings, or lists of strings of equal length. See the data model.
    const value = entity[entityAttribute.key] ?? ""
    const url = entity[entityAttribute.url]
    const type = entityAttribute.type ?? ""
    let cellContents
    if (Array.isArray(value)) {
        const urls = Array.isArray(url) ? url : []
        cellContents = value.map((item, index) => (
            <Fragment key={urls[index] || item}>
                {index > 0 && ", "}
                {formatAndLinkValue(item, urls[index], type)}
            </Fragment>
        ))
    } else {
        cellContents = formatAndLinkValue(value, url, type)
    }
    return entityAttribute.pre ? <PreWrapped>{cellContents}</PreWrapped> : <BreakWord>{cellContents}</BreakWord>
}
SourceEntityAttribute.propTypes = {
    entity: entityPropType,
    entityAttribute: entityAttributePropType,
}
