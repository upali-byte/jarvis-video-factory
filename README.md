# Jarvis Video Factory

English museum Shorts for **The 3000 Year Mind**. The channel ID is locked in controls.py. Public CI uses sample material. Drafts, Telegram and scheduling are independently gated.

## What runs

* Worldwide research at 06:47 India time collects Google Trends RSS from 12 markets. Scores sum inverse rank points. These measure search interest, not YouTube views. The JSON report expires after a day.
* Verify free production dependencies runs on main pushes. It tests public feeds, local Piper speech, museum access, FFmpeg, captions, thumbnail and unit tests. The public museum-test artifact is a calibration cut with a fixed script. It never enters the upload path.
* Channel operations polls a dedicated Telegram bot twice an hour and runs a 07:07 India time report. GitHub scheduled jobs can be delayed. Disabled until CHANNEL_ENABLED=yes.
* The optional daily draft selects a history connection, finds six museum records, generates an English script, renders a vertical video and uploads privately. The retention rule considers up to 20 top videos over 28 days and ignores samples under 100 views. Below 65% weighted average viewed it requests a shorter hook. Treat this as an experiment.
* The draft uses moving archive stills. Review crop, narration, credits, factual accuracy, audience and disclosure settings in Studio. Subtitles are burned in. The JPEG and SRT are generated locally on the runner. Production does not attach a separate thumbnail or subtitle track to YouTube.

## Account setup

Use repository Actions secrets only. Never paste tokens into issues, commits, workflow inputs or logs. Revoke exposed keys before use. Keep the repository public on standard Linux runners with paid overages disabled.

1. Use GEMINI_API_KEY (or the existing JARVIS_AI alias) on a Google project with billing disabled. Set Actions **variable** GEMINI_FREE_ONLY to verified only after confirming the project has no billing. This is an operator attestation. The program cannot inspect billing. Remove the variable before any billing change. Run Jarvis Script Test. No paid model fallback.
2. Enable YouTube Data API v3 and YouTube Analytics API. Authorize the target channel with offline consent for youtube and yt-analytics.readonly scopes. Store YT_CLIENT_ID, YT_CLIENT_SECRET and YT_REFRESH_TOKEN. A separate creator dashboard login does not supply these credentials.
3. Start a dedicated Telegram bot in a private chat. Store TELEGRAM_BOT_TOKEN and the numeric owner ID in TELEGRAM_CHAT_ID. Do not use an existing webhook bot. Polling consumes its updates.
4. Set CHANNEL_ENABLED=yes to test /status and /analytics. Run daily manually with DRAFTS unset to test reporting. DRAFTS=yes enables one private upload per fresh daily invocation, including manual invocations. Check Studio before starting another run if an upload result is unclear.
5. ALLOW_SCHEDULE=yes enables /schedule VIDEO_ID YYYY-MM-DDTHH:MMZ in UTC. Use at least two hours of lead time. The bot rejects unprocessed, public, previously scheduled or unmarked videos. Check the returned time and verify actual release in Studio. An API project may require a YouTube compliance audit. Never schedule a calibration cut.

Set CHANNEL_ENABLED=no to stop both channel and preview polling. Leave it unset for preview-only mode. Cancel existing schedules in YouTube Studio. Unset DRAFTS for reports only. Disable individual workflows under Actions to stop public tests or research.

## Local verification

Use Python 3.11+, Pillow, FFmpeg with libx264 and DejaVu fonts. Run python -m unittest -v. Install piper-tts==1.3.0 and run python -m piper.download_voices en_US-ljspeech-medium then python factory.py demo. Run in an empty working directory containing the source since generated filenames are reused. demo.py is an alternative FFmpeg flite calibration test.

## Private review before YouTube authorization

With CHANNEL_ENABLED unset, the Telegram connection workflow polls at minutes 07 and 37 UTC. Delivery may be delayed. Only the owner in the configured private chat can request /status or /preview. Multiple /preview messages in one poll produce one render. The preview uses free Gemini quota when the unbilled-project flag is set. The job never receives YouTube credentials. It consumes requests before rendering and never retries an ambiguous video send. A failed request needs a new command after investigation.

With CHANNEL_ENABLED=yes the channel workflow takes over and the preview-only commands stop. Check /status and /analytics before enabling drafts. The upload guard checks the 50 most recent uploads for matching titles or at least four matching archive URLs. This is a partial duplicate check. Confirm in Studio after interrupted uploads.

