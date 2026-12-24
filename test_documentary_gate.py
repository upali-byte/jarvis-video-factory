import tempfile, unittest
from pathlib import Path
from documentary_gate import checkpoint,reusable,ledger_errors,review_errors
class GateTests(unittest.TestCase):
 def test_resume_hashes(self):
  with tempfile.TemporaryDirectory() as tmp:
   p=Path(tmp);a=p/"a";b=p/"b";c=p/"state.json";a.write_text("source");b.write_text("render")
   checkpoint(c,"render",[a],[b]);self.assertTrue(reusable(c,"render",[a],[b]))
   a.write_text("corrected");self.assertFalse(reusable(c,"render",[a],[b]))
 def test_changed_output(self):
  with tempfile.TemporaryDirectory() as tmp:
   p=Path(tmp);a=p/"a";b=p/"b";c=p/"state.json";a.write_text("source");b.write_text("render")
   checkpoint(c,"render",[a],[b]);b.write_text("corrupt");self.assertFalse(reusable(c,"render",[a],[b]));b.unlink();self.assertFalse(reusable(c,"render",[a],[b]))
 def test_ledger_rejects_unknown_rights(self):
  m={"shots":[{"start":0,"end":15,"kind":"archive","claim_sources":["example"]}]}
  self.assertIn("unverified rights",ledger_errors(m,15))
 def test_ledger_rejects_unlabeled_reconstruction(self):
  m={"shots":[{"start":0,"end":15,"kind":"reconstruction","claim_sources":["example"]}]}
  self.assertIn("unlabeled reconstruction",ledger_errors(m,15))
 def test_gap(self):
  m={"shots":[{"start":1,"end":15,"kind":"original_graphic","claim_sources":["example"]}]}
  self.assertIn("gap, overlap or invalid shot",ledger_errors(m,15))
 def test_valid_ledger(self):
  m={"shots":[{"start":0,"end":15,"kind":"original_graphic","claim_sources":["example"]}]}
  self.assertEqual(ledger_errors(m,15),[])
 def test_no_fake_scores(self):
  e=review_errors({}, "abc")
  self.assertIn("evidence-based score unavailable",e)
  self.assertIn("review not bound to rendered version",e)
if __name__=="__main__":unittest.main()
