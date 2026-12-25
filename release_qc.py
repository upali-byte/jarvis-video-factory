"""Fail-closed release evidence validation; this does not score the creative work."""
from pathlib import Path
import hashlib
import json
import sys

ROUNDS = {
    "QC01": ("niche", "trends", "keywords", "demand"),
    "QC02": ("research", "historical_facts", "source_authenticity"),
    "QC03": ("script", "storytelling", "suspense", "hook"),
    "QC04": ("visual_quality", "animation", "character_consistency"),
    "QC05": ("voice", "pronunciation", "emotion", "natural_delivery"),
    "QC06": ("music", "effects", "audio_balance"),
    "QC07": ("editing", "transitions", "synchronization", "black_frames"),
    "QC08": ("resolution", "subtitles", "mobile_framing", "playback"),
    "QC09": ("thumbnail", "title", "seo", "copyright", "monetization"),
    "QC10": ("actual_render_review", "complete_audio_review", "independent_release_review"),
}
REVIEW_METHODS = {
    "trends": "source_review", "keywords": "source_review", "demand": "source_review",
    "research": "source_review", "historical_facts": "source_review", "source_authenticity": "source_review",
    "voice": "human_listening", "pronunciation": "human_listening", "emotion": "human_listening",
    "natural_delivery": "human_listening", "music": "human_listening", "effects": "human_listening",
    "audio_balance": "human_listening", "complete_audio_review": "human_listening",
    "black_frames": "machine_measurement", "resolution": "machine_measurement",
    "playback": "machine_measurement", "copyright": "source_review",
    "monetization": "platform_review", "actual_render_review": "human_viewing",
    "independent_release_review": "independent_review",
}
PACKAGE_FILES = ("episode.json", "thumbnail.jpg", "captions.srt", "quality.json")
TAG_PREFIX = "JarvisArtifact_"

def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"),
                                    ensure_ascii=False).encode()).hexdigest()

def sha(path):
    p = Path(path)
    if not p.is_file() or p.stat().st_size == 0:
        raise ValueError("Missing or empty release file")
    with p.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()

def metadata(snippet):
    return {key: snippet.get(key) for key in
            ("title", "description", "tags", "categoryId", "defaultLanguage")}

def package_digest(directory, snippet):
    return digest({"metadata": metadata(snippet),
                   "files": {name: sha(Path(directory)/name) for name in PACKAGE_FILES}})

def expect(ok, why):
    if not ok:
        raise ValueError(why)

def local_evidence(directory, item):
    p = Path(item["path"])
    expect(not p.is_absolute() and ".." not in p.parts, "Unsafe evidence path")
    root = Path(directory).resolve()
    file = (root/p).resolve()
    expect(file.is_relative_to(root), "Evidence outside review package")
    expect(sha(file) == item["sha256"], "Evidence hash changed")

def verify(directory, video_id, uploaded_snippet):
    """Raise before publishing if evidence is missing, changed, or incomplete."""
    root = Path(directory)
    report = json.loads((root/"release_qc.json").read_text())
    receipt = json.loads((root/"upload_receipt.json").read_text())
    artifact = sha(root/"short.mp4")
    package = package_digest(root, uploaded_snippet)
    expect(report["schema"] == 1, "Unsupported QC schema")
    expect(report["video_id"] == receipt["video_id"] == video_id, "Wrong video")
    expect(report["artifact_sha256"] == receipt["artifact_sha256"] == artifact,
           "Artifact changed or not bound to upload")
    expect(report["package_sha256"] == receipt["package_sha256"] == package,
           "Packaging changed or not bound to upload")
    expect(TAG_PREFIX + artifact in uploaded_snippet.get("tags", []), "No upload artifact binding")
    rounds = report["rounds"]
    expect(isinstance(rounds, dict) and set(rounds) == set(ROUNDS), "Ten rounds required")
    producer = report["producer"]
    expect(isinstance(producer, str) and producer.strip(), "Producer missing")
    reviewers, score = set(), 0
    for key, checks in ROUNDS.items():
        r = rounds[key]
        expect(r["artifact_sha256"] == artifact and r["package_sha256"] == package,
               key + " stale review")
        expect(r["status"] == "PASS" and type(r["critical_defects"]) is int
               and r["critical_defects"] == 0, key + " not passed or critical defect")
        expect(type(r["score"]) is int and 0 <= r["score"] <= 10, key + " score invalid")
        reviewer = r["reviewer"]
        expect(isinstance(reviewer, str) and reviewer.strip(), key + " reviewer missing")
        reviewer = reviewer.strip().casefold()
        expect(set(r["checks"]) == set(checks), key + " incomplete categories")
        for name in checks:
            check = r["checks"][name]
            expect(check["status"] == "VERIFIED", key + " unverified evidence")
            expect(check["method"] == REVIEW_METHODS.get(name, "editorial_review"),
                   key + " wrong review method")
            expect(isinstance(check["finding"], str) and check["finding"].strip(),
                   key + " finding missing")
            expect(isinstance(check["evidence"], list) and bool(check["evidence"]),
                   key + " missing evidence")
            for ev in check["evidence"]:
                local_evidence(root, ev)
        if key == "QC10":
            expect(reviewer not in reviewers | {producer.strip().casefold()},
                   "Final reviewer must be independent")
            expect(r["prior_reviews_sha256"] == digest({k: rounds[k] for k in ROUNDS if k != key}),
                   "Earlier review changed: final re-review required")
        reviewers.add(reviewer)
        score += r["score"]
    expect(score >= 95, "Score below 95")
    return score

def require_release(directory, video_id, snippet):
    try:
        return verify(directory, video_id, snippet)
    except (OSError, ValueError, TypeError, KeyError, AttributeError) as exc:
        # Never print potentially private findings, file paths or report contents.
        raise ValueError("Release blocked: incomplete, stale, or failed ten-pass QC") from None

def init(directory, producer):
    """Create pending report only after the private upload receipt exists."""
    root = Path(directory)
    receipt = json.loads((root/"upload_receipt.json").read_text())
    artifact, package = receipt["artifact_sha256"], receipt["package_sha256"]
    expect(sha(root/"short.mp4") == artifact, "Upload artifact changed")
    report = {"schema": 1, "producer": producer, "video_id": receipt["video_id"],
              "artifact_sha256": artifact, "package_sha256": package, "rounds": {}}
    for key, checks in ROUNDS.items():
        report["rounds"][key] = {
            "status": "PENDING", "reviewer": "", "critical_defects": None, "score": None,
            "artifact_sha256": artifact, "package_sha256": package,
            "checks": {name: {"status": "PENDING", "method": REVIEW_METHODS.get(name, "editorial_review"),
                              "finding": "", "evidence": []}
                       for name in checks}}
    report["rounds"]["QC10"]["prior_reviews_sha256"] = ""
    with (root/"release_qc.json").open("x") as f:
        json.dump(report, f, indent=2)

if __name__ == "__main__":
    if len(sys.argv) == 4 and sys.argv[1] == "init":
        init(sys.argv[2], sys.argv[3])
    else:
        raise SystemExit("Usage: python release_qc.py init PRIVATE_DIRECTORY PRODUCER")
