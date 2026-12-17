import { fireEvent, render, screen, within } from "@testing-library/react"
import history from "history/browser"
import { vi } from "vitest"

import { useSettings } from "../app_ui_settings"
import { asyncClickText, clickText, expectNoAccessibilityViolations, expectSearch, typeText } from "../testUtils"
import { SettingsPanel } from "./SettingsPanel"

beforeEach(() => {
    history.push("")
})

function SettingsPanelWrapper({ atReportsOverview, handleSort, tags }) {
    const settings = useSettings()
    return (
        <SettingsPanel atReportsOverview={atReportsOverview} handleSort={handleSort} settings={settings} tags={tags} />
    )
}

function renderSettingsPanel({ atReportsOverview = true, handleSort = vi.fn(), tags = [] } = {}) {
    return render(<SettingsPanelWrapper atReportsOverview={atReportsOverview} handleSort={handleSort} tags={tags} />)
}

it("has no accessibility violations", async () => {
    const { container } = renderSettingsPanel()
    await expectNoAccessibilityViolations(container)
})

it("hides the metrics not requiring action", async () => {
    renderSettingsPanel()
    clickText(/Metrics requiring action/)
    expectSearch("?metrics_to_hide=no_action_required")
})

it("shows all metrics", async () => {
    history.push("?metrics_to_hide=no_action_required")
    renderSettingsPanel()
    clickText(/All metrics/)
    expectSearch("")
})

it("shows all metrics by keypress", async () => {
    history.push("?metrics_to_hide=no_action_required")
    renderSettingsPanel()
    await typeText(/All metrics/, " ")
    expectSearch("")
})

it("hides a tag", async () => {
    renderSettingsPanel({ tags: ["security"] })
    clickText(/security/)
    expectSearch("?hidden_tags=security")
})

it("hides a tag by keypress", async () => {
    renderSettingsPanel({ tags: ["security"] })
    fireEvent.keyUp(screen.getAllByText(/security/)[0], { key: " ", code: "Space" })
    expectSearch("?hidden_tags=security")
})

it("shows a tag", async () => {
    history.push("?hidden_tags=security")
    renderSettingsPanel({ tags: ["security"] })
    clickText(/security/, 0)
    expectSearch("")
})

it("hides a column", async () => {
    renderSettingsPanel()
    clickText(/Trend/)
    expectSearch("?hidden_columns=trend")
})

it("hides a column by keypress", async () => {
    renderSettingsPanel()
    fireEvent.keyUp(screen.getAllByText(/Comment/)[0], { key: " ", code: "Space" })
    expectSearch("?hidden_columns=comment")
})

it("shows a column", async () => {
    history.push("?hidden_columns=status")
    renderSettingsPanel()
    clickText(/Status/, 0)
    expectSearch("")
})

it("hides empty columns", async () => {
    renderSettingsPanel()
    clickText(/Empty columns/)
    expectSearch("?hide_empty_columns=true")
})

it("show empty columns", async () => {
    history.push("?hide_empty_columns=true")
    renderSettingsPanel()
    clickText(/Empty columns/)
    expectSearch("")
})

it("changes the sorting of an unsorted column", async () => {
    const handleSort = vi.fn()
    renderSettingsPanel({ handleSort: handleSort })
    clickText(/Comment/, 1)
    expect(handleSort).toHaveBeenCalledWith("comment")
})

for (const sortOrder of Array("ascending", "descending")) {
    it("changes the sorting of a column", async () => {
        history.push(`?sort_column=comment&sort_direction=${sortOrder}`)
        const handleSort = vi.fn()
        renderSettingsPanel({ handleSort: handleSort })
        clickText(/Comment/, 1)
        expect(handleSort).toHaveBeenCalledWith("comment")
    })
}

it("sorts a column by keypress", async () => {
    const handleSort = vi.fn()
    renderSettingsPanel({ handleSort: handleSort })
    await typeText(/Comment/, " ", 1)
    expect(handleSort).toHaveBeenCalledWith("comment")
})

it("can sort by the overrun column when multiple date columns are shown", async () => {
    history.push("?nr_dates=2")
    const handleSort = vi.fn()
    renderSettingsPanel({ handleSort: handleSort })
    clickText(/Overrun/, 1)
    expect(handleSort).toHaveBeenCalledWith("overrun")
})

it("shows issue summaries", async () => {
    renderSettingsPanel()
    await asyncClickText(/Summary/, 0)
    expectSearch("?show_issue_summary=true")
})

it("shows issue summaries by keypress", async () => {
    renderSettingsPanel()
    fireEvent.keyUp(screen.getAllByText(/Summary/)[0], { key: " ", code: "Space" })
    expectSearch("?show_issue_summary=true")
})

it("hides the reports cards", async () => {
    renderSettingsPanel()
    await asyncClickText(/Reports/)
    expectSearch("?hidden_cards=reports")
})

it("hides the subject cards", async () => {
    renderSettingsPanel({ atReportsOverview: false })
    await asyncClickText(/Subjects/)
    expectSearch("?hidden_cards=subjects")
})

it("hides the tag cards", async () => {
    renderSettingsPanel()
    await asyncClickText(/Tag/, 0)
    expectSearch("?hidden_cards=tags")
})

it("does not show the issues card at the reports overview", async () => {
    renderSettingsPanel()
    const visibleCardsMenu = within(screen.getByText("Visible cards").parentElement)
    expect(visibleCardsMenu.queryByText(/Issues/)).toBeNull()
})

it("hides the issues card", async () => {
    renderSettingsPanel({ atReportsOverview: false })
    const visibleCardsMenu = within(screen.getByText("Visible cards").parentElement)
    fireEvent.click(visibleCardsMenu.getByText(/Issues/))
    expectSearch("?hidden_cards=issues")
})
