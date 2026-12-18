import { string } from "prop-types"

import { entityPropType, entityStatusPropType, sourcePropType } from "../sharedPropTypes"

export const IGNORABLE_SOURCE_ENTITY_STATUSES = ["false_positive", "fixed", "wont_fix", "temporarily_suppressed"]

export const SOURCE_ENTITY_STATUS_NAME = {
    unconfirmed: "Unconfirmed",
    confirmed: "Confirmed",
    fixed: "Fixed",
    false_positive: "False positive",
    wont_fix: "Won't fix",
    temporarily_suppressed: "Temporarily suppressed",
}

export const SOURCE_ENTITY_STATUS_ACTION = {
    unconfirmed: "Unconfirm",
    confirmed: "Confirm",
    fixed: "Mark as fixed",
    false_positive: "Mark as false positive",
    wont_fix: "Mark as won't fix",
    temporarily_suppressed: "Temporarily suppressed", // Only Quality-time can temporarily suppress entities
}

export const SOURCE_ENTITY_STATUS_DESCRIPTION = {
    // Unconfirmed is missing because these descriptions are only used for the desired response times at the moment
    confirmed: "Confirmed means that an entity has been reviewed and should be dealt with.",
    fixed: "Fixed means that an entity can be ignored because it has been fixed, or will be fixed shortly, and thus disappear.",
    false_positive:
        "False positive means an entity has been incorrectly identified as a problem and should be ignored.",
    wont_fix: "Won't fix means that an entity can be ignored because it will not be fixed.",
    temporarily_suppressed:
        "Temporarily suppressed means that a new entity is ignored for a number of days, as configured in the source, to give developers the opportunity to fix it.",
}

function dateHasPassed(dateString) {
    return new Date(dateString) < new Date()
}

export function entityStatus(source, entity) {
    const status = source.entity_user_data?.[entity.key]?.status ?? "unconfirmed"
    if (status === "temporarily_suppressed" && dateHasPassed(entityStatusEndDate(source, entity))) {
        return "unconfirmed" // Temporary suppressions are set by Quality-time and expire into unconfirmed
    }
    return status
}
entityStatus.propTypes = {
    source: sourcePropType,
    entity: entityPropType,
}

export function entityStatusEndDate(source, entity) {
    return source.entity_user_data?.[entity.key]?.status_end_date ?? ""
}
entityStatusEndDate.propTypes = {
    source: sourcePropType,
    entity: entityPropType,
}

export function entityStatusRationale(source, entity) {
    return source.entity_user_data?.[entity.key]?.rationale ?? ""
}
entityStatusRationale.propTypes = {
    source: sourcePropType,
    entity: entityPropType,
}

export function entityUserData(source, entity) {
    return {
        status: entityStatus(source, entity),
        statusEndDate: entityStatusEndDate(source, entity),
        rationale: entityStatusRationale(source, entity),
    }
}
entityUserData.propTypes = {
    source: sourcePropType,
    entity: entityPropType,
}

export function entityCanBeIgnored(status, statusEndDateString) {
    if (dateHasPassed(statusEndDateString)) {
        return false
    }
    return IGNORABLE_SOURCE_ENTITY_STATUSES.includes(status)
}
entityCanBeIgnored.propTypes = {
    status: entityStatusPropType,
    statusEndDateString: string,
}