## Review evidence

The public museum-test artifact contains only the calibration cut. A push to main whose commit message starts with [render-check] also exercises a Gemini draft on the runner when the free-only flag is verified. No generated draft is uploaded by that test. The runner checks decoded video for black intervals, long silence, stream lengths and cue coverage. quality.json contains the measurements. episode.json maps each shot to its museum record and spoken line. Split captions use approximate low-energy boundaries, not word-level transcription. Review pronunciation, composition, timing and factual accuracy before release.

### Ten-pass release QC (mandatory, fail closed)

Private review uploads remain private; scheduling requires a release-evidence
package. The eleven-step distinction is intentional: upload for review, then ten
independent category inspections. Do not publish a private video if the package
is missing or incomplete. The validator is a gate, not a creative reviewer.

On the trusted workstation holding the exact uploaded render and all private
review material, run `python release_qc.py init out PRODUCER_NAME` after a private
upload produces `out/upload_receipt.json`. This creates **PENDING** checks, not
passes. Review the actual video and full audio. For every check, record a
meaningful finding and one or more relative evidence file paths with their
SHA-256 digests (e.g. `{"path":"evidence/audio.json","sha256":"..."}`). The template specifies appropriate review methods (machine measurement, source review, human listening, human viewing, platform review, editorial or independent review). Acoustic metrics do not substitute for listening, and monetization review requires platform evidence. Evidence
can be factual citations, trend measurements, actual frame/audio inspection
logs, documented license checks, or a signed listen/watch review. Only mark a
check VERIFIED once that evidence is actually inspected. For each round record
the actual reviewer, critical defect count, and evidence-supported integer
score 0–10. No invented scores, no treating unverified or inapplicable claims
as passes without documenting the actual check. Total must be 95/100 or higher,
with zero critical defects and every round PASS. QC10 must be completed by a
reviewer independent of the producer and all earlier reviewers, and bind
prior rounds through `release_qc.digest({k: report["rounds"][k] for k in
release_qc.ROUNDS if k != "QC10"})` as `prior_reviews_sha256`.

Any re-render or package change invalidates the receipt/reviews. Re-upload the
corrected render privately (subject to existing duplicate checks), and review
again. A change to any prior review invalidates QC10. No stale pass may carry
forward. Remote release metadata must match the exact uploaded package binding.
This verifier checks hashes, completeness and reviewer separation; it cannot
establish that a person's findings are truthful. Actual audible/visual and
editorial inspection remains essential. A missing or unverified check blocks.

Keep the upload receipt, final render, all evidence and release report in
private local storage. This repository and its Actions artifacts are public:
never commit or publish private QC artifacts, renders or credentials. The
existing ephemeral scheduled runner does not have protected persistence for
this package across runs; its schedule command will fail closed until a trusted
private runner has materialized the full matching package. No automatic
public release or bypass is added. The owner can still inspect private drafts.

**Packaging QC (schema 2).** QC09 must separately verify the thumbnail at a
small mobile preview size (readable, accurate and compelling, with no clipped
text); the actual title and description match the story, with no unsupported
claims or misleading clickbait; each tag is relevant, unique and not spam;
source links, footage/image/music rights and required credits are complete;
AI/reconstruction disclosures are accurate and present where applicable; and
platform upload settings, the actual selected platform thumbnail, and
monetization are reviewed. Do not infer a custom thumbnail is active from a
local JPG: inspect the actual private upload and save proof. For Shorts,
verify the selected cover/frame if a custom image is unsupported. A genuinely
inapplicable AI disclosure needs an evidence-backed finding explaining why.
The validator checks basic metadata limits and duplicates in addition to
requiring all individual packaging findings. It does not predict ranking.

For QC09 and QC10, set `platform_settings_sha256` to the output of
`release_qc.settings_digest(status)` using the actual current YouTube
`videos.list(part="snippet,status")` status for the private upload. Record
evidence of the processed private state, license, audience designation,
synthetic-media disclosure and embedding/public-stat settings. Missing,
unknown or changed settings block release; inspect and resolve on the
platform, then re-review QC09 and QC10. Reviewers must also verify the
platform thumbnail and disclosure settings with screenshot or equivalent
private evidence. A platform settings readback is not evidence of visual
thumbnail quality, and a local preview is not proof it was set on YouTube.
No platform or metadata settings are changed by the QC validator.
