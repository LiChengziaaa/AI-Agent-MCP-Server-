import tempfile
import unittest
from pathlib import Path

from job_agent.mcp_server import TOOLS, handle
from job_agent.tracker import Tracker


class TestTracker(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.tracker = Tracker(Path(self.tmp.name) / "t.db")

    def tearDown(self):
        self.tmp.cleanup()

    def test_add_dedupes_and_schedules_followup(self):
        first = self.tracker.add("示例科技", "AI实习生", "BOSS直聘", 88,
                                 applied_on="2026-12-15")
        second = self.tracker.add("示例科技", "AI实习生", "BOSS直聘", 88,
                                  applied_on="2026-12-15")
        self.assertTrue(first["created"])
        self.assertFalse(second["created"])
        self.assertEqual(first["follow_up_on"], "2026-12-18")

    def test_stats_and_due_followups(self):
        self.tracker.add("A公司", "实习生", applied_on="2026-12-01")
        self.tracker.add("B公司", "实习生", applied_on="2026-12-01")
        self.tracker.update_status("B公司", "实习生", "已回复")
        stats = self.tracker.stats()
        self.assertEqual(stats["total"], 2)
        self.assertEqual(stats["reply_rate"], 0.5)
        due = self.tracker.due_followups(today="2026-12-15")
        self.assertEqual(len(due), 2)


class TestMcpProtocol(unittest.TestCase):
    def test_initialize_handshake(self):
        resp = handle({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}})
        self.assertEqual(resp["result"]["serverInfo"]["name"], "job-agent-mcp")

    def test_tools_list_and_call(self):
        resp = handle({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
        names = [t["name"] for t in resp["result"]["tools"]]
        self.assertIn("analyze_job", names)
        self.assertEqual(len(names), len(TOOLS))

        resp = handle({"jsonrpc": "2.0", "id": 3, "method": "tools/call",
                       "params": {"name": "analyze_job", "arguments": {
                           "resume_text": "熟悉Python、FastAPI、Agent、MCP",
                           "job_text": "AI实习生，远程居家，熟悉Python、FastAPI、MCP"}}})
        self.assertFalse(resp["result"]["isError"])
        self.assertIn("score", resp["result"]["content"][0]["text"])

    def test_notification_gets_no_response(self):
        self.assertIsNone(handle({"jsonrpc": "2.0", "method": "notifications/initialized"}))


if __name__ == "__main__":
    unittest.main()
