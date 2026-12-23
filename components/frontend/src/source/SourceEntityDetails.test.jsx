import { LocalizationProvider } from "@mui/x-date-pickers"
import { AdapterDayjs } from "@mui/x-date-pickers/AdapterDayjs"
import { render, screen } from "@testing-library/react"
import userEvent from "@testing-library/user-event"
import dayjs from "dayjs"
import { vi } from "vitest"

import { dataModelWithCountScale as dataModel } from "../__fixtures__/fixtures"
import * as sourceApi from "../api/source"
import { DataModelContext } from "../context/DataModel"
import { EDIT_ENTITY_PERMISSION, PermissionsContext } from "../context/Permissions"
import {
    clickText,
    enterLabeledText,
    expectDisplayValue,
    expectNoAccessibilityViolations,
    expectNoText,
    expectText,
    mouseDownText,
    typeLabeledText,
} from "../testUtils"
import { SourceEntityDetails } from "./SourceEntityDetails"

const reload = vi.fn

function renderSourceEntityDetails({ report = null, status = "unconfirmed", statusEndDate = null } = {}) {
    return render(
        <LocalizationProvider dateAdapter={AdapterDayjs}>
            <DataModelContext value={dataModel}>
                <PermissionsContext value={[EDIT_ENTITY_PERMISSION]}>
                    <SourceEntityDetails
                        metricUuid="metric_uuid"
                        sourceUuid="source_uuid"
                        entity={{ key: "key" }}
                        entityUserData={{ rationale: "", status: status, statusEndDate: statusEndDate }}
                        name="violation"
                        reload={reload}
                        report={report}
                    />
                </PermissionsContext>
            </DataModelContext>
        </LocalizationProvider>,
    )
}

beforeEach(() => {
    vi.spyOn(sourceApi, "setSourceEntityAttribute")
})

it("has no accessibility violations", async () => {
    const { container } = renderSourceEntityDetails()
    await expectNoAccessibilityViolations(container)
})

it("shows the default desired response times when the report has no desired response times", async () => {
    renderSourceEntityDetails()
    mouseDownText("Unconfirm")
    const expectedMenuItemDescriptions = [
        "This violation has been reviewed and should be addressed within 180 days.",
        "Ignore this violation for 7 days because it has been fixed or will be fixed shortly.",
        'Ignore this "violation" for 180 days because it has been incorrectly identified as violation.',
        "Ignore this violation for 180 days because it will not be fixed.",
    ]
    expectedMenuItemDescriptions.forEach((description) => {
        expectText(description)
    })
})

it("shows the configured desired response times", async () => {
    const report = { desired_response_times: { confirmed: "2", fixed: "4", false_positive: "600", wont_fix: "100" } }
    renderSourceEntityDetails({ report: report })
    mouseDownText("Unconfirm")
    const expectedMenuItemDescriptions = [
        "This violation has been reviewed and should be addressed within 2 days.",
        "Ignore this violation for 4 days because it has been fixed or will be fixed shortly.",
        'Ignore this "violation" for 600 days because it has been incorrectly identified as violation.',
        "Ignore this violation for 100 days because it will not be fixed.",
    ]
    expectedMenuItemDescriptions.forEach((description) => {
        expectText(description)
    })
})

it("shows no desired response times when the report has been configured to not have desired response times", async () => {
    const report = { desired_response_times: { confirmed: null, fixed: null, false_positive: null, wont_fix: null } }
    renderSourceEntityDetails({ report: report })
    mouseDownText("Unconfirm")
    const expectedMenuItemDescriptions = [
        "This violation has been reviewed and should be addressed.",
        "Ignore this violation because it has been fixed or will be fixed shortly.",
        'Ignore this "violation" because it has been incorrectly identified as violation.',
        "Ignore this violation because it will not be fixed.",
    ]
    expectedMenuItemDescriptions.forEach((description) => {
        expectText(description)
    })
})

it("does not show the temporarily suppressed status if the entity is not temporarily suppressed", async () => {
    renderSourceEntityDetails()
    mouseDownText("Unconfirm")
    expectNoText(/temporarily ignored/)
})

it("shows the temporarily suppressed status as disabled option if the entity is temporarily suppressed", async () => {
    renderSourceEntityDetails({ status: "temporarily_suppressed", statusEndDate: "30000101" })
    mouseDownText("Temporarily suppressed")
    expectText("This violation is new and temporarily ignored to give developers the opportunity to fix it.", 2)
    const options = screen.getAllByRole("option")
    expect(options[options.length - 1]).toHaveAttribute("aria-disabled", "true")
})

it("changes the status of a temporarily suppressed entity", async () => {
    renderSourceEntityDetails({ status: "temporarily_suppressed", statusEndDate: "30000101" })
    mouseDownText("Temporarily suppressed")
    clickText(/Confirm/)
    expect(sourceApi.setSourceEntityAttribute).toHaveBeenCalledWith(
        "metric_uuid",
        "source_uuid",
        "key",
        "status",
        "confirmed",
        reload,
    )
})

it("changes the entity status", async () => {
    renderSourceEntityDetails()
    mouseDownText("Unconfirm")
    clickText(/Confirm/)
    expect(sourceApi.setSourceEntityAttribute).toHaveBeenCalledWith(
        "metric_uuid",
        "source_uuid",
        "key",
        "status",
        "confirmed",
        reload,
    )
})

it("shows the entity status end date", async () => {
    renderSourceEntityDetails({ statusEndDate: "20250112" })
    expectDisplayValue("01/12/2025")
})

it("changes the entity status end date", async () => {
    renderSourceEntityDetails()
    await enterLabeledText(/Violation status end date/, "01012222", {}, 0)
    expect(sourceApi.setSourceEntityAttribute).toHaveBeenCalledWith(
        "metric_uuid",
        "source_uuid",
        "key",
        "status_end_date",
        dayjs("2222-01-01"),
        reload,
    )
})

it("changes the rationale", async () => {
    renderSourceEntityDetails()
    await typeLabeledText(/rationale/, "Rationale")
    await userEvent.tab()
    expect(sourceApi.setSourceEntityAttribute).toHaveBeenCalledWith(
        "metric_uuid",
        "source_uuid",
        "key",
        "rationale",
        "Rationale",
        reload,
    )
})
