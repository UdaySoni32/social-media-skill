# Self-Improvement Loop Specification (Mode C)

Purpose: Turn repeated user corrections and explicit permanent preferences into durable, clean, reversible rules without polluting the public skill repository or letting memory bloat past readable limits.

## Storage Location

All files live in `$SOCIAL_SKILL_HOME` or `~/.social-media-skill/`:
- `feedback.jsonl` — Append-only structured feedback log.
- `profile.md` — Factual creator preferences & storage setup.
- `voice.md` — Tone, taboos, and per-platform formatting rules (**< 150 lines**).
- `learnings.md` — Active promoted rules + Rollback Log (**< 150 lines**).

## `feedback.jsonl` Schema

Each line is a valid JSON object:

```json
{
  "id": "fb_20261220_001",
  "ts": "2026-12-20T03:30:00+05:30",
  "event": "mumbai-dec2026",
  "platform": "linkedin",
  "category": "punctuation",
  "signal": "correction",
  "correction": "Never use apostrophes or em-dashes in LinkedIn captions.",
  "explicit_permanent": true,
  "status": "open"
}
```

Field meanings:
- `ts`: ISO-8601 timestamp.
- `event`: Kit slug or `"global"`.
- `platform`: `instagram`, `linkedin`, `youtube_shorts`, `x`, or `all`.
- `category`: `tone`, `punctuation`, `pacing`, `sources`, `format`, `captions`, `visual`, or `other`.
- `signal`: `correction`, `preference`, `positive`, or `negative`.
- `correction`: Short, actionable imperative rule (normalized for repeat detection).
- `explicit_permanent`: `true` only when the user explicitly said to always apply this going forward.
- `status`: `open`, `promoted`, or `dismissed`.

## Promotion Bar

A correction is eligible to become a permanent rule in `voice.md`, `profile.md`, or `learnings.md` **only when**:
1. `explicit_permanent` is `true`, **OR**
2. The same normalized correction + platform + category has occurred at least `2` times (`--min-occurrences 2`).

One-off, event-specific tweaks stay in `feedback.jsonl` only and never bloat long-term memory.

## Human Approval Gate

Never auto-edit `voice.md`, `profile.md`, or `learnings.md` silently during Mode B:
1. Run `python3 scripts/memory_ctl.py propose --min-occurrences 2`.
2. Show the user each proposed rule, its target file, and why it qualified (explicit permanent vs. occurrence count).
3. Wait for explicit approval.
4. Run `python3 scripts/memory_ctl.py promote --id <id> --yes`.

## Pruning & Rollback

- Keep both `voice.md` and `learnings.md` strictly **under 150 lines**.
- `python3 scripts/memory_ctl.py health` warns if either file approaches or exceeds 150 lines, or if duplicate active rules exist.
- To undo a promoted rule without losing history:
  ```bash
  python3 scripts/memory_ctl.py retire --id <rule-id> --reason "User prefers shorter openers now"
  ```
  Retiring removes the rule from **Active Rules** and records it in the **Rollback Log** table with timestamp and reason.
