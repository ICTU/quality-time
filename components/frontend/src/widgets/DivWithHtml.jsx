import "./DivWithHtml.css"

import { useEffect, useLayoutEffect, useRef, useState } from "react"

import { childrenPropType } from "../sharedPropTypes"

function useSuppressClickAfterResize(ref, resizable) {
    // When the user drags the resize handle and releases the mouse button, the browser fires a click event on the
    // closest common ancestor of the mousedown and mouseup targets, e.g. a table cell that expands the table row when
    // clicked. Swallow that click by stopping its propagation in the capture phase, before any React click handlers run.
    // We can't detect the start of a drag of the resize handle reliably: Safari doesn't dispatch a mousedown event and
    // with overlay scrollbars the resize handle overlaps the content. So instead, use a resize observer to detect that
    // the user is resizing the div, and swallow the next click if the div was resized since the last mousedown.
    useEffect(() => {
        if (!resizable) {
            return
        }
        const div = ref.current
        let height = div.offsetHeight
        let resized = false
        const resizeObserver = new ResizeObserver(() => {
            if (div.offsetHeight !== height) {
                height = div.offsetHeight
                resized = true
            }
        })
        const onMouseDown = () => {
            resized = false
        }
        const onClick = (event) => {
            if (resized) {
                event.stopPropagation()
                resized = false
            }
        }
        resizeObserver.observe(div)
        globalThis.addEventListener("mousedown", onMouseDown, { capture: true })
        globalThis.addEventListener("click", onClick, { capture: true })
        return () => {
            resizeObserver.disconnect()
            globalThis.removeEventListener("mousedown", onMouseDown, { capture: true })
            globalThis.removeEventListener("click", onClick, { capture: true })
        }
    }, [ref, resizable])
}

export function DivWithHtml({ children }) {
    const minHeight = 15
    const maxHeight = 60
    const ref = useRef()
    // Keep track of whether the div is overflown, so the resize handle can be hidden when not needed
    const [overflown, setOverflown] = useState(false)
    useLayoutEffect(() => {
        setOverflown(ref.current.clientHeight < ref.current.scrollHeight)
    }, [children])
    useSuppressClickAfterResize(ref, overflown)
    return (
        <div
            className="with-html"
            ref={ref}
            style={{
                wordBreak: "break-word",
                overflow: overflown ? "auto" : "visible",
                minHeight: minHeight,
                ...(overflown ? { height: maxHeight } : { maxHeight: maxHeight }),
                resize: overflown ? "vertical" : "",
            }}
            // eslint-disable-next-line @eslint-react/dom-no-dangerously-set-innerhtml -- HTML content from backend
            dangerouslySetInnerHTML={{ __html: children }}
        />
    )
}
DivWithHtml.propTypes = {
    children: childrenPropType,
}
