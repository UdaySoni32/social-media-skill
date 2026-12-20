---
name: social-media-agent
description: Self-improving social media production agent for adaptive onboarding, fact-verified event research, ranked unwatermarked media sourcing, deduplicated curation with contact sheets, draft ffmpeg video cuts, edit_plan.json, platform-native captions, credits.md, and human-approved voice/memory updates.
---

# social-media-agent

A local-first, privacy-preserving social media production skill. All user preferences, onboarding answers, voice rules, feedback logs, and learned rules live strictly outside any git repo in `~/.social-media-skill/` (or `$SOCIAL_SKILL_HOME`). All event media kits live outside any git repo in `~/social-kits/<slug>/`.

## Critical Rules

1. **Private state lives outside git.** Never write user profile data, voice rules, feedback logs, tokens, API keys, or media files into this skill repository.
2. **State check first on every run.** Always inspect local memory before choosing a mode.
3. **Human approval gates.** Pause and ask before:
   - Installing global CLI packages
   - Pushing to a remote git repository
   - Overwriting existing exports in `exports/`
   - Deleting anything inside `raw/`
   - Promoting or retiring long-term rules in `voice.md`, `profile.md`, or `learnings.md`
4. **Never fabricate facts or captions for unverified claims.** Verify event dates, lineups, exhibitors, and locations via web search.
5. **Respect licensing & watermarks.** Skip watermarked preview sites (Getty, Shutterstock, Alamy, iStock, Adobe Stock, etc.)—log reference URLs only. Tag archive media explicitly with `year_tag` (e.g., `2025_archive`).

## Step 0: State Check & Mode Routing

