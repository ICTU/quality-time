import { render, screen } from "@testing-library/react"
import userEvent from "@testing-library/user-event"
import history from "history/browser"

import { useSettings } from "../app_ui_settings"
import { DataModelContext } from "../context/DataModel"
import {
    clickText,
    expectLabelText,
    expectNoAccessibilityViolations,
    expectNoText,
    expectSearch,
    expectText,
    expectTextAfterWait,
} from "../testUtils"
import { SourceEntities } from "./SourceEntities"

beforeEach(() => {
    history.push("")
})

const dataModel = {
    sources: {
        source_type: {
            entities: {
                metric_type: {
                    name: "entity name",
                    name_plural: "entities",
                    attributes: [
                        { key: "integer", type: "integer", name: "integer" },
                        {
                            key: "integer_percentage",
                            type: "integer_percentage",
                            name: "int percentage",
                        },
                        { key: "float", type: "float", name: "float" },
                        { key: "text", name: "text", help: "help" }, // Omit type to cover missing type scenario
                        { key: "rightalign", type: "text", name: "rightalign", alignment: "right" },
                        { key: "date", type: "date", name: "date only" },
                        { key: "datetime", type: "datetime", name: "datetime" },
                        { key: "minutes", type: "minutes", name: "minutes" },
                        { key: "bool", type: "boolean", name: "bool column" },
                        { key: "list", name: "list column" },
                    ],
                },
            },
        },
        source_type_without_entities: { name: "Source type without entities" },
    },
    metrics: {
        metric_type: {
            unit: "items",
            unit_singular: "item",
        },
        metric_type_without_unit: {},
        rating_metric_type: {
            default_scale: "float_rating",
            scales: ["float_rating"],
            unit: "stars",
            unit_singular: "star",
        },
        version_number_metric_type: {
            default_scale: "version_number",
            scales: ["version_number"],
        },
    },
}

const metricFixture = {
    type: "metric_type",
    sources: {
        source_uuid: {
            type: "source_type",
        },
    },
}

const sourceFixture = {
    source_uuid: "source_uuid",
    entities: [
        {
            key: "1",
            first_seen: "2023-07-01",
            integer: "1",
            integer_percentage: "1",
            float: "0.3",
            text: "CCC",
            rightalign: "right aligned",
            date: "01-01-2000",
            datetime: "2000-01-01T10:00:00Z",
            minutes: "1",
            bool: "false",
            list: ["y", "z"],
        },
        {
            key: "2",
            first_seen: "2023-07-03",
            integer: "42",
            integer_percentage: "42",
            float: "0.2",
            text: "BBB",
            rightalign: "right aligned",
            date: "01-01-2002",
            datetime: "2002-01-01T10:00:00Z",
            minutes: "2",
            bool: "true",
            list: ["x"],
        },
        {
            key: "3",
            first_seen: "2023-07-02",
            integer: "9",
            integer_percentage: "9",
            float: "0.1",
            text: "AAA",
            rightalign: "right aligned",
            date: "01-01-2001",
            datetime: "2001-01-01T10:00:00Z",
            minutes: "3",
            bool: "false",
            list: [],
        },
    ],
    entity_user_data: {
        1: { status: "confirmed", status_end_date: "2020-01-01", rationale: "R1" },
        2: { status: "fixed", status_end_date: "2020-01-02", rationale: "R2" },
    },
}

function expectOrder(expected) {
    const rows = screen.getAllByText(/AAA|BBB|CCC/)
    for (let index = 0; index < expected.length; index++) {
        expect(rows[index]).toHaveTextContent(expected[index].repeat(3))
    }
}

function SourceEntitiesWrapper({ loading, measurements, metric }) {
    const settings = useSettings("")
    return (
        <SourceEntities
            loading={loading}
            measurements={measurements}
            metric={metric}
            metricUuid="metric_uuid"
            report={{ issue_tracker: null }}
            settings={settings}
            sourceUuid="source_uuid"
        />
    )
}

function renderSourceEntities({
    loading = "loaded",
    measurements = [{ sources: [sourceFixture] }],
    metric = metricFixture,
} = {}) {
    return render(
        <DataModelContext value={dataModel}>
            <SourceEntitiesWrapper loading={loading} measurements={measurements} metric={metric} />
        </DataModelContext>,
    )
}

it("has no accessibility violations", async () => {
    const { container } = renderSourceEntities({
        metric: { type: "metric_type", sources: { source_uuid: { type: "source_type_without_entities" } } },
    })
    await expectNoAccessibilityViolations(container)
})

it("renders a message if the metric does not support measurement entities", async () => {
    renderSourceEntities({
        metric: { type: "metric_type", sources: { source_uuid: { type: "source_type_without_entities" } } },
    })
    expectText(/Measurement details not supported/)
    expectText(/Showing individual items is not supported when using Source type without entities as source./)
})

