import { render, screen } from "@testing-library/react"
import userEvent from "@testing-library/user-event"
import { vi } from "vitest"

import * as fetchServerApi from "../api/fetch_server_api"
import { DataModelContext } from "../context/DataModel"
import { EDIT_REPORT_PERMISSION, PermissionsContext } from "../context/Permissions"
import { expectFetch, expectNoAccessibilityViolations, expectText } from "../testUtils"
import { Target } from "./Target"

const dataModel = {
    metrics: {
        violations: {
            direction: "<",
            name: "Violations",
            default_scale: "count",
            scales: ["count", "percentage"],
        },
        violations_with_default_target: {
            target: "100",
            direction: "<",
            name: "Violations",
            default_scale: "count",
            scales: ["count", "percentage"],
        },
        source_version: {
            direction: "<",
            name: "Source version",
            default_scale: "version_number",
            scales: ["version_number"],
        },
        duplication_rating: {
            direction: ">",
            name: "Duplication rating",
            default_scale: "float_rating",
            scales: ["float_rating"],
        },
    },
}

function renderMetricTarget(metric) {
    return render(
        <PermissionsContext value={[EDIT_REPORT_PERMISSION]}>
            <DataModelContext value={dataModel}>
                <Target metric={metric} metricUuid="metric_uuid" targetType="target" reload={vi.fn()} />
            </DataModelContext>
        </PermissionsContext>,
    )
}

async function typeInField(label, text) {
    await userEvent.type(screen.getByDisplayValue(label), `${text}{Enter}`, {
        initialSelectionStart: 0,
        initialSelectionEnd: 2,
    })
}

beforeEach(() => vi.spyOn(fetchServerApi, "fetchServerApi").mockResolvedValue({ ok: true }))

function expectMetricAttributePost(attribute, payload) {
    const endPoint = `metric/metric_uuid/attribute/${attribute}`
    expectFetch("post", endPoint, { [attribute]: payload })
}

it("has no accessibility violations", async () => {
    const { container } = renderMetricTarget({ type: "violations", target: "10" })
    await expectNoAccessibilityViolations(container)
})

it("sets the metric integer target", async () => {
    renderMetricTarget({ type: "violations", target: "10" })
    await typeInField("10", "42")
    expectMetricAttributePost("target", "42")
})

it("is valid when the metric integer target is not set", async () => {
    renderMetricTarget({ type: "violations", target: "" })
    expect(screen.getByLabelText(/Metric target/)).toBeValid()
})

it("sets the metric version target", async () => {
    renderMetricTarget({ type: "source_version", target: "10" })
    await typeInField("10", "4.2")
    expectMetricAttributePost("target", "4.2")
})

it("displays the default target if changed", async () => {
    renderMetricTarget({ type: "violations_with_default_target" })
    expectText(/Default/)
})

it("sets a decimal metric target for a rating", async () => {
    renderMetricTarget({ type: "duplication_rating", target: "4" })
    await typeInField("4", "3.5")
    expectMetricAttributePost("target", "3.5")
})

it("limits the rating target to the range of star ratings", async () => {
    renderMetricTarget({ type: "duplication_rating", target: "4" })
    const field = screen.getByDisplayValue("4")
    expect(field).toHaveAttribute("min", "0.5")
    expect(field).toHaveAttribute("max", "5.5")
    expect(field).toHaveAttribute("step", "0.1")
})
