import json, os, sys, unittest
from unittest import mock
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import explain
from agent import Sim, N


def trip():
    s = Sim("tomatoes"); s.event("heat")
    for i in range(N):
        if i == 10: s.event("fault")
        s.step()
    return s


class T(unittest.TestCase):
    def test_offline_fallback(self):
        with mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop("ANTHROPIC_API_KEY", None)
            r = explain.explain(explain.facts(trip()))
        self.assertIn("offline", r["source"])
        self.assertIn("saved", r["text"])

    def test_llm_response_parsed(self):
        fake = mock.MagicMock()
        fake.__enter__.return_value.read.return_value = json.dumps(
            {"content": [{"type": "text", "text": "The agent cooled early."}]}).encode()
        with mock.patch.dict(os.environ, {"ANTHROPIC_API_KEY": "x"}), \
             mock.patch("urllib.request.urlopen", return_value=fake):
            r = explain.explain(explain.facts(trip()))
        self.assertEqual(r["text"], "The agent cooled early.")
        self.assertTrue(r["source"].startswith("LLM"))

    def test_llm_failure_falls_back(self):
        with mock.patch.dict(os.environ, {"ANTHROPIC_API_KEY": "x"}), \
             mock.patch("urllib.request.urlopen", side_effect=OSError("no network")):
            r = explain.explain(explain.facts(trip()))
        self.assertIn("offline", r["source"])


if __name__ == "__main__":
    unittest.main()
