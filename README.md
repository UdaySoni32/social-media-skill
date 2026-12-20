# social-media-skill

A self-improving, Agent Skills-compatible skill (`social-media-agent`) for end-to-end social media production: adaptive onboarding, fact-verified event research, ranked unwatermarked media sourcing, deduplicated curation, contact sheets, draft `ffmpeg` cuts, `edit_plan.json`, platform-native captions, attribution logs, and a human-approved self-improvement loop.

> **Privacy by design:** This repository contains zero personal data, API keys, or media. All user profile answers, voice rules, feedback logs, and learned preferences live strictly outside the repo in `~/.social-media-skill/` (override with `SOCIAL_SKILL_HOME`). Media kits live outside the repo in `~/social-kits/<slug>/`.

## Repository Layout

```text
social-media-skill/
├── README.md
├── LICENSE
├── .gitignore
├── skills/
│   └── social-media-agent/
│       ├── SKILL.md
│       ├── references/
│       │   ├── interview-guide.md
│       │   ├── sources.md
│       │   ├── platform-specs.md
│       │   └── improvement-loop.md
│       ├── assets/
│       │   └── templates/
│       │       ├── profile.md
│       │       ├── voice.md
│       │       └── learnings.md
│       └── scripts/
│           ├── memory_ctl.py
│           └── media_kit.py
└── examples/
    └── sample-event-kit.md
```

## Installation

### Option 1: GitHub CLI (`gh skill install` — preview)

> Note: `gh skill install` is currently in preview in GitHub CLI.

```bash
gh skill install <owner>/social-media-skill --skill social-media-agent
```

### Option 2: `npx skills add`

```bash
npx skills add <owner>/social-media-skill --skill social-media-agent
```

### Option 3: Manual copy (Antigravity global skill)

**macOS / Linux:**
```bash
mkdir -p ~/.gemini/config/skills
cp -r skills/social-media-agent ~/.gemini/config/skills/social-media-agent
```

**Windows (PowerShell):**
```powershell
New-Item -ItemType Directory -Force "$env:USERPROFILE\.gemini\config\skills" | Out-Null
Copy-Item -Recurse -Force ".\skills\social-media-agent" "$env:USERPROFILE\.gemini\config\skills\social-media-agent"
```

After installing, invoke `/social-media-agent` in your agent session.

## How First-Run Onboarding Works

Every time the skill runs, it checks `~/.social-media-skill/profile.md` (or `$SOCIAL_SKILL_HOME/profile.md`):

1. **Missing or `onboarding_complete: false` → Mode A (Onboarding Interview):**
   - Initializes blank templates via `scripts/memory_ctl.py init`.
   - Asks 5–7 focused questions one at a time (skipping anything already answered, offering quick defaults).
   - Summarizes your preferences in 6–10 bullets for explicit approval before setting `onboarding_complete: true`.
2. **Event / topic request → Mode B (Execute):**
   - Verifies event facts, separates current-edition media from archive footage using `year_tag`, fetches ranked unwatermarked assets, merges personal uploads if configured, curates via `scripts/media_kit.py`, builds draft `ffmpeg` edits + `edit_plan.json`, writes platform captions + `credits.md` + `STATUS.md`, and closes with a 1-line feedback prompt.
3. **Preference / correction / memory request → Mode C (Self-Improvement):**
   - Logs structured corrections to `~/.social-media-skill/feedback.jsonl`.
   - Proposes promoting rules to `voice.md`, `profile.md`, or `learnings.md` only when explicitly marked permanent or repeated at least 2 times (`--min-occurrences 2`).
   - Requires explicit human approval (`promote --id <id> --yes`) and supports rollback (`retire --id <id> --reason "..."`).

## Private Local Memory

| File | Purpose | Max Target Size |
| --- | --- | --- |
| `~/.social-media-skill/profile.md` | Role, audience, platforms, storage defaults, `onboarding_complete` flag | Concise |
| `~/.social-media-skill/voice.md` | Tone rules, taboo words/punctuation, per-platform formatting | < 150 lines |
| `~/.social-media-skill/learnings.md` | Active promoted rules + Rollback Log table | < 150 lines |
| `~/.social-media-skill/feedback.jsonl` | Append-only JSONL correction log | Rolling |

Inspect your local state anytime:

```bash
python3 skills/social-media-agent/scripts/memory_ctl.py status
python3 skills/social-media-agent/scripts/memory_ctl.py health
```

## Optional External Tools

The helper scripts use only the Python standard library by default:
- `memory_ctl.py`: Python 3 stdlib only.
- `media_kit.py`: Python 3 stdlib; optionally uses **Pillow** (image dimensions + JPEG contact sheets) and **ffprobe** (video dimensions/duration).

For full Mode B execution, the agent workflow works best with:
- `ffmpeg` & `ffprobe` (draft video cuts & metadata)
- `yt-dlp` (public video clip downloads)
- `curl` (direct open-license & stock downloads)
- `rclone` (optional, for large cloud-drive video dumps)
- Optional API keys (never committed): `PEXELS_API_KEY`, `UNSPLASH_ACCESS_KEY`, `BRAVE_API_KEY`

## Safety Gates

By design, the skill pauses for confirmation before:
- Installing global CLI packages
- Pushing to a remote git repository
- Overwriting existing exports
- Deleting anything inside `raw/`
- Promoting or retiring long-term memory rules

## Example Output

See [examples/sample-event-kit.md](examples/sample-event-kit.md) for a sanitized walkthrough of a generated event kit.

## License

[MIT](LICENSE)
