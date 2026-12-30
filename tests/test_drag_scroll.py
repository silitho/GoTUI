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


if __name__ == "__main__":
    unittest.main()
