import importlib.util
import json
from pathlib import Path
import subprocess
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts/session-usage.py"
spec = importlib.util.spec_from_file_location("session_usage", SCRIPT)
usage = importlib.util.module_from_spec(spec)
spec.loader.exec_module(usage)


class UsageTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / "session.jsonl"

    def write(self, *entries):
        records = [{"type": "session", "id": "session-1"}, *entries]
        self.path.write_text("\n".join(json.dumps(x) for x in records) + "\n")

    def assistant(self, id="a", timestamp="2026-12-24T10:00:00Z"):
        return {"type": "message", "id": id, "timestamp": timestamp,
                "message": {"role": "assistant", "provider": "test", "model": "model",
                            "content": [{"type": "text", "text": "PRIVATE_TEXT"}],
                            "usage": {"input": 10, "output": 20, "reasoning": 15,
                                      "cacheRead": 100, "cacheWrite": 5,
                                      "totalTokens": 135, "cost": {"total": 0.1}}}}

    def test_usage_reasoning_not_double_counted_and_auxiliary(self):
        self.write(self.assistant(), {"type": "usage", "id": "warm", "kind": "cache_warm",
                                     "usage": {"cacheRead": 50, "totalTokens": 50}},
                   {"type": "compaction", "id": "compact", "usage": {"input": 5, "output": 5}},
                   {"type": "branch_summary", "id": "summary", "usage": {"input": 2}})
        r = usage.report(self.path)
        self.assertEqual(r["usage_records"], 4)
        self.assertEqual(r["assistant_responses"], 1)
        self.assertEqual(r["tokens"]["totalTokens"], 197)
        self.assertEqual(r["tokens"]["output"], 25)
        self.assertEqual(r["recorded_cost_usd"], 0.1)
        self.assertEqual(r["cost_records"], 1)

    def test_since_and_deduplication(self):
        self.write(self.assistant(), self.assistant("b", "2026-12-24T11:00:00Z"))
        seen = set()
        cutoff = usage.instant("2026-12-24T10:30:00Z")
        self.assertEqual(usage.report(self.path, cutoff, seen)["usage_records"], 1)
        r = usage.report(self.path, cutoff, seen)
        self.assertEqual(r["usage_records"], 0)
        self.assertTrue(r["warnings"])

    def test_message_volume_without_transcript(self):
        text = '<hc from="t1">[demo/T1 RESULT] PRIVATE_TEXT</hc>'
        self.write(self.assistant(), {"type": "message", "message": {"role": "user", "content": text}},
                   {"type": "message", "message": {"role": "toolResult", "content": text}})
        r = usage.report(self.path)
        self.assertEqual(r["incoming_hc_messages"], 1)
        self.assertEqual(r["incoming_hc_characters"], len(text))
        output = subprocess.check_output(["python3", str(SCRIPT), "--json", str(self.path)], text=True)
        self.assertNotIn("PRIVATE_TEXT", output)
        self.assertIn("NOT tokens", output)

    def test_partial_live_line_and_missing_cost(self):
        self.write({"type": "usage", "id": "x", "usage": {"input": 7}})
        with self.path.open("a") as f:
            f.write('{"type":')
        r = usage.report(self.path)
        self.assertEqual(r["tokens"]["totalTokens"], 7)
        self.assertEqual(r["cost_records"], 0)
        self.assertTrue(r["warnings"])

    def test_fork_and_unknown_model_are_disclosed(self):
        self.write({"type": "session", "id": "fork", "parentSession": "/parent.jsonl"},
                   {"type": "compaction", "usage": {"input": 10}})
        r = usage.report(self.path)
        self.assertIn("Forked", r["warnings"][0])
        self.assertEqual(r["models"][0]["model"], "unattributed")

    def test_context_is_latest_size_and_resets_on_compaction(self):
        failed = self.assistant("bad")
        failed["message"].update(stopReason="error", usage={"input": 9999})
        self.write(self.assistant(), self.assistant("b"), failed)
        self.assertEqual(usage.context(self.path)["context_tokens"], 135)
        self.write(self.assistant(), {"type": "compaction", "id": "c", "usage": {"input": 500}})
        r = usage.context(self.path)
        self.assertIsNone(r["context_tokens"])
        self.assertEqual(r["compactions"], 1)
        self.write(self.assistant(), {"type": "compaction", "id": "c"}, self.assistant("d"))
        with self.path.open("a") as f:
            f.write('{"type":')
        output = subprocess.check_output(["python3", str(SCRIPT), "--context", str(self.path)], text=True)
        self.assertIn("context_tokens=135 compactions=1", output)
        self.assertNotIn("PRIVATE_TEXT", output)

    def test_context_reads_claude_and_copilot(self):
        def claude(tokens, **extra):
            return {"type": "assistant", "sessionId": "c1", "message": {"usage": {
                "input_tokens": 1, "cache_creation_input_tokens": 2,
                "cache_read_input_tokens": tokens, "output_tokens": 4}}, **extra}

        def copilot(tokens, initiator="user", **extra):
            return {"type": "session.usage_record", "data": {"usage": {
                "initiator": initiator, "inputTokens": tokens, "cacheReadTokens": 50,
                "outputTokens": 7}}, **extra}

        cases = {
            "claude": ([], claude(100), claude(9999, isSidechain=True), 107,
                       {"type": "system", "subtype": "compact_boundary", "sessionId": "c1"}),
            "copilot": ([{"type": "session.start", "data": {"sessionId": "g1"}}],
                        copilot(100), copilot(9999, "sub-agent"), 107,
                        {"type": "session.compaction_complete", "data": {"success": True}}),
        }
        for name, (start, main, helper, size, compacted) in cases.items():
            with self.subTest(name):
                entries = [*start, main, helper]
                self.path.write_text("\n".join(map(json.dumps, entries)))
                self.assertEqual(usage.context(self.path)["context_tokens"], size)
                self.path.write_text("\n".join(map(json.dumps, [*entries, compacted])))
                result = usage.context(self.path)
                self.assertIsNone(result["context_tokens"])
                self.assertEqual(result["compactions"], 1)

    def test_rejects_non_pi_and_ambiguous_time(self):
        self.path.write_text('{"type":"assistant"}\n')
        with self.assertRaises(ValueError):
            usage.report(self.path)
        with self.assertRaises(ValueError):
            usage.instant("2026-12-24T12:00:00")


if __name__ == "__main__":
    unittest.main()
