import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from scripts.build import _fold_line, build_files, build_ics, load_data
from scripts.validate import validate_file


ROOT = Path(__file__).resolve().parents[1]


class BuildAndValidateTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = load_data(ROOT / "data/companies.yaml")
        build_files(cls.data, ROOT / "public")

    def test_validate_seed_data(self):
        result = subprocess.run(
            [sys.executable, "scripts/validate.py"], cwd=ROOT, capture_output=True, text=True, check=False
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("OK: 13 条记录校验通过", result.stdout)

    def test_build_outputs_and_ics(self):
        payload = json.loads((ROOT / "public/data.json").read_text(encoding="utf-8"))
        self.assertEqual(len(payload["companies"]), 13)
        calendar_path = ROOT / "public/calendar.ics"
        self.assertTrue(calendar_path.exists())
        calendar = calendar_path.read_bytes()
        physical_lines = calendar.split(b"\r\n")
        self.assertTrue(all(len(line) <= 75 for line in physical_lines if line))
        text = calendar.decode("utf-8")
        self.assertEqual(text.count("BEGIN:VEVENT"), 14)
        self.assertEqual(text.count("UID:"), 14)
        self.assertEqual(text.count("BEGIN:VALARM"), 14)
        self.assertIn("EVVM82", text)
        self.assertIn("DTEND;VALUE=DATE:20270601", text)
        for company in payload["companies"]:
            self.assertTrue((ROOT / "public/ics" / f"{company['id']}.ics").exists())

    def test_ical_text_escaping(self):
        company = dict(self.data["companies"][0])
        company["id"] = "test-company"
        company["company"] = "逗号,分号;测试"
        output = build_ics([company], self.data["meta"])
        self.assertIn("逗号\\,分号\\;测试", output)

    def test_fold_line_boundaries_and_utf8(self):
        short = "A" * 75
        self.assertEqual(_fold_line(short), [short])

        original = "春招时间线" * 30
        folded = _fold_line(original)
        self.assertGreater(len(folded), 1)
        self.assertTrue(all(len(line.encode("utf-8")) <= 75 for line in folded))
        self.assertTrue(all(line.encode("utf-8").decode("utf-8") == line for line in folded))
        reconstructed = folded[0] + "".join(line[1:] for line in folded[1:])
        self.assertEqual(reconstructed, original)

    def test_validate_negative_samples(self):
        samples = [
            ("missing-company", {"company": None}, "缺少必填字段 company"),
            ("bad-end", {"end_date": "2026-01-01"}, "end_date < start_date"),
            ("duplicate-id", {"duplicate": True}, "id 重复"),
            ("bad-season", {"season": "不是招聘季"}, "season 枚举值不合法"),
            ("bad-referral", {"referral_code": "ab!"}, "referral_code"),
        ]
        base = self.data["companies"][0]
        for name, changes, expected in samples:
            with self.subTest(name=name), tempfile.NamedTemporaryFile("w", suffix=".yaml", encoding="utf-8") as handle:
                item = dict(base)
                if changes.get("duplicate"):
                    data = {"companies": [dict(base), dict(base)]}
                else:
                    item.update({key: value for key, value in changes.items() if key != "duplicate"})
                    data = {"companies": [item]}
                import yaml

                yaml.safe_dump(data, handle, allow_unicode=True, sort_keys=False)
                handle.flush()
                errors = validate_file(handle.name)
                self.assertTrue(errors)
                self.assertTrue(any(expected in error for error in errors), errors)


if __name__ == "__main__":
    unittest.main()
