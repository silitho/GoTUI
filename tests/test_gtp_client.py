import sys
import unittest

from tests.helpers import FAKE_KATAGO, MOCK_ENGINE

from gtp_engine import EngineError, GTPEngine


class GTPClientTest(unittest.TestCase):
    def start(self, script: str) -> GTPEngine:
        engine = GTPEngine(sys.executable, [script])
        engine.start()
        self.addCleanup(engine.kill)
        return engine

    def test_answers(self):
        engine = self.start(FAKE_KATAGO)
        self.assertTrue(engine.send("boardsize 9").ok)
        engine.send("boardsize 19")
        self.assertEqual(engine.send("genmove b").text, "Q4")

    def test_error_answer(self):
        engine = self.start(FAKE_KATAGO)
        self.assertFalse(engine.send("no_such_command").ok)

    def test_multi_line_answer(self):
        engine = self.start(FAKE_KATAGO)
        engine.send("boardsize 9")
        self.assertIn("A B C", engine.send("showboard").text)

    def test_analyze_stream_and_follow_up(self):
        engine = self.start(FAKE_KATAGO)
        engine.send("boardsize 9")
        for _ in range(2):  # the pipe must stay in step after a stream
            lines, supported, board = engine.stream_analyze("kata-analyze b 10", 0.5)
            self.assertTrue(supported)
            self.assertIn("info move", lines[0])
            self.assertIn("A B C", board.text)

    def test_analyze_unsupported(self):
        engine = self.start(MOCK_ENGINE)
        lines, supported, answer = engine.stream_analyze("kata-analyze b 10", 0.3)
        self.assertEqual((lines, supported), ([], False))
        self.assertFalse(answer.ok)

    def test_missing_binary(self):
        with self.assertRaises(EngineError):
            GTPEngine("/no/such/engine", []).start()

    def test_dead_engine(self):
        engine = self.start(FAKE_KATAGO)
        engine.send("quit")
        engine.proc.wait(timeout=5)
        with self.assertRaises(EngineError):
            engine.send("name")


if __name__ == "__main__":
    unittest.main()
