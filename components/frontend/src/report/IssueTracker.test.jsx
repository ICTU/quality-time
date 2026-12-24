import { act, render, screen } from "@testing-library/react"
import { vi } from "vitest"

import * as reportApi from "../api/report"
import { DataModelContext } from "../context/DataModel"
import { EDIT_REPORT_PERMISSION, PermissionsContext } from "../context/Permissions"
import {
    clickText,
    enterLabeledText,
    expectNoAccessibilityViolations,
    expectNoText,
    expectText,
    mouseDownLabeledElement,
} from "../testUtils"
import { SnackbarAlerts } from "../widgets/SnackbarAlerts"
import { IssueTracker } from "./IssueTracker"

beforeEach(() => {
    vi.spyOn(reportApi, "setReportIssueTrackerAttribute")
    vi.spyOn(reportApi, "getReportIssueTrackerOptions").mockImplementation(() =>
        Promise.resolve({
            projects: [{ key: "PRJ", name: "Project name" }],
            issue_types: [{ key: "10001", name: "Bug" }],
            fields: [{ key: "labels", name: "Labels" }],
            mandatory_fields: [],
            epic_links: [{ key: "FOO-420", name: "FOO-420" }],
        }),
    )
})

const reload = vi.fn()

function createIssueTracker({
    report = { report_uuid: "report_uuid", title: "Report" },
    helpUrl = "",
    storyPointsHelpUrl = "",
} = {}) {
    return (
        <DataModelContext
            value={{
                sources: {
                    jira: {
                        name: "Jira",
                        issue_tracker: true,
                        issue_tracker_parameters: [
                            "url",
                            "username",
                            "password",
                            "private_token",
                            "api_version",
                            "project_key",
                            "issue_type",
                            "epic_link",
                            "issue_labels",
                            "story_points_field",
                        ],
                        issue_labels_help: "Spaces will be replaced by underscores in Jira",
                        parameters: {
                            private_token: { help_url: helpUrl },
                            api_version: { default_value: "v2", values: ["v2", "v3"] },
                            story_points_field: {
                                name: "Story points field (name or id)",
                                default_value: "Story Points",
                                help_url: storyPointsHelpUrl,
                            },
                        },
                    },
                    other_tracker: {
                        name: "Other tracker",
                        issue_tracker: true,
                        issue_tracker_parameters: ["url", "private_token", "project_key", "issue_type", "issue_labels"],
                        private_token_help: "Creating issues requires a token with the api scope.",
                        project_key_help: "Only projects with issues enabled can be selected.",
                        parameters: {},
                    },
                },
            }}
        >
            <PermissionsContext value={[EDIT_REPORT_PERMISSION]}>
                <SnackbarAlerts messages={[]}>
                    <IssueTracker report={report} reload={reload} />
                </SnackbarAlerts>
            </PermissionsContext>
        </DataModelContext>
    )
}

async function renderIssueTracker(props) {
    let result
    await act(async () => {
        result = render(createIssueTracker(props))
    })
    return result
}

const reportWithIssueTracker = {
    report_uuid: "report_uuid",
    title: "Report",
    issue_tracker: { type: "jira" },
}

it("has no accessibility violations", async () => {
    const { container } = await renderIssueTracker()
    await expectNoAccessibilityViolations(container)
})

it("sets the issue tracker type", async () => {
    await renderIssueTracker()
    mouseDownLabeledElement(/Issue tracker type/)
    clickText("Jira")
    expect(reportApi.setReportIssueTrackerAttribute).toHaveBeenLastCalledWith("report_uuid", "type", "jira", reload)
    clickText("None")
    expect(reportApi.setReportIssueTrackerAttribute).toHaveBeenLastCalledWith("report_uuid", "type", "", reload)
})

function expectIssueTrackerFieldsToBeDisabled() {
    const textFields = [
        /URL/,
        /Username/,
        /Password/,
        /Private token/,
        /API version/,
        /Labels for new issues/,
        /Story points field/,
    ]
    textFields.forEach((field) => expect(screen.getByLabelText(field)).toBeDisabled())
    const selectionFields = [/Project for new issues/, /Issue type/, /Epic link/]
    selectionFields.forEach((field) => expect(screen.getByLabelText(field).nextSibling).toBeDisabled())
}

it("cannot edit issue tracker fields without picking an issue tracker type", async () => {
    await renderIssueTracker()
    expectIssueTrackerFieldsToBeDisabled()
})

