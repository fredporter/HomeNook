import pathlib, unittest
from uhome_server.notifications import (
    normalise, dedupe, subject_pattern, render_daily_log, clean_plan,
    summarise, run)

LABELS = {"Label_102": "Notifications"}

def msg(mid, frm, subject, labels=("Label_102",), date_ms=1798110000000,
        snippet=""):
    return {"id": mid, "threadId": "t" + mid, "labelIds": list(labels),
            "internalDate": str(date_ms), "sizeEstimate": 1000,
            "snippet": snippet,
            "payload": {"headers": [
                {"name": "From", "value": frm},
                {"name": "Subject", "value": subject}]}}

SAMPLE = [
    msg("1", "alerts@wordpress.example", "Security alert: site unreachable"),
    msg("2", "noreply@flicket.example", "Daily update 2026-12-24: 120 tickets",
        labels=("Label_102", "UNREAD")),
    msg("3", "noreply@flicket.example", "Daily update 2026-12-23: 98 tickets"),
    msg("4", "promo@shop.example", "50% off everything",
        labels=("CATEGORY_PROMOTIONS",)),
    msg("5", "promo@shop.example", "70% off everything",
        labels=("CATEGORY_PROMOTIONS",)),
    msg("6", "billing@host.example", "Invoice #1234 payment due $99.00"),
    msg("7", "friend@example.com", "Lunch tomorrow?", labels=("INBOX",)),
]

class TestNotifications(unittest.TestCase):
    def setUp(self):
        self.records = normalise(SAMPLE, LABELS)
        self.groups = dedupe(self.records)

    def test_ingest_filters_non_notifications(self):
        self.assertEqual(len(self.records), 6)  # lunch dropped

    def test_severity_and_source(self):
        by_id = {r["id"]: r for r in self.records}
        self.assertEqual(by_id["1"]["severity"], "urgent")
        self.assertEqual(by_id["1"]["source"], "wordpress")
        self.assertEqual(by_id["2"]["source"], "flicket")
        self.assertEqual(by_id["4"]["severity"], "noise")
        self.assertEqual(by_id["6"]["source"], "billing")

    def test_dedupe_sender_subject_pattern(self):
        flicket = [g for g in self.groups if g["source"] == "flicket"]
        self.assertEqual(len(flicket), 1)
        self.assertEqual(flicket[0]["count"], 2)
        self.assertEqual(subject_pattern("Daily update 2026-12-24: 120 tickets"),
                         subject_pattern("Daily update 2026-12-23: 98 tickets"))

    def test_daily_log_personal_urgent_first_noise_collapsed(self):
        md = render_daily_log(self.groups, "2026-12-24", "Summary.", "extractive")
        self.assertIn("personal: true", md)
        self.assertLess(md.index("## Urgent"), md.index("## Noise"))
        self.assertIn("- promo@shop.example: 2 (1 subjects)", md)

    def test_clean_plan_never_urgent_or_unread_action(self):
        plan = clean_plan(self.groups)
        held = {h["from"]: h["held"] for h in plan["held"]}
        self.assertIn("alerts@wordpress.example", held)
        self.assertIn("noreply@flicket.example", held)  # unread action
        eligible_from = {e["from"] for e in plan["eligible"]}
        self.assertIn("promo@shop.example", eligible_from)
        self.assertTrue(plan["dry_run"])

    def test_bridge_fail_closed_to_extractive(self):
        def boom(text):
            raise RuntimeError("down")
        summary, method = summarise(self.groups, "2026-12-24", True, boom)
        self.assertIn("bridge unavailable", method)
        self.assertIn("notifications", summary)

    def test_bridge_used_when_available(self):
        summary, method = summarise(self.groups, "2026-12-24", True,
                                    lambda text: "Bridge summary.")
        self.assertEqual((summary, method),
                         ("Bridge summary.", "apple-intelligence-bridge"))

    def test_no_modify_code_path(self):
        src = pathlib.Path(__file__).parent.parent.joinpath(
            "src/uhome_server/notifications.py").read_text()
        for banned in ("batchModify", "messages.trash", "messages.delete",
                       "messages.modify", "subprocess"):
            self.assertNotIn(banned, src)

    def test_run_silent_under_work_hold(self):
        result = run(SAMPLE, LABELS, use_bridge=False)
        self.assertFalse(result["chat_report"])
        self.assertEqual(result["feed_record"]["feed"],
                         "daily-log:notifications")
        self.assertTrue(result["feed_record"]["personal"])

if __name__ == "__main__":
    unittest.main()
