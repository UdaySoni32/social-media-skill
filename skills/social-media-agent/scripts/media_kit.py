#!/usr/bin/env python3
"""Media kit initializer, curator, and contact sheet generator for social-media-agent.

Uses Python stdlib only by default; optionally uses Pillow (image dims + JPEG contact sheets)
and ffprobe/ffmpeg (video dims, duration, and thumbnail frames).
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import shutil
import struct
import subprocess
import sys
from pathlib import Path
from typing import Any

IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".webp", ".gif", ".bmp", ".tif", ".tiff"}
VIDEO_EXTS = {".mp4", ".mov", ".mkv", ".webm", ".m4v", ".avi"}
MIN_IMAGE_WIDTH = 1000
MIN_VIDEO_HEIGHT = 720

TIER_PRIORITY = {
    "personal_drive": 1,
    "open_license": 2,
    "royalty_free_stock": 3,
    "official_press": 4,
    "third_party_yt": 5,
    "unknown": 9,
}

MANIFEST_COLUMNS = [
    "filename",
    "rel_path",
    "media_type",
    "source_tier",
    "year_tag",
    "width",
    "height",
    "duration_s",
    "size_bytes",
    "sha256",
    "status",
    "reason",
]

try:
    from PIL import Image, ImageDraw, ImageFont  # type: ignore

    HAS_PILLOW = True
except ImportError:
    HAS_PILLOW = False


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def probe_image_stdlib(path: Path) -> tuple[int | None, int | None]:
    """Minimal stdlib dimension reader for PNG, GIF, JPEG, and WEBP."""
    try:
        with path.open("rb") as fh:
            head = fh.read(32)
            if head.startswith(b"\x89PNG\r\n\x1a\n") and len(head) >= 24:
                w, h = struct.unpack(">II", head[16:24])
                return int(w), int(h)
            if head[:6] in (b"GIF87a", b"GIF89a") and len(head) >= 10:
                w, h = struct.unpack("<HH", head[6:10])
                return int(w), int(h)
            if head[:4] == b"RIFF" and head[8:12] == b"WEBP" and len(head) >= 30:
                chunk = head[12:16]
                if chunk == b"VP8X":
                    w = 1 + int.from_bytes(head[24:27], "little")
                    h = 1 + int.from_bytes(head[27:30], "little")
                    return w, h
            if head[:2] == b"\xff\xd8":
                fh.seek(2)
                while True:
                    b = fh.read(1)
                    if not b:
                        break
                    while b != b"\xff":
                        b = fh.read(1)
                        if not b:
                            return None, None
                    while b == b"\xff":
                        b = fh.read(1)
                        if not b:
                            return None, None
                    marker = b[0]
                    if marker in (0xD8, 0xD9):
                        continue
                    size_bytes = fh.read(2)
                    if len(size_bytes) < 2:
                        break
                    seg_len = struct.unpack(">H", size_bytes)[0]
                    if marker in (0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7, 0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF):
                        sof = fh.read(5)
                        if len(sof) < 5:
                            break
                        h, w = struct.unpack(">HH", sof[1:5])
                        return int(w), int(h)
                    fh.seek(max(0, seg_len - 2), 1)
    except OSError:
        return None, None
    return None, None


def probe_image(path: Path) -> tuple[int | None, int | None]:
    if HAS_PILLOW:
        try:
            with Image.open(path) as img:
                return int(img.width), int(img.height)
        except Exception:
            pass
    return probe_image_stdlib(path)


def probe_video_ffprobe(path: Path) -> tuple[int | None, int | None, float | None]:
    ffprobe = shutil.which("ffprobe")
    if not ffprobe:
        return None, None, None
    try:
        proc = subprocess.run(
            [
                ffprobe,
                "-v",
                "error",
                "-select_streams",
                "v:0",
                "-show_entries",
                "stream=width,height:format=duration",
                "-of",
                "json",
                str(path),
            ],
            capture_output=True,
            text=True,
            timeout=20,
            check=False,
        )
        if proc.returncode != 0:
            return None, None, None
        data = json.loads(proc.stdout or "{}")
        streams = data.get("streams") or []
        w = streams[0].get("width") if streams else None
        h = streams[0].get("height") if streams else None
        dur_raw = (data.get("format") or {}).get("duration")
        dur = round(float(dur_raw), 2) if dur_raw is not None else None
        return (int(w) if w else None), (int(h) if h else None), dur
    except Exception:
        return None, None, None


def load_sidecar_metadata(kit_dir: Path) -> dict[str, dict[str, Any]]:
    meta_path = kit_dir / "raw_metadata.json"
    if not meta_path.exists():
        return {}
    try:
        data = json.loads(meta_path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def infer_tier_and_year(rel_path: str, meta: dict[str, dict[str, Any]]) -> tuple[str, str]:
    norm = rel_path.replace("\\", "/")
    entry = meta.get(norm) or meta.get(Path(norm).name) or {}
    tier = str(entry.get("source_tier", "")).strip()
    year_tag = str(entry.get("year_tag", "")).strip()
    if not tier:
        if "/drive_upload/" in f"/{norm}":
            tier = "personal_drive"
        elif "wikimedia" in norm.lower() or "unsplash" in norm.lower():
            tier = "open_license"
        elif "pexels" in norm.lower() or "pixabay" in norm.lower():
            tier = "royalty_free_stock"
        elif "press" in norm.lower() or "official" in norm.lower():
            tier = "official_press"
        else:
            tier = "unknown"
    if not year_tag:
        if "2025" in norm:
            year_tag = "2025_archive"
        elif "2026" in norm:
            year_tag = "2026_current"
        else:
            year_tag = "evergreen_stock"
    return tier, year_tag


def unique_dest(folder: Path, name: str) -> Path:
    dest = folder / name
    if not dest.exists():
        return dest
    stem = Path(name).stem
    suffix = Path(name).suffix
    counter = 1
    while True:
        cand = folder / f"{stem}__{counter}{suffix}"
        if not cand.exists():
            return cand
        counter += 1


def cmd_init(args: argparse.Namespace) -> int:
    base = Path(args.base).expanduser().resolve()
    kit_dir = base / args.slug
    subdirs = [
        kit_dir / "raw",
        kit_dir / "raw" / "_low_res",
        kit_dir / "raw" / "drive_upload",
        kit_dir / "contact_sheets",
        kit_dir / "exports",
        kit_dir / "captions",
    ]
    for sd in subdirs:
        sd.mkdir(parents=True, exist_ok=True)
    manifest = kit_dir / "manifest.csv"
    if not manifest.exists():
        with manifest.open("w", encoding="utf-8", newline="") as fh:
            writer = csv.writer(fh)
            writer.writerow(MANIFEST_COLUMNS)
    print(
        json.dumps(
            {
                "kit_dir": str(kit_dir),
                "subdirs": [str(sd.relative_to(kit_dir)) for sd in subdirs],
                "manifest": str(manifest),
            },
            indent=2,
        )
    )
    return 0


def cmd_curate(args: argparse.Namespace) -> int:
    kit_dir = Path(args.dir).expanduser().resolve()
    raw_dir = kit_dir / "raw"
    quarantine_dir = raw_dir / "_low_res"
    quarantine_dir.mkdir(parents=True, exist_ok=True)
    if not raw_dir.exists():
        print(f"ERROR: {raw_dir} does not exist.", file=sys.stderr)
        return 1

    meta = load_sidecar_metadata(kit_dir)
    candidates: list[dict[str, Any]] = []
    for path in sorted(raw_dir.rglob("*")):
        if not path.is_file():
            continue
        if quarantine_dir in path.parents or path.parent == quarantine_dir:
            continue
        ext = path.suffix.lower()
        if ext in IMAGE_EXTS:
            mtype = "image"
        elif ext in VIDEO_EXTS:
            mtype = "video"
        else:
            continue
        rel = str(path.relative_to(kit_dir)).replace("\\", "/")
        tier, year_tag = infer_tier_and_year(rel, meta)
        digest = sha256_file(path)
        size = path.stat().st_size
        candidates.append(
            {
                "path": path,
                "filename": path.name,
                "rel_path": rel,
                "media_type": mtype,
                "source_tier": tier,
                "year_tag": year_tag,
                "size_bytes": size,
                "sha256": digest,
            }
        )

    # Sort so higher-priority source tiers win deduplication
    candidates.sort(key=lambda c: (TIER_PRIORITY.get(c["source_tier"], 9), c["rel_path"]))

    seen_hashes: dict[str, str] = {}
    rows: list[dict[str, Any]] = []
    stats = {"kept": 0, "quarantined_low_res": 0, "quarantined_duplicate": 0, "quarantined_empty": 0}

    for item in candidates:
        path: Path = item["path"]
        w: int | None = None
        h: int | None = None
        dur: float | None = None
        status = "kept"
        reason = ""

        if item["size_bytes"] == 0:
            status = "quarantined"
            reason = "empty_file"
            stats["quarantined_empty"] += 1
        elif item["sha256"] in seen_hashes:
            status = "quarantined"
            reason = f"duplicate_of:{seen_hashes[item['sha256']]}"
            stats["quarantined_duplicate"] += 1
        else:
            seen_hashes[item["sha256"]] = item["rel_path"]
            if item["media_type"] == "image":
                w, h = probe_image(path)
                if w is not None and w < MIN_IMAGE_WIDTH:
                    status = "quarantined"
                    reason = f"low_res_image:{w}px<{MIN_IMAGE_WIDTH}px"
                    stats["quarantined_low_res"] += 1
            else:
                w, h, dur = probe_video_ffprobe(path)
                if h is not None and h < MIN_VIDEO_HEIGHT:
                    status = "quarantined"
                    reason = f"low_res_video:{h}p<{MIN_VIDEO_HEIGHT}p"
                    stats["quarantined_low_res"] += 1

        if status == "quarantined":
            dest = unique_dest(quarantine_dir, path.name)
            shutil.move(str(path), str(dest))
            item["rel_path"] = str(dest.relative_to(kit_dir)).replace("\\", "/")
        else:
            stats["kept"] += 1

        rows.append(
            {
                "filename": item["filename"],
                "rel_path": item["rel_path"],
                "media_type": item["media_type"],
                "source_tier": item["source_tier"],
                "year_tag": item["year_tag"],
                "width": w if w is not None else "",
                "height": h if h is not None else "",
                "duration_s": dur if dur is not None else "",
                "size_bytes": item["size_bytes"],
                "sha256": item["sha256"],
                "status": status,
                "reason": reason,
            }
        )

    manifest_path = kit_dir / "manifest.csv"
    with manifest_path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=MANIFEST_COLUMNS)
        writer.writeheader()
        writer.writerows(rows)

    print(
        json.dumps(
            {
                "kit_dir": str(kit_dir),
                "manifest": str(manifest_path),
                "total_scanned": len(rows),
                "pillow_available": HAS_PILLOW,
                "ffprobe_available": shutil.which("ffprobe") is not None,
                "stats": stats,
            },
            indent=2,
        )
    )
    return 0


def extract_video_frame(video_path: Path, out_jpg: Path) -> bool:
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        return False
    proc = subprocess.run(
        [ffmpeg, "-y", "-ss", "00:00:01", "-i", str(video_path), "-frames:v", "1", "-q:v", "3", str(out_jpg)],
        capture_output=True,
        timeout=20,
        check=False,
    )
    return proc.returncode == 0 and out_jpg.exists()


def cmd_sheet(args: argparse.Namespace) -> int:
    kit_dir = Path(args.dir).expanduser().resolve()
    manifest_path = kit_dir / "manifest.csv"
    sheets_dir = kit_dir / "contact_sheets"
    sheets_dir.mkdir(parents=True, exist_ok=True)

    if not manifest_path.exists():
        print(f"ERROR: {manifest_path} not found. Run `media_kit.py curate` first.", file=sys.stderr)
        return 1

    with manifest_path.open("r", encoding="utf-8", newline="") as fh:
        kept = [r for r in csv.DictReader(fh) if r.get("status") == "kept"]

    if not HAS_PILLOW:
        index_path = sheets_dir / "INDEX.md"
        lines = [
            "# Contact Sheet Fallback Index",
            "",
            "> Pillow is not installed, so JPEG contact sheets were skipped.",
            "> Install with `pip install Pillow` and re-run `media_kit.py sheet`.",
            "",
            "| File | Type | Tier | Year Tag | Resolution | Duration |",
            "| --- | --- | --- | --- | --- | --- |",
        ]
        for r in kept:
            res = f"{r['width']}x{r['height']}" if r.get("width") and r.get("height") else "unknown"
            dur = f"{r['duration_s']}s" if r.get("duration_s") else "-"
            lines.append(
                f"| `{r['filename']}` | {r['media_type']} | `{r['source_tier']}` | `{r['year_tag']}` | {res} | {dur} |"
            )
        index_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
        print(
            json.dumps(
                {
                    "kit_dir": str(kit_dir),
                    "pillow_available": False,
                    "fallback": str(index_path),
                    "message": "Pillow not installed; wrote Markdown index instead of JPEG contact sheets.",
                    "items_indexed": len(kept),
                },
                indent=2,
            )
        )
        return 0

    cols, rows_per_sheet = 4, 4
    per_sheet = cols * rows_per_sheet
    tile_w, tile_h = 360, 220
    label_h = 44
    pad = 16
    created_sheets: list[str] = []
    temp_dir = sheets_dir / "_tmp_frames"
    temp_dir.mkdir(exist_ok=True)
    font = ImageFont.load_default()

    try:
        total_sheets = max(1, math.ceil(len(kept) / per_sheet)) if kept else 0
        for s_idx in range(total_sheets):
            batch = kept[s_idx * per_sheet : (s_idx + 1) * per_sheet]
            canvas_w = pad + cols * (tile_w + pad)
            canvas_h = pad + rows_per_sheet * (tile_h + label_h + pad)
            canvas = Image.new("RGB", (canvas_w, canvas_h), (24, 26, 32))
            draw = ImageDraw.Draw(canvas)

            for idx, r in enumerate(batch):
                row_i, col_i = divmod(idx, cols)
                x0 = pad + col_i * (tile_w + pad)
                y0 = pad + row_i * (tile_h + label_h + pad)
                media_path = kit_dir / r["rel_path"]
                thumb_loaded = False

                if r["media_type"] == "image" and media_path.exists():
                    try:
                        with Image.open(media_path) as im:
                            im = im.convert("RGB")
                            im.thumbnail((tile_w, tile_h))
                            ox = x0 + (tile_w - im.width) // 2
                            oy = y0 + (tile_h - im.height) // 2
                            canvas.paste(im, (ox, oy))
                            thumb_loaded = True
                    except Exception:
                        pass
                elif r["media_type"] == "video" and media_path.exists():
                    tmp_jpg = temp_dir / f"frame_{s_idx}_{idx}.jpg"
                    if extract_video_frame(media_path, tmp_jpg):
                        try:
                            with Image.open(tmp_jpg) as im:
                                im = im.convert("RGB")
                                im.thumbnail((tile_w, tile_h))
                                ox = x0 + (tile_w - im.width) // 2
                                oy = y0 + (tile_h - im.height) // 2
                                canvas.paste(im, (ox, oy))
                                thumb_loaded = True
                        except Exception:
                            pass

                if not thumb_loaded:
                    draw.rectangle([x0, y0, x0 + tile_w, y0 + tile_h], fill=(44, 48, 58), outline=(90, 96, 112))
                    draw.text((x0 + 16, y0 + tile_h // 2 - 8), f"[{r['media_type'].upper()}]", fill=(200, 206, 218), font=font)

                name_short = r["filename"][:38]
                res_txt = f"{r['width']}x{r['height']}" if r.get("width") and r.get("height") else "dim?"
                meta_txt = f"{r['year_tag']} | {res_txt} | {r['source_tier']}"[:46]
                draw.text((x0 + 4, y0 + tile_h + 6), name_short, fill=(240, 242, 246), font=font)
                draw.text((x0 + 4, y0 + tile_h + 24), meta_txt, fill=(160, 170, 186), font=font)

            out_path = sheets_dir / f"contact_sheet_{s_idx + 1:02d}.jpg"
            canvas.save(out_path, "JPEG", quality=88)
            created_sheets.append(str(out_path))
    finally:
        shutil.rmtree(temp_dir, ignore_errors=True)

    print(
        json.dumps(
            {
                "kit_dir": str(kit_dir),
                "pillow_available": True,
                "sheets_created": created_sheets,
                "items_included": len(kept),
            },
            indent=2,
        )
    )
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="media_kit.py",
        description="Initialize, curate, and build contact sheets for social-media-agent kits.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_init = sub.add_parser("init", help="Create event kit folders outside git.")
    p_init.add_argument("--slug", required=True, help="Event kit slug (e.g. mumbai-dec2026).")
    p_init.add_argument("--base", default="~/social-kits", help="Base directory (default: ~/social-kits).")
    p_init.set_defaults(func=cmd_init)

    p_cur = sub.add_parser("curate", help="SHA-256 dedupe, resolution check, quarantine low-res, write manifest.csv.")
    p_cur.add_argument("--dir", required=True, help="Path to event kit directory.")
    p_cur.set_defaults(func=cmd_curate)

    p_sheet = sub.add_parser("sheet", help="Build labeled JPEG contact sheets (Pillow optional).")
    p_sheet.add_argument("--dir", required=True, help="Path to event kit directory.")
    p_sheet.set_defaults(func=cmd_sheet)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