it("cannot edit issue tracker fields if the issue tracker type is None", async () => {
    await renderIssueTracker({
        report_uuid: "report_uuid",
        title: "Report",
        issue_tracker: { type: "None" },
    })
    expectIssueTrackerFieldsToBeDisabled()
})

it("shows all fields if the issue tracker supports all fields", async () => {
    await renderIssueTracker({ report: reportWithIssueTracker })
    const fields = [
        /URL/,
        /Username/,
        /Password/,
        /Private token/,
        /API version/,
        /Project for new issues/,
        /Issue type/,
        /Epic link/,
        /Labels for new issues/,
        /Story points field/,
    ]
    fields.forEach((field) => expect(screen.getByLabelText(field)).toBeInTheDocument())
    expectText(/Spaces will be replaced by underscores in Jira/)
})

it("shows only the fields that the issue tracker supports", async () => {
    await renderIssueTracker({
        report: { report_uuid: "report_uuid", title: "Report", issue_tracker: { type: "other_tracker" } },
    })
    const supportedFields = [
        /URL/,
        /Private token/,
        /Project for new issues/,
        /Issue type for new issues/,
        /Labels for new issues/,
    ]
    supportedFields.forEach((field) => expect(screen.getByLabelText(field)).toBeInTheDocument())
    const unsupportedFields = [/Username/, /Password/, /API version/, /Epic link/, /Story points field/]
    unsupportedFields.forEach((field) => expect(screen.queryByLabelText(field)).not.toBeInTheDocument())
    expectNoText(/underscores in Jira/)
    expectText(/Creating issues requires a token with the api scope/)
})

it("sets the issue tracker url", async () => {
    await renderIssueTracker({ report: reportWithIssueTracker })
    await enterLabeledText(/URL/, "https://jira.example.org")
    expect(reportApi.setReportIssueTrackerAttribute).toHaveBeenLastCalledWith(
        "report_uuid",
        "url",
        "https://jira.example.org",
        reload,
    )
})

it("sets the issue tracker username", async () => {
    await renderIssueTracker({ report: reportWithIssueTracker })
    expect(screen.getByLabelText(/Username/)).not.toBeDisabled()
    await enterLabeledText(/Username/, "janedoe")
    expect(reportApi.setReportIssueTrackerAttribute).toHaveBeenLastCalledWith(
        "report_uuid",
        "username",
        "janedoe",
        reload,
    )
})

it("sets the issue tracker password", async () => {
    await renderIssueTracker({ report: reportWithIssueTracker })
    await enterLabeledText(/Password/, "secret")
    expect(reportApi.setReportIssueTrackerAttribute).toHaveBeenLastCalledWith(
        "report_uuid",
        "password",
        "secret",
        reload,
    )
})

it("sets the issue tracker private token", async () => {
    await renderIssueTracker({ report: reportWithIssueTracker })
    await enterLabeledText(/Private token/, "secret")
    expect(reportApi.setReportIssueTrackerAttribute).toHaveBeenLastCalledWith(
        "report_uuid",
        "private_token",
        "secret",
        reload,
    )
})

it("does not show the issue tracker private token help url if there is no issue tracker", async () => {
    const { container } = await renderIssueTracker({
        report: { report_uuid: "report_uuid", title: "Report", issue_tracker: {} },
        helpUrl: "https://help.example.org",
    })
    expect(container.querySelector("a")).toBeNull()
})

it("does not show the issue tracker private token help url if the data model has no help url", async () => {
    const { container } = await renderIssueTracker()
    expect(container.querySelector("a")).toBeNull()
})

it("shows the issue tracker private token help url", async () => {
    const { container } = await renderIssueTracker({
        report: reportWithIssueTracker,
        helpUrl: "https://help.example.org",
    })
    expect(container.querySelector("a")).toHaveAttribute("href", "https://help.example.org")
})

it("shows the default issue tracker story points field", async () => {
    await renderIssueTracker({ report: reportWithIssueTracker })
    expect(screen.getByLabelText(/Story points field/)).toHaveValue("Story Points")
})

it("sets the issue tracker story points field", async () => {
    await renderIssueTracker({ report: reportWithIssueTracker })
    await enterLabeledText(/Story points field/, "customfield_10016", {
        initialSelectionStart: 0,
        initialSelectionEnd: 100,
    })
    expect(reportApi.setReportIssueTrackerAttribute).toHaveBeenLastCalledWith(
        "report_uuid",
        "story_points_field",
        "customfield_10016",
        reload,
    )
})