Determine the memory directory:
- If `SOCIAL_SKILL_HOME` is set, use it.
- Otherwise use `~/.social-media-skill/` (`%USERPROFILE%\.social-media-skill\` on Windows).

Run:
```bash
python3 scripts/memory_ctl.py status
```

Route strictly by state and request intent:

| Condition | Mode | Reference |
| --- | --- | --- |
| `profile.md` missing OR `onboarding_complete: false` | **Mode A — Onboarding Interview** | [references/interview-guide.md](references/interview-guide.md) |
| User wants to save a preference, record a correction, review proposals, promote/retire a rule, or inspect memory | **Mode C — Self-Improvement** | [references/improvement-loop.md](references/improvement-loop.md) |
| User asks to produce an event/topic kit, fetch media, build cuts, or draft captions | **Mode B — Execute** | [references/sources.md](references/sources.md), [references/platform-specs.md](references/platform-specs.md) |

> If onboarding is incomplete AND the user already supplied an event task, do **Mode A** first (skipping already-answered items). If the user is unavailable to confirm right now, gather/curate non-destructive research and media without setting `onboarding_complete: true`, and pause before locking final voice-dependent outputs.

## Mode A — Onboarding Interview

Follow [references/interview-guide.md](references/interview-guide.md):

1. Ensure local templates exist:
   ```bash
   python3 scripts/memory_ctl.py init
   ```
2. Ask **5–7 focused questions one at a time**.
   - Skip any detail the user already answered in their prompt.
   - Provide quick suggested defaults so the user can reply with a confirmation or minor tweak.
3. Summarize the collected answers in **6–10 crisp bullets** covering role/audience, platforms, deliverable scope, tone/taboos, cloud drive folder (if any), and archive/credit rules.
4. Wait for **explicit user approval**.
5. Save approved values to `~/.social-media-skill/profile.md` and `~/.social-media-skill/voice.md`, and set `onboarding_complete: true` (with `updated_at` timestamp).
6. Immediately proceed to the user's original Mode B task if one was requested.

## Mode B — Execute (Event / Topic Production)

Read `profile.md`, `voice.md`, and `learnings.md` from `$SOCIAL_SKILL_HOME` (or `~/.social-media-skill/`). Follow [references/sources.md](references/sources.md) and [references/platform-specs.md](references/platform-specs.md).

1. **Initialize the kit folder outside git:**
   ```bash
   python3 scripts/media_kit.py init --slug <event-slug> --base ~/social-kits
   ```
   Subdirectories created: `raw/`, `raw/_low_res/`, `raw/drive_upload/`, `contact_sheets/`, `exports/`, `captions/`.

2. **Fact-verify via web search:**
   - Confirm exact dates, edition number, venue, lineup/exhibitors, and what is past vs. upcoming relative to today's date.
   - Record verified facts and source URLs in `STATUS.md` or `credits.md`.

3. **Separate current-edition vs. archive media (`year_tag`):**
   - Tag every asset with its edition/year (`2026_current`, `2025_archive`, `evergreen_stock`, `campus_evergreen`).
   - Never present archive clips as current-edition footage without a visible overlay label (e.g., `2025 Archive`).

4. **Fetch ranked unwatermarked media:**
   Priority order (highest first):
   1. `personal_drive` (user uploads from Google Drive / local drop)
   2. `open_license` (Wikimedia Commons, CC0/CC-BY, Unsplash open pages)
   3. `royalty_free_stock` (Pexels / Pixabay — API key optional, direct page fallback)
   4. `official_press` / official event aftermovies & press releases
   5. `third_party_yt` (public YouTube clips via `yt-dlp`, MP4/H.264 up to 4K/1080p)

   - Skip watermarked preview domains (Getty, Shutterstock, Alamy, iStock, etc.) and log reference URLs only.
   - Skip images narrower than `1000 px` and videos below `720p` (or quarantine them).
   - For long YouTube videos (> 15 min), inspect metadata or pull short segments only instead of downloading huge full streams.

5. **Optional personal Drive merge:**
   - If the user configured a Drive folder and has not asked to skip it, check via the Google Drive plugin/MCP tool (or advise `rclone copy` for multi-GB 4K dumps).
   - Copy new files into `raw/drive_upload/` and prioritize `personal_drive` ahead of third-party assets.
   - If the folder is empty or deferred, keep internet downloads intact, mark `WAITING_FOR_DRIVE` (or `SKIPPED_DRIVE_BY_USER`) in `STATUS.md`, and note how to re-check later.

6. **Curate & build contact sheets:**
   ```bash
   python3 scripts/media_kit.py curate --dir ~/social-kits/<event-slug>
   python3 scripts/media_kit.py sheet --dir ~/social-kits/<event-slug>
   ```
   - `curate` performs SHA-256 deduplication, inspects dimensions (via Pillow/`ffprobe` when installed), quarantines `< 720p` video or `< 1000 px` photos into `raw/_low_res/`, and populates `manifest.csv`.
   - `sheet` generates labeled JPEG contact sheets in `contact_sheets/` using Pillow (or prints a clean fallback note if Pillow is missing).

7. **Build draft edits (do not overwrite existing exports without asking):**
   - Generate target platform draft MP4s (H.264, `yuv420p`, `30 fps`, AAC audio when present) with `ffmpeg` using specs in [references/platform-specs.md](references/platform-specs.md).
   - Add subtle text overlays for archive clips (e.g., `2025 Archive`) when `drawtext` is available.
   - Write `exports/edit_plan.json` capturing timestamps, clip order, source/license tags, `year_tag`, transition notes, text overlays, and beat cues for polishing in CapCut or DaVinci Resolve.

8. **Write captions, credits & status:**
   - Draft platform captions under `captions/` (e.g., `captions/instagram.md`, `captions/linkedin.md`) strictly following `voice.md` and `learnings.md`.
   - Record every asset's source URL, creator/channel, license tier, `year_tag`, and attribution requirement in `credits.md`.
   - Write `STATUS.md` summarizing verified facts, asset counts, missing/quarantined items, Drive status, and deliverable paths.

9. **Close with a 1-line feedback prompt:**
   End every Mode B run with a single line inviting tweaks, e.g.:
   > `Quick feedback: tell me anything to tweak in tone, pacing, clip choices, or captions (and add "always" if you want it saved permanently).`

## Mode C — Self-Improvement

Follow [references/improvement-loop.md](references/improvement-loop.md):

1. Log every correction or preference signal to `feedback.jsonl`:
   ```bash
   python3 scripts/memory_ctl.py log \
     --event "<event-slug>" \
     --platform "<platform>" \
     --category "<tone|punctuation|pacing|sources|format|other>" \
     --signal "<negative|positive|preference>" \
     --correction "<clear imperative rule>" \
     [--explicit-permanent]
   ```
2. Check promotion candidates:
   ```bash
   python3 scripts/memory_ctl.py propose --min-occurrences 2
   ```
   A candidate qualifies only when **either** `explicit_permanent` is true **or** the same rule/pattern occurred `>= 2` times.
3. Present candidate(s) to the user and obtain **explicit approval**.
4. Promote only after approval:
   ```bash
   python3 scripts/memory_ctl.py promote --id <id> --yes
   ```
5. Support clean rollback anytime:
   ```bash
   python3 scripts/memory_ctl.py retire --id <id> --reason "<why retired>"
   ```
6. Run health checks periodically (`python3 scripts/memory_ctl.py health`) to verify `voice.md` and `learnings.md` each stay under **150 lines**.