it("renders a message if the metric does not support measurement entities and has no unit", async () => {
    renderSourceEntities({
        metric: {
            type: "metric_type_without_unit",
            sources: { source_uuid: { type: "source_type_without_entities" } },
        },
    })
    expectText(/Measurement details not supported/)
    expectText(/Showing individual entities is not supported when using Source type without entities as source./)
})

it("renders a message if the metric has a rating scale, as a rating has no measurement details", async () => {
    renderSourceEntities({
        metric: {
            type: "rating_metric_type",
            sources: { source_uuid: { type: "source_type_without_entities" } },
        },
    })
    expectText(/No measurement details/)
    expectText(/Source type without entities reports a rating as a single value/)
})

it("renders a message if the metric has a version number scale, as a version number has no measurement details", async () => {
    renderSourceEntities({
        metric: {
            type: "version_number_metric_type",
            sources: { source_uuid: { type: "source_type_without_entities" } },
        },
    })
    expectText(/No measurement details/)
    expectText(/Source type without entities reports a version number as a single value/)
})

it("renders a message if the metric does not have measurement entities", async () => {
    renderSourceEntities({
        measurements: [{ sources: [{ source_uuid: "source_uuid", entities: [] }] }],
    })
    expectText(/Measurement details not available/)
})

it("renders a message if the measurements failed to load", async () => {
    renderSourceEntities({ loading: "failed" })
    expectText(/Loading measurements failed/)
})

it("renders a placeholder while the measurements are loading", async () => {
    const { container } = renderSourceEntities({ loading: "loading" })
    expect(container.firstChild.className).toContain("MuiSkeleton-rectangular")
    expectNoText("AAA")
})

it("renders a message if there are no measurements", async () => {
    renderSourceEntities({ measurements: [] })
    expectText(/No measurements/)
})

it("shows the hide ignored entities button", async () => {
    renderSourceEntities()
    expectLabelText(/Hide the 0 entities that have been/)
})

it("shows the hide ignored entities button with one ignored entity", async () => {
    const fixture = JSON.parse(JSON.stringify(sourceFixture))
    fixture.entity_user_data["2"].status_end_date = "3000-01-01"
    renderSourceEntities({ measurements: [{ sources: [fixture] }] })
    expectLabelText(/Hide the 1 entity name that has been/)
})

it("shows the hide ignored entities button with two ignored entities", async () => {
    const fixture = JSON.parse(JSON.stringify(sourceFixture))
    fixture.entity_user_data["1"].status = "false_positive"
    fixture.entity_user_data["1"].status_end_date = "3000-01-01"
    fixture.entity_user_data["2"].status_end_date = "3000-01-01"
    renderSourceEntities({ measurements: [{ sources: [fixture] }] })
    expectLabelText(/Hide the 2 entities that have been/)
})

it("shows the hide ignored entities button with a temporarily suppressed entity", async () => {
    const fixture = JSON.parse(JSON.stringify(sourceFixture))
    fixture.entity_user_data["2"] = { status: "temporarily_suppressed", status_end_date: "3000-01-01" }
    renderSourceEntities({ measurements: [{ sources: [fixture] }] })
    expectLabelText(
        "Hide the 1 entity name that has been marked as fixed, false positive, or won't fix, or that is temporarily suppressed.",
    )
})

it("hides temporarily suppressed entities", async () => {
    history.push("?hide_ignored_entities=metric_uuid")
    const fixture = JSON.parse(JSON.stringify(sourceFixture))
    fixture.entity_user_data["2"] = { status: "temporarily_suppressed", status_end_date: "3000-01-01" }
    renderSourceEntities({ measurements: [{ sources: [fixture] }] })
    expectLabelText(
        "Show the 1 entity name that has been marked as fixed, false positive, or won't fix, or that is temporarily suppressed.",
    )
    expectNoText("Temporarily suppressed")
})

it("shows temporarily suppressed entities whose status end date has passed as unconfirmed", async () => {
    const fixture = JSON.parse(JSON.stringify(sourceFixture))
    fixture.entity_user_data["2"] = { status: "temporarily_suppressed", status_end_date: "2020-01-02" }
    renderSourceEntities({ measurements: [{ sources: [fixture] }] })
    expectNoText("Temporarily suppressed")
    expectLabelText(/Hide the 0 entities that have been/)
})

