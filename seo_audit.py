"""Offline editorial SEO checks; not a ranking or search-volume predictor."""
import json
import re
import sys

def audit(metadata):
    title = str(metadata.get("title", "")).strip()
    description = str(metadata.get("description", "")).strip()
    tags = metadata.get("tags", [])
    if not isinstance(tags, list):
        raise ValueError("tags must be a list")
    tags = [str(t).strip() for t in tags if str(t).strip()]
    issues = []
    if not 15 <= len(title) <= 70:
        issues.append("Review title length: editorial target 15–70 characters.")
    if len(description) < 50:
        issues.append("Add a useful factual description.")
    if len(tags) < 3:
        issues.append("Consider three or more relevant tags.")
    if len({t.casefold() for t in tags}) != len(tags):
        issues.append("Remove duplicate tags.")
    if len(",".join(tags)) > 500:
        issues.append("Reduce total tag length.")
    if re.search(r"\b(guaranteed viral|100% true|shocking secret)\b", title, re.I):
        issues.append("Review unsupported or misleading title claims.")
    return {"title_length": len(title), "description_length": len(description),
            "tag_count": len(tags), "issues": issues,
            "scope": "Offline editorial checks only; no live search volume or ranking data."}

if __name__ == "__main__":
    with open(sys.argv[1], encoding="utf-8") as f:
        print(json.dumps(audit(json.load(f)), indent=2, ensure_ascii=False))
