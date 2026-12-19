import json, sys, tempfile, unittest
from datetime import date
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from invoice_toolkit.cli import main
from invoice_toolkit.models import Invoice, LineItem
from invoice_toolkit.parsing import load_invoices, parse_csv, parse_json
from invoice_toolkit.reporting import render_invoice, render_report, summary
from invoice_toolkit.validation import find_duplicates, reminder_list, validate_all, validate_invoice

ROOT = Path(__file__).resolve().parents[1]
TODAY = date(2026, 12, 19)

def make(number="INV-1", due=date(2026, 12, 1), status="unpaid", **kw):
    return Invoice(number, "Demo Co", "a@demo.example", date(2026, 11, 1), due,
                   [LineItem("Work", 2, 1000)], tax_rate_percent=18,
                   discount_percent=10, status=status, **kw)

class TestParsing(unittest.TestCase):
    def test_parse_csv_sample(self):
        invs = parse_csv(ROOT / "data/sample_invoices.csv")
        self.assertEqual(len(invs), 6)
        self.assertEqual(invs[0].invoice_number, "INV-2026-001")
        self.assertEqual(invs[0].subtotal, 45000.0)
    def test_parse_json_multi_item(self):
        invs = parse_json(ROOT / "data/sample_invoices.json")
        self.assertEqual(len(invs), 2)
        self.assertEqual(invs[0].subtotal, 12000.0)  # 4*2500 + 2000
    def test_unsupported_extension(self):
        with self.assertRaises(ValueError):
            load_invoices("invoices.txt")

class TestMath(unittest.TestCase):
    def test_tax_after_discount(self):
        inv = make()  # subtotal 2000, -10% = 1800, +18% tax = 324
        self.assertEqual((inv.subtotal, inv.discount_amount, inv.tax_amount, inv.total),
                         (2000.0, 200.0, 324.0, 2124.0))
    def test_zero_tax_and_discount(self):
        inv = Invoice("X", "C", "c@demo.example", date(2026,1,1), date(2026,1,31),
                      [LineItem("A", 3, 333.33)])
        self.assertEqual(inv.total, 999.99)

class TestValidation(unittest.TestCase):
    def test_valid_invoice_has_no_errors(self):
        self.assertEqual(validate_invoice(make()), [])
    def test_validation_errors(self):
        bad = Invoice("", "", "not-an-email", None, date(2020,1,1),
                      [LineItem("", 0, -5)], tax_rate_percent=150,
                      discount_percent=-1, status="pending")
        errors = " ".join(validate_invoice(bad))
        for fragment in ["invoice_number", "client_name", "client_email", "issue_date",
                         "status", "tax_rate_percent", "discount_percent",
                         "description", "quantity", "unit_price"]:
            self.assertIn(fragment, errors)
    def test_due_before_issue(self):
        errors = validate_invoice(make(due=date(2026, 10, 1)))
        self.assertTrue(any("before issue_date" in e for e in errors))
    def test_duplicate_detection(self):
        invs = [make("INV-1"), make("INV-2"), make("INV-1")]
        self.assertEqual(find_duplicates(invs), ["INV-1"])
        self.assertTrue(any("duplicate" in e for e in validate_all(invs)))

class TestOverdueAndReport(unittest.TestCase):
    def test_overdue_logic(self):
        self.assertTrue(make().is_overdue(TODAY))
        self.assertEqual(make().days_overdue(TODAY), 18)
        self.assertFalse(make(status="paid").is_overdue(TODAY))
        self.assertFalse(make(due=date(2027,1,1)).is_overdue(TODAY))
    def test_reminders(self):
        reminders = reminder_list([make(), make("INV-2", status="paid")], TODAY)
        self.assertEqual(len(reminders), 1)
        self.assertEqual(reminders[0]["amount_due"], 2124.0)
        self.assertIn("18 day(s) overdue", reminders[0]["message"])
    def test_report_contains_expected_values(self):
        html = render_report([make()], TODAY)
        for fragment in ["INV-1", "Demo Co", "2124.00", "overdue", "Invoice Report"]:
            self.assertIn(fragment, html)
        self.assertIn("Total due: 2124.00", render_invoice(make()))
    def test_summary_and_escaping(self):
        inv = make(); inv.client_name = "<script>alert(1)</script>"
        self.assertEqual(summary([inv], TODAY)["overdue_count"], 1)
        self.assertNotIn("<script>alert", render_report([inv], TODAY))

class TestCli(unittest.TestCase):
    def test_cli_validate_and_report(self):
        src = str(ROOT / "data/sample_invoices.csv")
        self.assertEqual(main(["validate", "--input", src, "--today", "2026-12-19"]), 0)
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "report.html"
            self.assertEqual(main(["report", "--input", src, "--today", "2026-12-19",
                                   "--output", str(out), "--invoice-dir", tmp]), 0)
            self.assertIn("INV-2026-001", out.read_text())
            self.assertTrue((Path(tmp) / "INV-2026-001.html").exists())
            rem = Path(tmp) / "reminders.json"
            self.assertEqual(main(["reminders", "--input", src, "--today", "2026-12-19",
                                   "--output", str(rem)]), 0)
            data = json.loads(rem.read_text())
            self.assertEqual([r["invoice_number"] for r in data],
                             ["INV-2026-004", "INV-2026-002"])

if __name__ == "__main__":
    unittest.main()
