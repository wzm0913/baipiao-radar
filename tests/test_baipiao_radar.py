import sys
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import baipiao_radar as br


class TestRadar(unittest.TestCase):
    def test_status_and_urgency(self):
        today = date.today()
        soon = br.Entry("A", 100, expires=(today + timedelta(days=1)).isoformat())
        later = br.Entry("B", 100, expires=(today + timedelta(days=30)).isoformat())
        expired = br.Entry("C", 100, expires=(today - timedelta(days=1)).isoformat())
        self.assertEqual(soon.status, "快过期")
        self.assertEqual(expired.status, "已过期")
        ordered = br.sorted_entries([later, expired, soon])
        self.assertIs(ordered[0], soon)
        self.assertIs(ordered[-1], expired)

    def test_add_use_checkin_roundtrip(self):
        with tempfile.TemporaryDirectory() as td:
            db = Path(td) / "db.json"
            br.main(["--db", str(db), "add", "libtv", "35", "--days", "0"])
            entries = br.load(db)
            self.assertEqual(entries[0].platform, "LibTV")
            self.assertEqual(entries[0].daily, 20)
            br.main(["--db", str(db), "checkin"])
            br.main(["--db", str(db), "checkin"])  # same day: no double credit
            self.assertEqual(br.load(db)[0].amount, 55)
            br.main(["--db", str(db), "use", "LibTV", "15"])
            self.assertEqual(br.load(db)[0].amount, 40)

    def test_export_html_escapes(self):
        with tempfile.TemporaryDirectory() as td:
            db = Path(td) / "db.json"
            br.save(db, [br.Entry("<script>", 1, note="<b>x</b>")])
            out = Path(td) / "board.html"
            br.main(["--db", str(db), "export", str(out)])
            text = out.read_text("utf-8")
            self.assertNotIn("<script>", text)
            self.assertIn("&lt;script&gt;", text)


if __name__ == "__main__":
    unittest.main()
