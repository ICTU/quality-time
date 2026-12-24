import { MenuItem, Stack } from "@mui/material"
import Grid from "@mui/material/Grid"
import { func } from "prop-types"
import { useContext, useEffect, useRef, useState } from "react"

import { getReportIssueTrackerOptions, setReportIssueTrackerAttribute } from "../api/report"
import { DataModelContext } from "../context/DataModel"
import { accessGranted, EDIT_REPORT_PERMISSION, PermissionsContext } from "../context/Permissions"
import { SnackbarContext } from "../context/Snackbar"
import { MultipleChoiceField } from "../fields/MultipleChoiceField"
import { TextField } from "../fields/TextField"
import { reportPropType } from "../sharedPropTypes"
import { sourceTypeOption } from "../source/SourceTypeSelector"
import { HyperLink } from "../widgets/HyperLink"
import { WarningMessage } from "../widgets/WarningMessage"

const NONE_OPTION = {
    key: "None",
    text: "None",
    value: "None",
    content: "None",
}

// Fetch the issue tracker options for new issues from the API server
function useIssueTrackerOptions(report, reportUuid) {
    const showMessageRef = useRef(useContext(SnackbarContext))
    const [optionsReport, setOptionsReport] = useState(null) // The report that the current options were fetched for
    const [projectOptions, setProjectOptions] = useState([]) // Possible projects for new issues
    const [projectValid, setProjectValid] = useState(true) // Is the current project a possible project?
    const [issueTypeOptions, setIssueTypeOptions] = useState([]) // Possible issue types for new issues in the current project
    const [issueTypeValid, setIssueTypeValid] = useState(true) // Is the current issue type a possible issue type?
    const [mandatoryFields, setMandatoryFields] = useState([]) // Mandatory fields of the current issue type that Quality-time can't fill
    const [labelFieldSupported, setLabelFieldSupported] = useState(false) // Does the current issue type support labels?
    const [issueEpicOptions, setIssueEpicOptions] = useState([]) // Possible epic links for new issues in the current project
    const [issueEpicFieldSupported, setIssueEpicFieldSupported] = useState(false) // Does the current project and issue type support epic links?
    useEffect(() => {
        let didCancel = false
        getReportIssueTrackerOptions(reportUuid)
            .then(function (json) {
                if (!didCancel) {
                    setOptionsReport(report)
                    // For projects, use the project key as value to store because that's what users entered when this wasn't a single choice option yet
                    setProjectOptions(json.projects.map(({ key, name }) => ({ key: key, value: key, text: name })))
                    setProjectValid(
                        json.projects.some(({ key }) => key === report.issue_tracker?.parameters?.project_key),
                    )
                    // For issue types, use the id as value to store because the name depends on the language of the
                    // Jira user profile. Issue trackers configured before Quality-time stored the id may contain the
                    // issue type name, so also accept the name as valid issue type.
                    setIssueTypeOptions(
                        json.issue_types.map(({ key, name }) => ({
                            key: key,
                            value: key,
                            text: name,
                        })),
                    )
                    const currentIssueType = report.issue_tracker?.parameters?.issue_type
                    setIssueTypeValid(json.issue_types.some(({ key, name }) => [key, name].includes(currentIssueType)))
                    setIssueEpicOptions(json.epic_links.map(({ key, name }) => ({ key: key, value: key, text: name })))
                    setMandatoryFields(json.mandatory_fields.map((field) => field.name))
                    const fieldKeys = json.fields.map((field) => field.key)
                    setLabelFieldSupported(fieldKeys.includes("labels"))
                    const fieldNames = json.fields.map((field) => field.name.toLowerCase())
                    setIssueEpicFieldSupported(fieldNames.includes("epic link"))
                }
                return null
            })
            .catch((error) =>
                showMessageRef.current({
                    severity: "error",
                    title: "Could not fetch issue tracker options",
                    description: `${error}`,
                }),
            )
        return () => {
            didCancel = true
        }
    }, [report, reportUuid])
    return {
        issueEpicFieldSupported,
        issueEpicOptions,
        issueTypeOptions,
        issueTypeValid,
        labelFieldSupported,
        mandatoryFields,
        optionsLoaded: optionsReport === report,
        projectOptions,
        projectValid,
    }
}

