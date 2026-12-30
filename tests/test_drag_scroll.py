import shutil
import subprocess
import unittest
from unittest import mock

from tests.helpers import AppTestCase, make_app

import app
import serve


class DragScrollTest(AppTestCase):
    async def drag(self, web: bool) -> int:
        """Drag the box above the log two lines up; how far did it scroll?"""
        gotui = make_app()
        with mock.patch.object(app.GoTUI, "is_web", web):
            async with gotui.run_test(size=(120, 24)) as pilot:
                await self.settle(gotui, pilot)
                gotui._draw_panels()
                await pilot.pause(0.05)
                box = gotui.query_one("#info-box")
                self.assertGreater(box.max_scroll_y, 0)
                await pilot.mouse_down("#info-box", offset=(3, 3))
                await pilot._post_mouse_events(
                    [app.events.MouseMove], "#info-box", offset=(3, 1), button=1)
                await pilot.mouse_up("#info-box", offset=(3, 1))
                await pilot.pause(0.05)
                self.assertIsNone(gotui.mouse_captured)
                return box.scroll_y

    async def test_a_drag_scrolls_in_the_browser(self):
        self.assertEqual(await self.drag(web=True), 2)

    async def test_and_not_in_a_terminal(self):
        self.assertEqual(await self.drag(web=False), 0)


class TouchPageTest(unittest.IsolatedAsyncioTestCase):
    async def test_the_page_gets_the_touch_script(self):
        from aiohttp.test_utils import TestClient, TestServer

        server = serve.TouchServer("true")
        async with TestClient(TestServer(await server._make_app())) as client:
            page = await (await client.get("/")).text()
        self.assertIn("touchmove", page)

    @unittest.skipUnless(shutil.which("node"), "needs node")
    def test_the_script_turns_touches_into_mouse_events(self):
        script = serve.TOUCH_SCRIPT.split("<script>")[1].split("</script>")[0]
        page = FAKE_PAGE + script + SWIPE_AND_TAPS
        done = subprocess.run(["node", "-e", page], capture_output=True, text=True)
        self.assertEqual(done.stderr, "")
        self.assertEqual(done.stdout.split(), [
            "mousedown", "mousemove", "mouseup",  # a swipe
            "blur", "focus:text",                 # a tap on the input line
            "blur", "focus:none",                 # a tap on a panel
        ])


#: just enough of the page for the touch script, which prints what it does
FAKE_PAGE = """
const handlers = {};
const document = {addEventListener: (type, handler) => { handlers[type] = handler; }};
const window = {};
class MouseEvent { constructor(type) { this.type = type; } }
const field = {inputMode: "", style: {height: "20px"},
  blur() { console.log("blur"); },
  focus() { console.log("focus:" + this.inputMode); }};
const screen = {getBoundingClientRect: () => ({bottom: 600})};
const terminal = {querySelector: (name) => name.includes("textarea") ? field : screen};
const target = {closest: () => terminal,
  dispatchEvent: (event) => console.log(event.type)};
function touch(type, y) {
  const finger = {clientX: 100, clientY: y};
  handlers[type]({type: type, target: target, touches: [finger], changedTouches: [finger],
    preventDefault() {}, stopPropagation() {}});
}
"""
SWIPE_AND_TAPS = """
touch("touchstart", 200); touch("touchmove", 100); touch("touchend", 100);
touch("touchstart", 530); touch("touchend", 530);
touch("touchstart", 200); touch("touchend", 200);
"""


if __name__ == "__main__":
    unittest.main()
