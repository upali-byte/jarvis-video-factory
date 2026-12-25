"""Synthetic-only regression tests. No external API, assets, or credentials."""
import json
import tempfile
import unittest
from pathlib import Path
from release_qc import ROUNDS, TAG_PREFIX, PACKAGE_FILES, sha, digest, package_digest, init, require_release, settings_digest

class ReleaseTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.video = "abcdefghijk"
        for name in (*PACKAGE_FILES, "short.mp4"):
            (self.root/name).write_bytes(b"synthetic fixture, not an inspection or actual media")
        self.artifact = sha(self.root/"short.mp4")
        self.snippet = {"title":"fixture","description":"fixture","tags":["history",TAG_PREFIX+self.artifact]}
        self.status = {"privacyStatus":"private","uploadStatus":"processed","license":"youtube",
                       "embeddable":True,"publicStatsViewable":True,
                       "selfDeclaredMadeForKids":False,"containsSyntheticMedia":False}
        package = package_digest(self.root, self.snippet)
        (self.root/"upload_receipt.json").write_text(json.dumps({
            "video_id":self.video,"artifact_sha256":self.artifact,"package_sha256":package}))
        init(self.root, "producer")
        self.report = json.loads((self.root/"release_qc.json").read_text())
    def write(self):
        (self.root/"release_qc.json").write_text(json.dumps(self.report))
    def fixture_pass(self):
        for i,(key,names) in enumerate(ROUNDS.items()):
            r = self.report["rounds"][key]
            r.update(status="PASS", critical_defects=0, score=10, reviewer=f"fixture_{i}")
            for name in names:
                p = self.root/f"{key}-{name}.txt"
                p.write_text(f"Synthetic evidence logic test only {key} {name}")
                r["checks"][name].update(status="VERIFIED", finding="Synthetic logic test only",
                    evidence=[{"path":p.name,"sha256":sha(p)}])
        for key in ("QC09","QC10"):
            self.report["rounds"][key]["platform_settings_sha256"]=settings_digest(self.status)
        self.bind()
    def bind(self):
        self.report["rounds"]["QC10"]["prior_reviews_sha256"] = digest({
            k:v for k,v in self.report["rounds"].items() if k!="QC10"})
        self.write()
    def verify(self):
        return require_release(self.root,self.video,self.snippet,self.status)
    def block(self):
        with self.assertRaises(ValueError): self.verify()
    def test_pending(self): self.block()
    def test_complete(self):
        self.fixture_pass(); self.assertEqual(self.verify(),100)
    def test_threshold(self):
        self.fixture_pass()
        self.report["rounds"]["QC01"]["score"]=5; self.bind()
        self.assertEqual(self.verify(),95)
        self.report["rounds"]["QC01"]["score"]=4; self.bind(); self.block()
    def test_critical_even_perfect_score(self):
        self.fixture_pass()
        self.report["rounds"]["QC06"]["critical_defects"]=1; self.bind(); self.block()
    def test_changed_evidence(self):
        self.fixture_pass()
        (self.root/"QC01-niche.txt").write_text("changed"); self.block()
    def test_changed_artifact(self):
        self.fixture_pass()
        (self.root/"short.mp4").write_bytes(b"rerender"); self.block()
    def test_changed_package(self):
        self.fixture_pass()
        (self.root/"thumbnail.jpg").write_bytes(b"new"); self.block()
    def test_changed_remote_metadata(self):
        self.fixture_pass(); self.snippet["title"]="edited"; self.block()
    def test_changed_prior_review(self):
        self.fixture_pass()
        self.report["rounds"]["QC01"]["score"]=9; self.write(); self.block()
    def test_self_review(self):
        self.fixture_pass()
        self.report["rounds"]["QC10"]["reviewer"]=" PRODUCER "; self.write(); self.block()
    def test_reused_reviewer(self):
        self.fixture_pass()
        self.report["rounds"]["QC10"]["reviewer"]="fixture_1"; self.write(); self.block()
    def test_path_escape(self):
        self.fixture_pass()
        self.report["rounds"]["QC03"]["checks"]["hook"]["evidence"][0]["path"]="../elsewhere"
        self.bind(); self.block()
    def test_missing_round(self):
        self.fixture_pass()
        del self.report["rounds"]["QC05"]; self.bind(); self.block()
    def test_unverified_check(self):
        self.fixture_pass()
        self.report["rounds"]["QC05"]["checks"]["voice"]["status"]="PENDING"; self.bind(); self.block()
    def test_machine_measurement_not_human_listening(self):
        self.fixture_pass()
        self.report["rounds"]["QC05"]["checks"]["voice"]["method"]="machine_measurement"; self.bind(); self.block()
    def test_missing_receipt(self):
        self.fixture_pass()
        (self.root/"upload_receipt.json").unlink(); self.block()
    def test_missing_upload_tag(self):
        self.fixture_pass(); self.snippet["tags"]=[]; self.block()
    def test_reused_wrong_video(self):
        self.fixture_pass(); self.video="abcdefghijl"; self.block()

    def test_packaging_pending_each(self):
        self.fixture_pass()
        for name in ("mobile_thumbnail_legibility","title_description_truth_alignment",
                     "tag_relevance_no_spam","source_rights_credits",
                     "ai_reconstruction_disclosures","upload_settings","platform_thumbnail_check"):
            check = self.report["rounds"]["QC09"]["checks"][name]
            check["status"] = "PENDING"
            self.bind(); self.block()
            check["status"] = "VERIFIED"
            self.bind()
        self.assertEqual(self.verify(),100)
    def test_upload_setting_changed(self):
        self.fixture_pass()
        self.status["containsSyntheticMedia"]=True; self.block()
    def test_audience_setting_missing(self):
        self.fixture_pass()
        del self.status["selfDeclaredMadeForKids"]; self.block()
    def test_old_schema_rejected(self):
        self.fixture_pass()
        self.report["schema"]=1; self.write(); self.block()
    def test_invalid_metadata_direct(self):
        from release_qc import verify_packaging_fields
        for item in (
            dict(self.snippet, title=""),
            dict(self.snippet, description=""),
            dict(self.snippet, tags=[" history"]),
            dict(self.snippet, tags=["history","History"]),
            dict(self.snippet, tags=["x"*498,"a b"]),
            dict(self.snippet, tags=[TAG_PREFIX+self.artifact]),
        ):
            with self.assertRaises(ValueError): verify_packaging_fields(item)
