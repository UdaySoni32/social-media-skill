#!/usr/bin/env python3
"""Private local memory controller for social-media-agent (stdlib only).

All user state lives strictly outside the git repository in ~/.social-media-skill/
(overrideable via SOCIAL_SKILL_HOME).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

MAX_RECOMMENDED_LINES = 150
WARN_LINES = 130


def get_memory_dir() -> Path:
    override = os.environ.get("SOCIAL_SKILL_HOME", "").strip()
    if override:
        return Path(override).expanduser().resolve()
    return (Path.home() / ".social-media-skill").resolve()


def get_templates_dir() -> Path:
    return Path(__file__).resolve().parent.parent / "assets" / "templates"


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def normalize_text(text: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"[^\w\s]", "", text.lower())).strip()


def candidate_id_for(platform: str, category: str, correction: str) -> str:
    digest = hashlib.sha256(
        f"{platform.lower()}|{category.lower()}|{normalize_text(correction)}".encode("utf-8")
    ).hexdigest()
    return f"rule_{digest[:8]}"


def read_feedback(feedback_path: Path) -> tuple[list[dict[str, Any]], list[int]]:
    entries: list[dict[str, Any]] = []
    bad_lines: list[int] = []
    if not feedback_path.exists():
        return entries, bad_lines
    with feedback_path.open("r", encoding="utf-8") as fh:
        for idx, line in enumerate(fh, start=1):
            stripped = line.strip()
            if not stripped:
                continue
            try:
                obj = json.loads(stripped)
                if isinstance(obj, dict):
                    entries.append(obj)
                else:
                    bad_lines.append(idx)
            except json.JSONDecodeError:
                bad_lines.append(idx)
    return entries, bad_lines


def write_feedback(feedback_path: Path, entries: list[dict[str, Any]]) -> None:
    feedback_path.parent.mkdir(parents=True, exist_ok=True)
    with feedback_path.open("w", encoding="utf-8") as fh:
        for entry in entries:
            fh.write(json.dumps(entry, ensure_ascii=False) + "\n")


def parse_onboarding_complete(profile_path: Path) -> bool:
    if not profile_path.exists():
        return False
    text = profile_path.read_text(encoding="utf-8")
    match = re.search(r"^\s*onboarding_complete\s*:\s*(true|false)\s*$", text, re.IGNORECASE | re.MULTILINE)
    if not match:
        return False
    return match.group(1).lower() == "true"


def count_lines(path: Path) -> int:
    if not path.exists():
        return 0
    with path.open("r", encoding="utf-8") as fh:
        return sum(1 for _ in fh)


def parse_learnings_tables(learnings_path: Path) -> tuple[list[list[str]], list[list[str]]]:
    active: list[list[str]] = []
    rollback: list[list[str]] = []
    if not learnings_path.exists():
        return active, rollback
    section: str | None = None
    for line in learnings_path.read_text(encoding="utf-8").splitlines():
        s = line.strip()
        if s.lower().startswith("## active rules"):
            section = "active"
            continue
        if s.lower().startswith("## rollback log"):
            section = "rollback"
            continue
        if s.startswith("## "):
            section = None
            continue
        if section and s.startswith("|") and s.endswith("|"):
            cells = [c.strip() for c in s.strip("|").split("|")]
            # Skip header & separator rows
            if all(re.fullmatch(r":?-+:?", c) for c in cells if c):
                continue
            if cells and cells[0].lower() == "id":
                continue
            if section == "active" and len(cells) >= 6:
                active.append(cells[:6])
            elif section == "rollback" and len(cells) >= 4:
                rollback.append(cells[:4])
    return active, rollback


def write_learnings(
    learnings_path: Path,
    active: list[list[str]],
    rollback: list[list[str]],
) -> None:
    lines = [
        "---",
        f'updated_at: "{utc_now_iso()}"',
        "---",
        "",
        "# Learned Rules & Rollback Log",
        "",
        "> Keep this file under 150 lines. Every rule here was explicitly approved by the user.",
        "",
        "## Active Rules",
        "",
        "| ID | Category | Platform | Rule | Source | Promoted At |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    for row in active:
        lines.append("| " + " | ".join(c.replace("|", "/") for c in row) + " |")
    lines.extend(
        [
            "",
            "## Rollback Log",
            "",
            "| ID | Rule | Retired At | Reason |",
            "| --- | --- | --- | --- |",
        ]
    )
    for row in rollback:
        lines.append("| " + " | ".join(c.replace("|", "/") for c in row) + " |")
    lines.append("")
    learnings_path.write_text("\n".join(lines), encoding="utf-8")


def build_proposals(entries: list[dict[str, Any]], min_occurrences: int) -> list[dict[str, Any]]:
    grouped: dict[str, dict[str, Any]] = {}
    for entry in entries:
        if entry.get("status", "open") != "open":
            continue
        platform = str(entry.get("platform", "all"))
        category = str(entry.get("category", "other"))
        correction = str(entry.get("correction", "")).strip()
        if not correction:
            continue
        cid = candidate_id_for(platform, category, correction)
        bucket = grouped.setdefault(
            cid,
            {
                "id": cid,
                "platform": platform,
                "category": category,
                "correction": correction,
                "occurrences": 0,
                "explicit_permanent": False,
                "entry_ids": [],
                "events": [],
            },
        )
        bucket["occurrences"] += 1
        if bool(entry.get("explicit_permanent")):
            bucket["explicit_permanent"] = True
        if entry.get("id"):
            bucket["entry_ids"].append(entry["id"])
        ev = entry.get("event")
        if ev and ev not in bucket["events"]:
            bucket["events"].append(ev)

    proposals = []
    for bucket in grouped.values():
        if bucket["explicit_permanent"] or bucket["occurrences"] >= min_occurrences:
            reason = "explicit_permanent" if bucket["explicit_permanent"] else f"repeated_{bucket['occurrences']}x"
            bucket["qualifies_by"] = reason
            proposals.append(bucket)
    proposals.sort(key=lambda x: (-int(x["explicit_permanent"]), -x["occurrences"], x["id"]))
    return proposals


def cmd_init(_args: argparse.Namespace) -> int:
    mem_dir = get_memory_dir()
    tmpl_dir = get_templates_dir()
    mem_dir.mkdir(parents=True, exist_ok=True)
    created: list[str] = []
    kept: list[str] = []

    for name in ("profile.md", "voice.md", "learnings.md"):
        src = tmpl_dir / name
        dst = mem_dir / name
        if dst.exists():
            kept.append(name)
        else:
            if not src.exists():
                print(f"ERROR: Missing template {src}", file=sys.stderr)
                return 1
            shutil.copyfile(src, dst)
            created.append(name)

    fb = mem_dir / "feedback.jsonl"
    if fb.exists():
        kept.append("feedback.jsonl")
    else:
        fb.write_text("", encoding="utf-8")
        created.append("feedback.jsonl")

    print(
        json.dumps(
            {"memory_dir": str(mem_dir), "created": created, "existing_kept": kept},
            indent=2,
        )
    )
    return 0


def cmd_status(_args: argparse.Namespace) -> int:
    mem_dir = get_memory_dir()
    profile_path = mem_dir / "profile.md"
    voice_path = mem_dir / "voice.md"
    learnings_path = mem_dir / "learnings.md"
    feedback_path = mem_dir / "feedback.jsonl"

    onboarding = parse_onboarding_complete(profile_path)
    entries, bad_lines = read_feedback(feedback_path)
    open_entries = sum(1 for e in entries if e.get("status", "open") == "open")
    active, rollback = parse_learnings_tables(learnings_path)

    payload = {
        "memory_dir": str(mem_dir),
        "initialized": profile_path.exists(),
        "onboarding_complete": onboarding,
        "recommended_mode": "MODE_A_ONBOARDING" if not onboarding else "MODE_B_OR_C_READY",
        "files": {
            "profile.md": {"exists": profile_path.exists(), "lines": count_lines(profile_path)},
            "voice.md": {"exists": voice_path.exists(), "lines": count_lines(voice_path)},
            "learnings.md": {"exists": learnings_path.exists(), "lines": count_lines(learnings_path)},
            "feedback.jsonl": {
                "exists": feedback_path.exists(),
                "total_entries": len(entries),
                "open_entries": open_entries,
                "malformed_lines": len(bad_lines),
            },
        },
        "active_rules": len(active),
        "rolled_back_rules": len(rollback),
    }
    print(json.dumps(payload, indent=2))
    return 0


def cmd_log(args: argparse.Namespace) -> int:
    mem_dir = get_memory_dir()
    mem_dir.mkdir(parents=True, exist_ok=True)
    fb_path = mem_dir / "feedback.jsonl"
    entries, _ = read_feedback(fb_path)
    entry_id = f"fb_{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')}_{len(entries) + 1:03d}"
    entry = {
        "id": entry_id,
        "ts": utc_now_iso(),
        "event": args.event,
        "platform": args.platform,
        "category": args.category,
        "signal": args.signal,
        "correction": args.correction.strip(),
        "explicit_permanent": bool(args.explicit_permanent),
        "status": "open",
    }
    with fb_path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(entry, ensure_ascii=False) + "\n")
    print(json.dumps(entry, indent=2))
    return 0


def cmd_propose(args: argparse.Namespace) -> int:
    mem_dir = get_memory_dir()
    entries, _ = read_feedback(mem_dir / "feedback.jsonl")
    proposals = build_proposals(entries, args.min_occurrences)
    print(
        json.dumps(
            {
                "min_occurrences": args.min_occurrences,
                "proposal_count": len(proposals),
                "proposals": proposals,
            },
            indent=2,
        )
    )
    return 0


def cmd_promote(args: argparse.Namespace) -> int:
    if not args.yes:
        print(
            "REFUSED: Promoting a rule requires explicit human approval. Re-run with --yes after confirming.",
            file=sys.stderr,
        )
        return 2

    mem_dir = get_memory_dir()
    fb_path = mem_dir / "feedback.jsonl"
    learnings_path = mem_dir / "learnings.md"
    if not learnings_path.exists():
        print("ERROR: Memory not initialized. Run `memory_ctl.py init` first.", file=sys.stderr)
        return 1

    entries, _ = read_feedback(fb_path)
    # Match either candidate rule_id or feedback entry_id
    target_proposal = None
    for prop in build_proposals(entries, min_occurrences=1):
        if prop["id"] == args.id or args.id in prop["entry_ids"]:
            target_proposal = prop
            break

    if not target_proposal:
        print(f"ERROR: No open feedback or proposal found matching id '{args.id}'.", file=sys.stderr)
        return 1

    active, rollback = parse_learnings_tables(learnings_path)
    rule_id = target_proposal["id"]
    if any(row[0] == rule_id for row in active):
        print(f"NOTE: Rule '{rule_id}' is already active.")
        return 0

    now = utc_now_iso()
    active.append(
        [
            rule_id,
            target_proposal["category"],
            target_proposal["platform"],
            target_proposal["correction"],
            target_proposal["qualifies_by"],
            now,
        ]
    )
    write_learnings(learnings_path, active, rollback)

    id_set = set(target_proposal["entry_ids"])
    for entry in entries:
        if entry.get("id") in id_set:
            entry["status"] = "promoted"
            entry["promoted_rule_id"] = rule_id
            entry["promoted_at"] = now
    write_feedback(fb_path, entries)

    line_count = count_lines(learnings_path)
    warning = f" (WARNING: learnings.md has {line_count} lines, target < {MAX_RECOMMENDED_LINES})" if line_count >= WARN_LINES else ""
    print(f"PROMOTED: {rule_id} -> {learnings_path}{warning}")
    return 0


def cmd_retire(args: argparse.Namespace) -> int:
    mem_dir = get_memory_dir()
    learnings_path = mem_dir / "learnings.md"
    if not learnings_path.exists():
        print("ERROR: learnings.md not found.", file=sys.stderr)
        return 1

    active, rollback = parse_learnings_tables(learnings_path)
    remaining: list[list[str]] = []
    retired_row: list[str] | None = None
    for row in active:
        if row[0] == args.id:
            retired_row = row
        else:
            remaining.append(row)

    if retired_row is None:
        print(f"ERROR: Active rule '{args.id}' not found.", file=sys.stderr)
        return 1

    rollback.append([retired_row[0], retired_row[3], utc_now_iso(), args.reason.strip()])
    write_learnings(learnings_path, remaining, rollback)
    print(f"RETIRED: {args.id} moved to Rollback Log ({args.reason.strip()})")
    return 0


def cmd_health(_args: argparse.Namespace) -> int:
    mem_dir = get_memory_dir()
    issues: list[str] = []
    warnings: list[str] = []

    for name in ("profile.md", "voice.md", "learnings.md", "feedback.jsonl"):
        if not (mem_dir / name).exists():
            issues.append(f"Missing {name} in {mem_dir}")

    for name in ("voice.md", "learnings.md"):
        path = mem_dir / name
        if path.exists():
            n = count_lines(path)
            if n >= MAX_RECOMMENDED_LINES:
                issues.append(f"{name} is {n} lines (must be < {MAX_RECOMMENDED_LINES})")
            elif n >= WARN_LINES:
                warnings.append(f"{name} is {n} lines (approaching limit of {MAX_RECOMMENDED_LINES})")

    _, bad_lines = read_feedback(mem_dir / "feedback.jsonl")
    if bad_lines:
        issues.append(f"feedback.jsonl has malformed JSON on line(s): {bad_lines}")

    active, _ = parse_learnings_tables(mem_dir / "learnings.md")
    seen_rules: dict[str, str] = {}
    for row in active:
        key = normalize_text(row[3])
        if key in seen_rules:
            warnings.append(f"Duplicate active rule text between {seen_rules[key]} and {row[0]}")
        else:
            seen_rules[key] = row[0]

    ok = len(issues) == 0
    print(
        json.dumps(
            {"ok": ok, "memory_dir": str(mem_dir), "issues": issues, "warnings": warnings},
            indent=2,
        )
    )
    return 0 if ok else 1


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="memory_ctl.py",
        description="Manage private local memory for social-media-agent (stdlib only).",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_init = sub.add_parser("init", help="Initialize ~/.social-media-skill/ with blank templates.")
    p_init.set_defaults(func=cmd_init)

    p_status = sub.add_parser("status", help="Show onboarding and memory status.")
    p_status.set_defaults(func=cmd_status)

    p_log = sub.add_parser("log", help="Log a user correction or preference to feedback.jsonl.")
    p_log.add_argument("--event", default="global", help="Event slug or 'global'.")
    p_log.add_argument("--platform", default="all", help="Platform (instagram, linkedin, x, youtube_shorts, all).")
    p_log.add_argument("--category", default="other", help="Category (tone, punctuation, pacing, sources, format, other).")
    p_log.add_argument("--signal", default="correction", help="Signal (correction, preference, positive, negative).")
    p_log.add_argument("--correction", required=True, help="Actionable imperative rule text.")
    p_log.add_argument("--explicit-permanent", action="store_true", help="User explicitly marked this permanent.")
    p_log.set_defaults(func=cmd_log)

    p_prop = sub.add_parser("propose", help="Propose rules eligible for promotion.")
    p_prop.add_argument("--min-occurrences", type=int, default=2, help="Repeat threshold (default: 2).")
    p_prop.set_defaults(func=cmd_propose)

    p_prom = sub.add_parser("promote", help="Promote an approved rule into learnings.md.")
    p_prom.add_argument("--id", required=True, help="Proposal rule_* ID or feedback fb_* ID.")
    p_prom.add_argument("--yes", action="store_true", help="Confirm explicit human approval.")
    p_prom.set_defaults(func=cmd_promote)

    p_ret = sub.add_parser("retire", help="Move an active rule into the Rollback Log.")
    p_ret.add_argument("--id", required=True, help="Active rule ID to retire.")
    p_ret.add_argument("--reason", required=True, help="Reason for retiring the rule.")
    p_ret.set_defaults(func=cmd_retire)

    p_health = sub.add_parser("health", help="Validate memory files, line caps, and duplicates.")
    p_health.set_defaults(func=cmd_health)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
