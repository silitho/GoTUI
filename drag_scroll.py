"""Drag a panel to scroll it, when GoTUI runs in a browser: serve.py turns a
finger swipe into a mouse drag. The scrollbars handle their own drag. In a
terminal nothing changes, a drag there still selects text."""

from __future__ import annotations

from textual import events
from textual.scrollbar import ScrollBar


class DragScroll:
    """Mix in before a scrolling widget class."""

    _drag_from: tuple | None = None  # (screen x, y, scroll x, y) of the press
    #: the last press moved the panel, so the click that ends it is none
    dragged = False

    def on_mouse_down(self, event: events.MouseDown) -> None:
        self.dragged = False
        if self.app.is_web and event.button == 1 and not isinstance(event.widget, ScrollBar):
            self._drag_from = (event.screen_x, event.screen_y, self.scroll_x, self.scroll_y)

    def on_mouse_move(self, event: events.MouseMove) -> None:
        if self._drag_from is None:
            return
        if event.button != 1:  # let go outside the window
            self._end_drag()
            return
        x, y, scroll_x, scroll_y = self._drag_from
        dx, dy = event.screen_x - x, event.screen_y - y
        # A panel with nothing to scroll leaves the click alone.
        if not self.dragged and not (dx and self.max_scroll_x or dy and self.max_scroll_y):
            return
        if not self.dragged:
            self.dragged = True
            self.capture_mouse()
        self.scroll_to(scroll_x - dx, scroll_y - dy, animate=False, force=True)

    def on_mouse_up(self, event: events.MouseUp) -> None:
        self._end_drag()

    def _end_drag(self) -> None:
        self._drag_from = None
        if self.app.mouse_captured is self:
            self.release_mouse()