it("shows the issue tracker story points field help url", async () => {
    await renderIssueTracker({ report: reportWithIssueTracker, storyPointsHelpUrl: "https://help.example.org/field" })
    expect(screen.getByText(/How to find the id of a custom field/).closest("a")).toHaveAttribute(
        "href",
        "https://help.example.org/field",
    )
})

it("sets the issue tracker API version", async () => {
    await renderIssueTracker({ report: reportWithIssueTracker })
    mouseDownLabeledElement(/API version/)
    clickText(/v3/)
    expect(reportApi.setReportIssueTrackerAttribute).toHaveBeenLastCalledWith(
        "report_uuid",
        "api_version",
        "v3",
        reload,
    )
})

it("sets the issue tracker project", async () => {
    await renderIssueTracker({ report: reportWithIssueTracker, helpUrl: "https://help" })
    mouseDownLabeledElement(/Project for new issues/)
    clickText(/Project name/)
    expect(reportApi.setReportIssueTrackerAttribute).toHaveBeenLastCalledWith(
        "report_uuid",
        "project_key",
        "PRJ",
        reload,
    )
})

it("sets the issue tracker issue type", async () => {
    await renderIssueTracker({ report: reportWithIssueTracker, helpUrl: "https://help" })
    mouseDownLabeledElement(/Issue type/)
    clickText(/Bug/)
    expect(reportApi.setReportIssueTrackerAttribute).toHaveBeenLastCalledWith(
        "report_uuid",
        "issue_type",
        "10001",
        reload,
    )
})

function reportWithIssueType(issueType) {
    return {
        report_uuid: "report_uuid",
        title: "Report",
        issue_tracker: { type: "jira", parameters: { project_key: "PRJ", issue_type: issueType } },
    }
}

it("shows the issue type stored by id", async () => {
    await renderIssueTracker({ report: reportWithIssueType("10001") })
    expect(screen.getByLabelText(/Issue type/)).toHaveTextContent("Bug")
    expect(screen.getByDisplayValue("10001")).toBeValid()
})

it("shows the issue type stored by name", async () => {
    await renderIssueTracker({ report: reportWithIssueType("Bug") })
    expect(screen.getByLabelText(/Issue type/)).toHaveTextContent("Bug")
    expect(screen.getByDisplayValue("10001")).toBeValid()
})

function mockNoProjects() {
    reportApi.getReportIssueTrackerOptions.mockImplementation(() =>
        Promise.resolve({ projects: [], issue_types: [], fields: [], mandatory_fields: [], epic_links: [] }),
    )
}

function reportWithTrackerUrl(type) {
    return {
        report_uuid: "report_uuid",
        title: "Report",
        issue_tracker: { type: type, parameters: { url: "https://tracker.example.org" } },
    }
}

it("shows a warning if there are no projects", async () => {
    mockNoProjects()
    await renderIssueTracker({ report: reportWithTrackerUrl("jira") })
    expectText(/No projects matched the configured URL and credentials/)
    expectNoText(/undefined/)
})

it("explains which projects can be selected if there are no projects", async () => {
    mockNoProjects()
    await renderIssueTracker({ report: reportWithTrackerUrl("other_tracker") })
    expectText(/Only projects with issues enabled can be selected/)
})

it("does not show the no projects warning if there are projects", async () => {
    await renderIssueTracker({ report: reportWithTrackerUrl("jira") })
    expectNoText(/No projects matched/)
})

it("does not show the no projects warning without issue tracker url", async () => {
    mockNoProjects()
    await renderIssueTracker({ report: reportWithIssueTracker })
    expectNoText(/No projects matched/)
})

it("does not show the no projects warning while the projects are being fetched", async () => {
    reportApi.getReportIssueTrackerOptions.mockImplementation(() => new Promise(() => {}))
    await renderIssueTracker({ report: reportWithTrackerUrl("jira") })
    expectNoText(/No projects matched/)
})

it("shows an error if the issue type is not available", async () => {
    await renderIssueTracker({ report: reportWithIssueType("Taak") })
    expect(screen.getByDisplayValue("Taak")).toBeInvalid()
})

it("sets the issue tracker issue labels", async () => {
    await renderIssueTracker({ report: reportWithIssueTracker, helpUrl: "https://help" })
    await enterLabeledText(/Labels/, "Label")
    expect(reportApi.setReportIssueTrackerAttribute).toHaveBeenLastCalledWith(
        "report_uuid",
        "issue_labels",
        ["Label"],
        reload,
    )
})