it("counts the ignored entities by status, ignoring the exclusion attributes", async () => {
    // The API-server writes the exclusion attributes ahead of the user interface, which still uses the status
    // attributes, see https://github.com/ICTU/quality-time/issues/9856
    const fixture = JSON.parse(JSON.stringify(sourceFixture))
    fixture.entity_user_data["2"].status_end_date = "3000-01-01"
    fixture.entity_user_data["2"].excluded = false
    fixture.entity_user_data["2"].exclusion_end_date = "2020-01-02"
    renderSourceEntities({ measurements: [{ sources: [fixture] }] })
    expectLabelText(/Hide the 1 entity name that has been/)
})

it("shows the show ignored entities button", async () => {
    history.push("?hide_ignored_entities=metric_uuid")
    const fixture = JSON.parse(JSON.stringify(sourceFixture))
    fixture.entity_user_data["2"].status_end_date = "3000-01-01"
    renderSourceEntities({ measurements: [{ sources: [fixture] }] })
    expectLabelText(/Show the 1 entity name that has been/)
})

it("hides ignored entities for the metric by storing the metric uuid in the URL", async () => {
    const fixture = JSON.parse(JSON.stringify(sourceFixture))
    fixture.entity_user_data["2"].status_end_date = "3000-01-01"
    renderSourceEntities({ measurements: [{ sources: [fixture] }] })
    const hideEntitiesTooltip = screen.getByLabelText(/Hide the 1 entity name that has been/)
    await userEvent.click(hideEntitiesTooltip.firstChild) // Get the button inside the tooltip
    expectSearch("?hide_ignored_entities=metric_uuid")
})

it("stores the entity sort column and direction in the URL", async () => {
    renderSourceEntities()
    clickText(/text/)
    expectSearch("?entity_sort_column=metric_uuid%3Atext")
    clickText(/text/)
    expectSearch("?entity_sort_column=metric_uuid%3Atext&entity_sort_direction=metric_uuid%3Adescending")
})

it("restores the entity sort order from the URL", async () => {
    history.push("?entity_sort_column=metric_uuid:text&entity_sort_direction=metric_uuid:descending")
    renderSourceEntities()
    expectOrder(["C", "B", "A"])
})

async function expectColumnIsSortedCorrectly(header, ascending) {
    renderSourceEntities()
    expectOrder(["C", "B", "A"]) // Initial order
    clickText(header)
    expectOrder(ascending)
    clickText(header)
    expectOrder(ascending.toReversed())
    clickText(header)
    expectOrder(ascending)
}

it("sorts the entities by status", async () => {
    await expectColumnIsSortedCorrectly(/Entity name status/, ["C", "B", "A"])
})

it("sorts the entities by status end date", async () => {
    await expectColumnIsSortedCorrectly(/Status end date/, ["A", "C", "B"])
})

it("sorts the entities by status rationale", async () => {
    await expectColumnIsSortedCorrectly(/Status rationale/, ["A", "C", "B"])
})

it("sorts the entities by first seen date", async () => {
    await expectColumnIsSortedCorrectly(/first seen/, ["C", "A", "B"])
})

it("sorts the entities by integer", async () => {
    await expectColumnIsSortedCorrectly(/integer/, ["C", "A", "B"])
})

it("sorts the entities by integer percentage", async () => {
    await expectColumnIsSortedCorrectly(/int percentage/, ["C", "A", "B"])
})

it("sorts the entities by float", async () => {
    await expectColumnIsSortedCorrectly(/float/, ["A", "B", "C"])
})

it("sorts the entities by text", async () => {
    await expectColumnIsSortedCorrectly(/text/, ["A", "B", "C"])
})

it("sorts the entities by date", async () => {
    await expectColumnIsSortedCorrectly(/date only/, ["C", "A", "B"])
})

it("sorts the entities by datetime", async () => {
    await expectColumnIsSortedCorrectly(/datetime/, ["C", "A", "B"])
})

it("sorts the entities by minutes", async () => {
    await expectColumnIsSortedCorrectly(/minutes/, ["C", "B", "A"])
})

it("sorts the entities by boolean", async () => {
    await expectColumnIsSortedCorrectly(/bool column/, ["C", "A", "B"])
})

it("sorts the entities by list", async () => {
    await expectColumnIsSortedCorrectly(/list column/, ["A", "B", "C"])
})

it("shows help", async () => {
    renderSourceEntities()
    await userEvent.hover(screen.queryByTestId("HelpIcon"))
    await expectTextAfterWait(/help/)
})

function manyEntitiesFixture(nrEntities) {
    const entities = Array.from({ length: nrEntities }, (_, index) => ({ key: `${index}`, text: `T${index}` }))
    return { source_uuid: "source_uuid", entities: entities, entity_user_data: {} }
}

it("does not paginate a small number of entities", async () => {
    renderSourceEntities()
    expectNoText(/Rows per page/)
})

