import { MenuItem } from "@mui/material"
import Grid from "@mui/material/Grid"
import { DatePicker } from "@mui/x-date-pickers"
import dayjs from "dayjs"
import { func, node, oneOf, string } from "prop-types"
import { useContext } from "react"

import { setSourceEntityAttribute } from "../api/source"
import { DataModelContext } from "../context/DataModel"
import { accessGranted, EDIT_ENTITY_PERMISSION, PermissionsContext } from "../context/Permissions"
import { TextField } from "../fields/TextField"
import {
    dataModelPropType,
    entityPropType,
    entityStatusPropType,
    entityUserDataPropType,
    reportPropType,
} from "../sharedPropTypes"
import { capitalize, formatDays, getDesiredResponseTime } from "../utils"
import { Header } from "../widgets/Header"
import { SOURCE_ENTITY_STATUS_ACTION, SOURCE_ENTITY_STATUS_NAME } from "./source_entity_status"

function entityStatusOption(status, subheader) {
    return {
        key: status,
        text: SOURCE_ENTITY_STATUS_NAME[status],
        value: status,
        content: <Header level="h4" header={SOURCE_ENTITY_STATUS_ACTION[status]} subheader={subheader} />,
    }
}
entityStatusOption.propTypes = {
    status: entityStatusPropType,
    subheader: node,
}

function responseTimeClause(report, dataModel, status, prefix = "for") {
    const responseTime = getDesiredResponseTime(report, status, dataModel)
    return responseTime === null ? "" : ` ${prefix} ${formatDays(responseTime)}`
}
responseTimeClause.propTypes = {
    dataModel: dataModelPropType,
    status: entityStatusPropType,
    report: reportPropType,
    prefix: oneOf(["for", "within"]),
}

function entityStatusOptions(entityType, report, dataModel, status) {
    const options = [
        entityStatusOption(
            "unconfirmed",
            `This ${entityType} should be reviewed in order to decide what to do with it.`,
        ),
        entityStatusOption(
            "confirmed",
            `This ${entityType} has been reviewed and should be addressed${responseTimeClause(report, dataModel, "confirmed", "within")}.`,
        ),
        entityStatusOption(
            "fixed",
            `Ignore this ${entityType}${responseTimeClause(report, dataModel, "fixed")} because it has been fixed or will be fixed shortly.`,
        ),
        entityStatusOption(
            "false_positive",
            // If the user marks then entity status as false positive, apparently the entity type is incorrect,
            // hence the false positive option has quotes around the entity type:
            `Ignore this "${entityType}"${responseTimeClause(report, dataModel, "false_positive")} because it has been incorrectly identified as ${entityType}.`,
        ),
        entityStatusOption(
            "wont_fix",
            `Ignore this ${entityType}${responseTimeClause(report, dataModel, "wont_fix")} because it will not be fixed.`,
        ),
    ]
    if (status === "temporarily_suppressed") {
        // Only Quality-time can temporarily suppress entities, so only show the option if the entity is suppressed
        options.push({
            ...entityStatusOption(
                "temporarily_suppressed",
                `This ${entityType} is new and temporarily ignored to give developers the opportunity to fix it.`,
            ),
            disabled: true,
        })
    }
    return options
}
entityStatusOptions.propTypes = {
    dataModel: dataModelPropType,
    entityType: string,
    report: reportPropType,
    status: entityStatusPropType,
}

export function SourceEntityDetails({ entity, entityUserData, metricUuid, name, reload, report, sourceUuid }) {
    const dataModel = useContext(DataModelContext)
    const permissions = useContext(PermissionsContext)
    const disabled = !accessGranted(permissions, [EDIT_ENTITY_PERMISSION])
    const { rationale, status, statusEndDate } = entityUserData
    return (
        <Grid container spacing={{ xs: 1, sm: 2, md: 2 }} columns={{ xs: 4, sm: 8, md: 12 }} sx={{ margin: "10px" }}>
            <Grid size={{ xs: 1, sm: 2, md: 3 }}>
                <TextField
                    disabled={disabled}
                    label={`${capitalize(name)} status`}
                    onChange={(value) =>
                        setSourceEntityAttribute(metricUuid, sourceUuid, entity.key, "status", value, reload)
                    }
                    select
                    value={status}
                >
                    {entityStatusOptions(name, report, dataModel, status).map((option) => (
                        <MenuItem disabled={option.disabled} key={option.key} value={option.value}>
                            {option.content}
                        </MenuItem>
                    ))}
                </TextField>
            </Grid>
            <Grid size={{ xs: 1, sm: 2, md: 3 }}>
                <DatePicker
                    defaultValue={statusEndDate ? dayjs(statusEndDate) : null}
                    disabled={disabled}
                    label={`${capitalize(name)} status end date`}
                    onChange={(value) =>
                        setSourceEntityAttribute(metricUuid, sourceUuid, entity.key, "status_end_date", value, reload)
                    }
                    slotProps={{
                        field: { clearable: true },
                        textField: {
                            helperText: `Consider the status of this ${name} to be 'Unconfirmed' after the selected date.`,
                        },
                    }}
                    sx={{ width: "100%" }}
                    timezone="default"
                />
            </Grid>
            <Grid size={{ xs: 2, sm: 4, md: 6 }}>
                <TextField
                    disabled={disabled}
                    id={`${entity.key}-rationale`}
                    label={`${capitalize(name)} status rationale`}
                    multiline
                    onChange={(value) =>
                        setSourceEntityAttribute(metricUuid, sourceUuid, entity.key, "rationale", value, reload)
                    }
                    value={rationale}
                />
            </Grid>
        </Grid>
    )
}
SourceEntityDetails.propTypes = {
    entity: entityPropType,
    entityUserData: entityUserDataPropType,
    metricUuid: string,
    name: string,
    reload: func,
    report: reportPropType,
    sourceUuid: string,
}
