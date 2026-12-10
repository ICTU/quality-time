import { fireEvent, render } from "@testing-library/react"
import { vi } from "vitest"

import { DivWithHtml } from "./DivWithHtml"

it("is not resizable when not overflown", () => {
    const { container } = render(
        <DivWithHtml>
            <p>Some text</p>
        </DivWithHtml>,
    )
    expect(container.firstChild).toHaveStyle(
        "word-break: break-word; overflow: visible; min-height: 15px; max-height: 60px;",
    )
})

it("is resizable when overflown", () => {
    // Fake a large text:
    Object.defineProperty(HTMLElement.prototype, "scrollHeight", { configurable: true, value: 500 })
    const { container } = render(
        <DivWithHtml>
            <p>Some text</p>
        </DivWithHtml>,
    )
    expect(container.firstChild).toHaveStyle(
        "word-break: break-word; overflow: auto; min-height: 15px; height: 60px; resize: vertical",
    )
})

let height
let resizeObserverCallback

class FakeResizeObserver {
    constructor(callback) {
        resizeObserverCallback = callback
    }
    observe() {
        // Fake the initial notification that browsers send when observing starts
        resizeObserverCallback()
    }
    disconnect() {
        resizeObserverCallback = null
    }
}

beforeEach(() => {
    vi.stubGlobal("ResizeObserver", FakeResizeObserver)
})

afterEach(() => {
    vi.unstubAllGlobals()
})

function renderInClickableParent(onClick) {
    // Fake a large text, so the div is resizable:
    Object.defineProperty(HTMLElement.prototype, "scrollHeight", { configurable: true, value: 500 })
    // Define the height before rendering, so the resize observer and event listeners see it:
    height = 60
    Object.defineProperty(HTMLElement.prototype, "offsetHeight", { configurable: true, get: () => height })
    const result = render(
        <div onClick={onClick}>
            <DivWithHtml>
                <p>Some text</p>
            </DivWithHtml>
        </div>,
    )
    return result
}

function resize(...heights) {
    heights.forEach((newHeight) => {
        height = newHeight
        resizeObserverCallback()
    })
}

function click(container, ...heights) {
    const div = container.querySelector(".with-html")
    fireEvent.mouseDown(div)
    resize(...heights)
    fireEvent.mouseUp(div.parentElement)
    fireEvent.click(div.parentElement)
}

it("does not propagate the click after resizing", () => {
    const onClick = vi.fn()
    const { container } = renderInClickableParent(onClick)
    click(container, 90, 120)
    expect(onClick).not.toHaveBeenCalled()
})

it("does not propagate the click after resizing back to the original height", () => {
    const onClick = vi.fn()
    const { container } = renderInClickableParent(onClick)
    click(container, 90, 60)
    expect(onClick).not.toHaveBeenCalled()
})

it("does not propagate the click after resizing without mousedown", () => {
    // Safari doesn't dispatch a mousedown event when the user starts dragging the resize handle
    const onClick = vi.fn()
    const { container } = renderInClickableParent(onClick)
    resize(120)
    fireEvent.click(container.querySelector(".with-html").parentElement)
    expect(onClick).not.toHaveBeenCalled()
})

it("propagates the click when not resizing", () => {
    const onClick = vi.fn()
    const { container } = renderInClickableParent(onClick)
    click(container)
    expect(onClick).toHaveBeenCalledTimes(1)
})

it("propagates the next click after resizing", () => {
    const onClick = vi.fn()
    const { container } = renderInClickableParent(onClick)
    click(container, 120)
    click(container)
    expect(onClick).toHaveBeenCalledTimes(1)
})

it("propagates clicks after unmounting", () => {
    const onClick = vi.fn()
    const { container, unmount } = renderInClickableParent(onClick)
    resize(120)
    unmount()
    container.addEventListener("click", onClick)
    fireEvent.click(container)
    expect(onClick).toHaveBeenCalledTimes(1)
})