it("paginates many entities", async () => {
    renderSourceEntities({ measurements: [{ sources: [manyEntitiesFixture(60)] }] })
    expectText(/1–25 of 60/)
    await userEvent.click(screen.getByLabelText("Go to next page"))
    expectText(/26–50 of 60/)
    await userEvent.click(screen.getByLabelText("Go to last page"))
    expectText(/51–60 of 60/)
    await userEvent.click(screen.getByLabelText("Go to previous page"))
    expectText(/26–50 of 60/)
    await userEvent.click(screen.getByLabelText("Go to first page"))
    expectText(/1–25 of 60/)
})

it("renders the entities on all pages so they can be printed", async () => {
    renderSourceEntities({ measurements: [{ sources: [manyEntitiesFixture(60)] }] })
    expectText(/^T0$/)
    expectText(/^T59$/)
})

it("changes the number of rows per page", async () => {
    renderSourceEntities({ measurements: [{ sources: [manyEntitiesFixture(60)] }] })
    await userEvent.click(screen.getByLabelText("Go to next page"))
    await userEvent.click(screen.getByRole("combobox"))
    await userEvent.click(screen.getByRole("option", { name: "50" }))
    expectText(/1–50 of 60/)
})

it("does not count hidden ignored entities when paginating", async () => {
    history.push("?hide_ignored_entities=metric_uuid")
    const fixture = manyEntitiesFixture(30)
    for (let index = 0; index < 10; index++) {
        fixture.entity_user_data[`${index}`] = { status: "fixed", status_end_date: "3000-01-01" }
    }
    renderSourceEntities({ measurements: [{ sources: [fixture] }] })
    expectText(/1–20 of 20/)
    expectNoText(/^T0$/)
})

it("shows the last page if the current page no longer exists after hiding ignored entities", async () => {
    const fixture = manyEntitiesFixture(30)
    for (let index = 0; index < 10; index++) {
        fixture.entity_user_data[`${index}`] = { status: "fixed", status_end_date: "3000-01-01" }
    }
    renderSourceEntities({ measurements: [{ sources: [fixture] }] })
    await userEvent.click(screen.getByLabelText("Go to last page"))
    expectText(/26–30 of 30/)
    await userEvent.click(screen.getByLabelText(/Hide the 10 entities/).firstChild)
    expectText(/1–20 of 20/)
})

it("filters the entities", async () => {
    renderSourceEntities({ measurements: [{ sources: [manyEntitiesFixture(60)] }] })
    await userEvent.type(screen.getByLabelText("Filter entities"), "t5")
    expectText(/1–11 of 11/) // T5 and T50-T59
    expectText("11 of 60 entities match")
    expectText(/^T5$/)
    expectNoText(/^T4$/)
})

it("filters the entities case-insensitively by status and rationale", async () => {
    const fixture = manyEntitiesFixture(30)
    fixture.entity_user_data["1"] = { status: "confirmed", rationale: "Some reason" }
    fixture.entity_user_data["2"] = { status: "wont_fix", rationale: "Another REASON" }
    renderSourceEntities({ measurements: [{ sources: [fixture] }] })
    await userEvent.type(screen.getByLabelText("Filter entities"), "reason")
    expectText(/1–2 of 2/)
    await userEvent.clear(screen.getByLabelText("Filter entities"))
    await userEvent.type(screen.getByLabelText("Filter entities"), "won't")
    expectText(/1–1 of 1/)
    expectText("1 of 30 entities matches")
    expectText(/^T2$/)
})

it("filters the entities by list values", async () => {
    const fixture = manyEntitiesFixture(30)
    fixture.entities[3].list = ["foo", "bar"]
    renderSourceEntities({ measurements: [{ sources: [fixture] }] })
    await userEvent.type(screen.getByLabelText("Filter entities"), "foo, bar")
    expectText(/1–1 of 1/)
    expectText(/^T3$/)
})

it("does not show the number of matching entities without filter", async () => {
    renderSourceEntities({ measurements: [{ sources: [manyEntitiesFixture(60)] }] })
    expectNoText(/entities match/)
})

it("shows the first page after changing the filter", async () => {
    renderSourceEntities({ measurements: [{ sources: [manyEntitiesFixture(60)] }] })
    await userEvent.click(screen.getByLabelText("Go to last page"))
    await userEvent.type(screen.getByLabelText("Filter entities"), "T")
    expectText(/1–25 of 60/)
})

it("keeps showing the filter if the filter matches few entities", async () => {
    renderSourceEntities({ measurements: [{ sources: [manyEntitiesFixture(60)] }] })
    await userEvent.type(screen.getByLabelText("Filter entities"), "no match")
    expectText(/0–0 of 0/)
    expect(screen.getByLabelText("Filter entities")).toHaveValue("no match")
})
