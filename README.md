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
