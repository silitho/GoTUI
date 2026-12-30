"""Play GoTUI in a browser, on a tablet too.

    python serve.py --host 192.168.0.10 --port 8000 -- --engine katago --board graphic

Everything after `--` goes to app.py. This is textual-serve (pip install
textual-serve) with two additions for touch: a finger swipe is passed on as a
mouse drag, which scrolls the panel under it or moves the scrollbar it started
on (a tap is a click without any help), and the on-screen keyboard only comes
up for a tap on the input line.
"""

from __future__ import annotations

import argparse
import os
import shlex
import sys

from aiohttp import web
from textual_serve.server import Server

TOUCH_SCRIPT = """
<style>.textual-terminal { touch-action: pinch-zoom; }</style>
<script>
(() => {
  let start = null, target = null, dragging = false;
  // The on-screen keyboard is for the input line only. It is rows 3 to 5 from
  // the bottom (footer and a blank row under it). Elsewhere the terminal keeps
  // the focus, for a real keyboard, but asks for none on the screen.
  function parts(terminal) {
    return [terminal.querySelector(".xterm-helper-textarea"),
            terminal.querySelector(".xterm-screen")];
  }
  function onInputLine(terminal, point) {
    const [field, screen] = parts(terminal);
    if (!field || !screen) return false;
    const row = parseFloat(field.style.height) || 21;  // xterm makes it a cell
    const above = screen.getBoundingClientRect().bottom - point.clientY;
    return above >= 2 * row && above <= 5 * row;
  }
  function keyboardFor(terminal, point) {
    const field = parts(terminal)[0];
    if (!field) return;
    if (onInputLine(terminal, point)) {
      field.inputMode = "text";
      field.focus({preventScroll: true});
    } else if (field.inputMode !== "none") {
      field.blur();  // closes the keyboard
      field.inputMode = "none";
      field.focus({preventScroll: true});
    }
  }
  function mouse(type, point, buttons) {
    target.dispatchEvent(new MouseEvent(type, {
      bubbles: true, cancelable: true, view: window, detail: 1,
      button: 0, buttons: buttons, clientX: point.clientX, clientY: point.clientY,
    }));
  }
  function stop(event) { event.preventDefault(); event.stopPropagation(); }
  document.addEventListener("touchstart", (event) => {
    const inside = event.target.closest && event.target.closest(".textual-terminal");
    if (!inside || event.touches.length !== 1) { start = null; return; }
    const touch = event.touches[0];
    start = {clientX: touch.clientX, clientY: touch.clientY};
    target = event.target;
    dragging = false;
    // before the focus the browser gives on a tap or we cause by a drag
    const field = inside.querySelector(".xterm-helper-textarea");
    if (field && !field.inputMode) field.inputMode = "none";
    // iOS brings the keyboard only to a field that gets the focus, not to one
    // that has it (keyboard closed, or focused without one). So take the focus
    // away when the finger comes down and give it back when it lifts.
    if (field && onInputLine(inside, touch)) field.blur();
  }, {capture: true, passive: true});
  document.addEventListener("touchmove", (event) => {
    if (!start || event.touches.length !== 1) return;
    const touch = event.touches[0];
    if (!dragging) {
      // a finger that only wobbles is still a tap
      if (Math.hypot(touch.clientX - start.clientX, touch.clientY - start.clientY) < 8) return;
      dragging = true;
      mouse("mousedown", start, 1);
    }
    stop(event);
    mouse("mousemove", touch, 1);
  }, {capture: true, passive: false});
  function end(event) {
    if (start && !dragging && event.type === "touchend") {
      keyboardFor(target.closest(".textual-terminal"), start);
    }
    if (start && dragging) {
      stop(event);  // no click on top of the drag
      mouse("mouseup", event.changedTouches[0], 0);
    }
    start = null;
  }
  document.addEventListener("touchend", end, {capture: true, passive: false});
  document.addEventListener("touchcancel", end, {capture: true, passive: false});
})();
</script>
"""


@web.middleware
async def add_touch(request: web.Request, handler):
    response = await handler(request)
    if request.path == "/" and getattr(response, "content_type", "") == "text/html":
        response.text = response.text.replace("</body>", TOUCH_SCRIPT + "</body>")
    return response


class TouchServer(Server):
    async def _make_app(self) -> web.Application:
        application = await super()._make_app()
        application.middlewares.append(add_touch)
        return application


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--host", default="localhost", help="address to listen on")
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("app_args", nargs="*", help="arguments for app.py, after --")
    args = parser.parse_args()
    app = os.path.join(os.path.dirname(os.path.abspath(__file__)), "app.py")
    command = shlex.join([sys.executable, app, *args.app_args])
    TouchServer(command, host=args.host, port=args.port, title="GoTUI").serve()


if __name__ == "__main__":
    main()
