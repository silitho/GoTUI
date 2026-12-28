"""Shared set-up: the app, headless, against the fake engines in testing/."""
import os
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import app  # noqa: E402

FAKE_KATAGO = os.path.join(ROOT, "testing", "fake_katago.py")
MOCK_ENGINE = os.path.join(ROOT, "testing", "mock_engine.py")


def make_app(engine: str = FAKE_KATAGO, **kwargs) -> app.GoTUI:
    options = dict(size=9, komi=6.5, human_color="b", log_file=None, analyze_duration=0.3)
    options.update(kwargs)
    return app.GoTUI(engine_path=sys.executable, engine_args=[engine], **options)


class AppTestCase(unittest.IsolatedAsyncioTestCase):
    """Runs each test in an empty directory of its own, since the app
    writes SGF files into the current one."""

    def setUp(self) -> None:
        previous = os.getcwd()
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.addCleanup(os.chdir, previous)
        os.chdir(directory.name)

    async def settle(self, gotui, pilot) -> None:
        """Wait until the engine workers are done."""
        await pilot.pause(0.05)
        await gotui.workers.wait_for_complete()
        await pilot.pause(0.05)

    async def command(self, gotui, pilot, text: str) -> str:
        """Type `text`, press Enter and return what appeared in the log."""
        log = gotui.query_one("#log")
        log.clear()
        await pilot.pause(0.05)
        gotui.query_one("#cmd-input").value = text
        await pilot.press("enter")
        await self.settle(gotui, pilot)
        return self.log_text(gotui)

    @staticmethod
    def log_text(gotui) -> str:
        return " ".join(line.text.strip() for line in gotui.query_one("#log").lines)

    def run_app(self, gotui):
        return gotui.run_test(size=(200, 60))
