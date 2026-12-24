# Local documentary review gates

This proposed module is intentionally disconnected from production upload paths. Do not run private productions on a public runner or attach real footage, drafts, credentials or case evidence to public CI artifacts. Existing scheduled jobs, channel settings, credentials and workflows are unchanged.

## Local checkpoint workflow
1. Research/rights: retain a shot ledger (each shot has start/end, kind, claim_sources; archive/document needs source_url, rights_basis and rights_evidence; a reconstruction must have a visible label). Save original media and checksums in a private work folder. Label context footage rather than implying it depicts the event. Source dates and factual uncertainties remain explicit.
2. Render storyboard and short animatic first. Use existing verified assets. Where a video asset is interrupted, validate and decode the exact excerpt rather than assuming the full source succeeded. Keep original aspect ratio, safe captions and source labels.
3. Keep stage inputs/outputs in local versioned folders. `checkpoint('state.json','render',[...],[...])` records SHA-256 fingerprints atomically. `reusable(...)` only returns true if the exact source and output fingerprints match. Reuse successful shots and replace only failed shots; rerun the final decode. Avoid overwriting successful assets. Process with free local FFmpeg and original graphics; do not silently replace unavailable required media.
4. Run `python -m unittest -v test_documentary_gate.py`.
5. Run `python documentary_gate.py final.mp4 manifest.json --report review.json`. Exit code 2 is a release block; inspect resolution, duration, complete video decode, black intervals, audio presence, complete audio decode, loudness/peak, and flagged silence. Review the rendered video visually and listen through the full audio. The automated measurements are not a quality rating.
6. Independent reviewer must bind review.video_sha256 to the actual file, provide per-check evidence, note critical_errors, and provide evidence with each criterion's points. No guessed score; a missing score, absent reviewer or critical error blocks release. Rights checks require human interpretation and YouTube checks do not guarantee freedom from future claims.
7. Only a separately approved master that passed evidence-based review can be considered for publishing. The gate does not publish. A later integration needs a verified private workflow and explicit test before changing the existing upload path.

## Regression checks
Tests cover missing licences, unlabeled reconstructions, bad timeline boundaries, stale checkpoints, changed/missing outputs, valid ledger and missing independent score. `inspect` runs FFmpeg and FFprobe over the actual MP4. Missing narration/audio is a hard stop; a silent visual animatic is never a finished documentary. If sound/voice generation is unavailable, preserve the cut and report the blocker. Do not generate new audio through an unrequested substitute.

## Branding
Use restrained warm archive colours, readable type, period/location/provenance labels, safe captions, and cinematic movement tied to evidence instead of stock loops. Reduce repetition by storyboarding before rendering. Avoid false reconstruction of specific real events or invented quotes. Visual continuity is checked on the rendered output, including transitions, not just the planned shot list.