export function IssueTracker({ report, reload }) {
    const dataModel = useContext(DataModelContext)
    const permissions = useContext(PermissionsContext)
    const disabled = !accessGranted(permissions, [EDIT_REPORT_PERMISSION])
    const reportUuid = report.report_uuid
    const {
        issueEpicFieldSupported,
        issueEpicOptions,
        issueTypeOptions,
        issueTypeValid,
        labelFieldSupported,
        mandatoryFields,
        optionsLoaded,
        projectOptions,
        projectValid,
    } = useIssueTrackerOptions(report, reportUuid)
    // Factory for onChange handlers that save the given issue tracker attribute
    const save = (attribute) => (value) => setReportIssueTrackerAttribute(reportUuid, attribute, value, reload)
    let trackerSources = Object.entries(dataModel.sources)
        .filter(([_sourceName, sourceType]) => {
            return sourceType.issue_tracker === true
        })
        .map(([sourceName, sourceType]) => sourceTypeOption(sourceName, sourceType))
    trackerSources.push(NONE_OPTION)
    const trackerSource = dataModel.sources[report.issue_tracker?.type]
    const privateTokenHelpUrl = trackerSource?.parameters?.private_token?.help_url
    const privateTokenHelp = (trackerSource?.private_token_help || privateTokenHelpUrl) && (
        <>
            {trackerSource?.private_token_help}{" "}
            {privateTokenHelpUrl && <HyperLink url={privateTokenHelpUrl}>How to configure a private token</HyperLink>}
        </>
    )
    // Only show the fields that the issue tracker supports. Show all fields, disabled, if there is no issue tracker.
    const showField = (key) => !trackerSource || trackerSource.issue_tracker_parameters?.includes(key)
    const projectKey = report.issue_tracker?.parameters?.project_key
    const issueType = report.issue_tracker?.parameters?.issue_type
    // If the issue type was stored by name instead of by id, select the option with that name
    const issueTypeIsId = issueTypeOptions.some((option) => option.value === issueType)
    const issueTypeValue = issueTypeIsId
        ? issueType
        : (issueTypeOptions.find((option) => option.text === issueType)?.value ?? issueType)
    const issueTypeName = issueTypeOptions.find((option) => option.value === issueTypeValue)?.text ?? issueType
    const epicLink = report.issue_tracker?.parameters?.epic_link
    const apiVersion = report.issue_tracker
        ? dataModel.sources[report.issue_tracker?.type]?.parameters?.api_version
        : {}
    const storyPointsField = report.issue_tracker
        ? dataModel.sources[report.issue_tracker?.type]?.parameters?.story_points_field
        : {}
    const storyPointsFieldHelp = storyPointsField?.help_url ? (
        <HyperLink url={storyPointsField.help_url}>How to find the id of a custom field</HyperLink>
    ) : (
        ""
    )
    // The onChange handler below would erronously save the string "None" as report.issue_tracker.type. That has been
    // fixed in v5.44.0, but we have to take into account that the database may still contain "None":
    const issueTrackerFieldDisabled = disabled || !report.issue_tracker?.type || report.issue_tracker?.type === "None"
    return (
        <Grid
            container
            spacing={{ xs: 1, sm: 1, md: 2 }}
            columns={{ xs: 1, sm: 2, md: 2 }}
            sx={{ alignItems: "flex-start" }}
        >
            <Grid size={{ xs: 1, sm: 1, md: 1 }}>
                <TextField
                    disabled={disabled}
                    id="tracker-type"
                    label="Issue tracker type"
                    onChange={(value) => save("type")(value === "None" ? "" : value)}
                    select
                    value={report.issue_tracker?.type ?? "None"}
                >
                    {trackerSources.map((source) => (
                        <MenuItem key={source.key} value={source.value}>
                            {source.content}
                        </MenuItem>
                    ))}
                </TextField>
            </Grid>
            {showField("url") && (
                <Grid size={{ xs: 1, sm: 1, md: 1 }}>
                    <TextField
                        id="tracker_url"
                        disabled={issueTrackerFieldDisabled}
                        label="Issue tracker URL"
                        onChange={save("url")}
                        required={!!report.issue_tracker?.type}
                        value={report.issue_tracker?.parameters?.url}
                    />
                </Grid>
            )}
            {showField("username") && (
                <Grid size={{ xs: 1, sm: 1, md: 1 }}>
                    <TextField
                        disabled={issueTrackerFieldDisabled}
                        id="tracker-username"
                        label="Username for basic authentication"
                        onChange={save("username")}
                        value={report.issue_tracker?.parameters?.username}
                    />
                </Grid>
            )}
            {showField("password") && (
                <Grid size={{ xs: 1, sm: 1, md: 1 }}>
                    <TextField
                        disabled={issueTrackerFieldDisabled}
                        id="tracker-password"
                        label="Password for basic authentication"
                        onChange={save("password")}
                        type="password"
                        value={report.issue_tracker?.parameters?.password}
                    />
                </Grid>
            )}
            {showField("private_token") && (
                <Grid size={{ xs: 1, sm: 1, md: 1 }}>
                    <TextField
                        disabled={issueTrackerFieldDisabled}
                        id="tracker-token"
                        helperText={privateTokenHelp}
                        label="Private token"
                        onChange={save("private_token")}
                        type="password"
                        value={report.issue_tracker?.parameters?.private_token}
                    />
                </Grid>
            )}
            {showField("api_version") && (
                <Grid size={{ xs: 1, sm: 1, md: 1 }}>
                    <TextField
                        disabled={issueTrackerFieldDisabled}
                        id="tracker-api-version"
                        label="API version"
                        onChange={save("api_version")}
                        select
                        value={report.issue_tracker?.parameters?.api_version || apiVersion?.default_value}
                    >
                        {(apiVersion?.values ?? []).map((value) => (
                            <MenuItem key={value} value={value}>
                                {value}
                            </MenuItem>
                        ))}
                    </TextField>
                </Grid>
            )}
            {showField("project_key") && (
                <Grid size={{ xs: 1, sm: 1, md: 1 }}>
                    <Stack spacing={2}>
                        <TextField
                            disabled={issueTrackerFieldDisabled}
                            error={!!report.issue_tracker?.type && projectKey && !projectValid}
                            helperText="The projects available for new issues are determined by the configured credentials"
                            id="tracker-project-key"
                            label="Project for new issues"
                            required={!!report.issue_tracker?.type}
                            placeholder="None"
                            onChange={save("project_key")}
                            select
                            value={projectKey}
                        >
                            {projectOptions.map((option) => (
                                <MenuItem key={option.key} value={option.value}>
                                    {option.text}
                                </MenuItem>
                            ))}
                        </TextField>
                        <WarningMessage
                            showIf={Boolean(
                                trackerSource &&
                                report.issue_tracker?.parameters?.url &&
                                optionsLoaded &&
                                projectOptions.length === 0,
                            )}
                            title="No projects found"
                        >
                            {`No projects matched the configured URL and credentials, so no project for new issues can be selected. ${trackerSource?.project_key_help ?? ""}`}
                        </WarningMessage>
                    </Stack>
                </Grid>
            )}
            {showField("issue_type") && (
                <Grid size={{ xs: 1, sm: 1, md: 1 }}>
                    <Stack spacing={2}>
                        <TextField
                            disabled={issueTrackerFieldDisabled}
                            error={!!report.issue_tracker?.type && issueType && !issueTypeValid}
                            helperText="The issue types available for new issues are determined by the selected project"
                            id="tracker-issue-type"
                            key={issueTypeValue} // Remount when the issue type name has been resolved to the issue type id
                            label="Issue type for new issues"
                            onChange={save("issue_type")}
                            placeholder="None"
                            required={!!report.issue_tracker?.type}
                            select
                            value={issueTypeValue}
                        >
                            {issueTypeOptions.map((option) => (
                                <MenuItem key={option.key} value={option.value}>
                                    {option.text}
                                </MenuItem>
                            ))}
                        </TextField>
                        <WarningMessage
                            showIf={Boolean(projectKey && issueType && mandatoryFields.length > 0)}
                            title="Mandatory fields not supported"
                        >
                            {`The issue type '${issueTypeName}' in project '${projectKey}' has mandatory fields that Quality-time cannot fill: ${mandatoryFields.join(", ")}. Creating issues will fail. Please select an issue type without mandatory fields.`}
                        </WarningMessage>
                    </Stack>
                </Grid>
            )}
            {showField("epic_link") && (
                <Grid size={{ xs: 1, sm: 1, md: 1 }}>
                    <Stack spacing={2}>
                        <TextField
                            disabled={issueTrackerFieldDisabled}
                            helperText="The epics available for new issues are determined by the selected project"
                            id="tracker-issue-epic-link"
                            label="Epic link for new issues"
                            onChange={save("epic_link")}
                            placeholder="None"
                            select
                            value={epicLink}
                        >
                            {issueEpicOptions.map((option) => (
                                <MenuItem key={option.key} value={option.value}>
                                    {option.text}
                                </MenuItem>
                            ))}
                        </TextField>
                        <WarningMessage
                            showIf={Boolean(projectKey && issueType && !issueEpicFieldSupported)}
                            title="Epic links not supported"
                        >
                            {`The issue type '${issueTypeName}' in project '${projectKey}' does not support adding epic links when creating issues, so no epic link will be added to new issues.`}
                        </WarningMessage>
                    </Stack>
                </Grid>
            )}
            {showField("issue_labels") && (
                <Grid size={{ xs: 1, sm: 1, md: 1 }}>
                    <Stack spacing={2}>
                        <MultipleChoiceField
                            disabled={issueTrackerFieldDisabled}
                            freeSolo
                            helperText={trackerSource?.issue_labels_help}
                            id="tracker-issue-labels"
                            label="Labels for new issues"
                            onChange={save("issue_labels")}
                            options={[]}
                            value={report.issue_tracker?.parameters?.issue_labels ?? []}
                        />
                        <WarningMessage
                            showIf={Boolean(projectKey && issueType && !labelFieldSupported)}
                            title="Labels not supported"
                        >
                            {`The issue type '${issueTypeName}' in project '${projectKey}' does not support adding labels when creating issues, so no labels will be added to new issues.`}
                        </WarningMessage>
                    </Stack>
                </Grid>
            )}
            {showField("story_points_field") && (
                <Grid size={{ xs: 1, sm: 1, md: 1 }}>
                    <TextField
                        disabled={issueTrackerFieldDisabled}
                        helperText={storyPointsFieldHelp}
                        id="tracker-story-points-field"
                        label={storyPointsField?.name ?? "Story points field (name or id)"}
                        onChange={save("story_points_field")}
                        value={report.issue_tracker?.parameters?.story_points_field || storyPointsField?.default_value}
                    />
                </Grid>
            )}
        </Grid>
    )
}
IssueTracker.propTypes = {
    reload: func,
    report: reportPropType,
}
