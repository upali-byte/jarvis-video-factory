import unittest
from seo_audit import audit

class SEOAuditTests(unittest.TestCase):
    def test_valid(self):
        report = audit(dict(title="How Ancient Roman Coins Tell a Story",
                            description="Explore the historical evidence preserved on ancient Roman coins.",
                            tags=["Rome", "coins", "history"]))
        self.assertEqual(report["issues"], [])
    def test_duplicates(self):
        report = audit(dict(title="History", description="", tags=["Rome", "rome"]))
        self.assertIn("Remove duplicate tags.", report["issues"])
    def test_invalid_tags(self):
        with self.assertRaises(ValueError):
            audit({"tags": "history"})

if __name__ == "__main__":
    unittest.main()