it("sets the issue tracker epic link", async () => {
    await renderIssueTracker({ report: reportWithIssueTracker, helpUrl: "https://help" })
    mouseDownLabeledElement(/Epic link/)
    clickText(/FOO-420/)
    expect(reportApi.setReportIssueTrackerAttribute).toHaveBeenLastCalledWith(
        "report_uuid",
        "epic_link",
        "FOO-420",
        reload,
    )
})

it("does not show the issue labels warning without tracker project", async () => {
    await renderIssueTracker({ report: reportWithIssueTracker })
    expectNoText(/Labels not supported/)
})

it("does not show the issue labels warning without issue type", async () => {
    await renderIssueTracker({
        report: {
            report_uuid: "report_uuid",
            title: "Report",
            issue_tracker: { type: "jira", parameters: { project_key: "PRJ" } },
        },
    })
    expectNoText(/Labels not supported/)
})

it("does not show the issue labels warning with issue type that supports labels", async () => {
    await renderIssueTracker({
        report: {
            report_uuid: "report_uuid",
            title: "Report",
            issue_tracker: {
                type: "jira",
                parameters: { project_key: "PRJ", issue_type: "Bug" },
            },
        },
    })
    expectNoText(/Labels not supported/)
})

it("does show the issue labels warning with issue type that does not support labels", async () => {
    reportApi.getReportIssueTrackerOptions.mockImplementation(() =>
        Promise.resolve({
            projects: [{ key: "PRJ", name: "Project name" }],
            issue_types: [{ key: "Bug", name: "Bug" }],
            fields: [],
            mandatory_fields: [],
            epic_links: [],
        }),
    )
    await renderIssueTracker({
        report: {
            report_uuid: "report_uuid",
            title: "Report",
            issue_tracker: {
                type: "jira",
                parameters: { project_key: "PRJ", issue_type: "Bug" },
            },
        },
    })
    expectText(/Labels not supported/)
})

it("does not show the mandatory fields warning with issue type without mandatory fields", async () => {
    await renderIssueTracker({
        report: {
            report_uuid: "report_uuid",
            title: "Report",
            issue_tracker: { type: "jira", parameters: { project_key: "PRJ", issue_type: "10001" } },
        },
    })
    expectNoText(/Mandatory fields not supported/)
})

it("shows the mandatory fields warning with issue type with mandatory fields", async () => {
    reportApi.getReportIssueTrackerOptions.mockImplementation(() =>
        Promise.resolve({
            projects: [{ key: "PRJ", name: "Project name" }],
            issue_types: [{ key: "10001", name: "Bug" }],
            fields: [],
            mandatory_fields: [
                { key: "customfield_1", name: "Team" },
                { key: "customfield_2", name: "Sprint" },
            ],
            epic_links: [],
        }),
    )
    await renderIssueTracker({
        report: {
            report_uuid: "report_uuid",
            title: "Report",
            issue_tracker: { type: "jira", parameters: { project_key: "PRJ", issue_type: "10001" } },
        },
    })
    expectText(/Mandatory fields not supported/)
    expectText(/The issue type 'Bug' in project 'PRJ' has mandatory fields that Quality-time cannot fill: Team, Sprint/)
})

it("ignores stale fetch responses when props change", async () => {
    let resolveStale
    reportApi.getReportIssueTrackerOptions
        .mockImplementationOnce(() => new Promise((resolve) => (resolveStale = resolve)))
        .mockImplementation(() =>
            Promise.resolve({
                projects: [
                    { key: "FRESH-A", name: "Fresh project A" },
                    { key: "FRESH-B", name: "Fresh project B" },
                ],
                issue_types: [],
                fields: [],
                mandatory_fields: [],
                epic_links: [],
            }),
        )
    const { rerender } = await renderIssueTracker({
        report: { report_uuid: "uuid1", title: "Report", issue_tracker: { type: "jira" } },
    })
    await act(async () =>
        rerender(
            createIssueTracker({
                report: { report_uuid: "uuid2", title: "Report", issue_tracker: { type: "jira" } },
            }),
        ),
    )
    await act(async () =>
        resolveStale({
            projects: [{ key: "STALE", name: "Stale project" }],
            issue_types: [],
            fields: [],
            mandatory_fields: [],
            epic_links: [],
        }),
    )
    mouseDownLabeledElement(/Project for new issues/)
    expectText(/Fresh project A/)
    expectText(/Fresh project B/)
    expectNoText(/Stale project/)
})
