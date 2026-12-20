# Sample Event Kit Walkthrough (Sanitized Example)

> This is a fictional, sanitized example showing the structure produced by `social-media-agent` in Mode B. All kits live outside the git repository under `~/social-kits/<slug>/`.

## Folder Tree

```text
~/social-kits/example-summit-2026/
├── raw/
│   ├── _low_res/                    # Quarantined <720p videos or <1000px photos
│   ├── drive_upload/                # Personal phone/camera uploads (Tier 1)
│   ├── campus_aerial.mp4            # 2026_current / third_party_yt
│   ├── keynote_hall.jpg             # 2026_current / open_license
│   └── skyline_night_4k.mp4         # evergreen_stock / royalty_free_stock
├── contact_sheets/
│   ├── sheet_images_01.jpg          # Labeled thumbnail grid of curated stills
│   └── sheet_videos_01.jpg          # Labeled thumbnail grid of video frames
├── exports/
│   ├── instagram_reel_draft.mp4     # 1080x1920, 30 fps, ~24s, H.264
│   ├── linkedin_cut_draft.mp4       # 1080x1350, 30 fps, ~42s, H.264
│   └── edit_plan.json               # Timestamps, overlays, transitions & beat cues
├── captions/
│   ├── instagram.md
│   └── linkedin.md
├── manifest.csv                     # SHA-256, dims, tier, year_tag, quarantine status
├── credits.md                       # Full attribution table & reference-only URLs
└── STATUS.md                        # Verified facts, counts, Drive state & next steps
```

## Sample `STATUS.md`

```markdown
# Kit Status: example-summit-2026

- Verified Date: 2026-10-15
- Drive Status: WAITING_FOR_DRIVE (internet assets ready; re-run curate/export after upload)
- Curated Photos: 12 (2 quarantined to raw/_low_res/)
- Curated Videos: 8 (1 tagged 2025_archive)
- Duplicates Removed (Moved to quarantine / skipped): 1
- Draft Exports:
  - exports/instagram_reel_draft.mp4 (1080x1920, 24.0s)
  - exports/linkedin_cut_draft.mp4 (1080x1350, 42.0s)
  - exports/edit_plan.json
```

## Sample `credits.md`

| File | Source Tier | Year Tag | Creator / Channel | License / Attribution | URL |
| --- | --- | --- | --- | --- | --- |
| `campus_aerial.mp4` | `third_party_yt` | `2026_current` | Example Aerials | Credit required in caption/description | `https://example.com/video/123` |
| `keynote_hall.jpg` | `open_license` | `2026_current` | Example Contributor | CC BY-SA 4.0 | `https://commons.wikimedia.org/wiki/File:Example.jpg` |
| `skyline_night_4k.mp4` | `royalty_free_stock` | `evergreen_stock` | Example Stock | Royalty-free | `https://www.pexels.com/video/000000/` |

### Reference-Only (Watermarked — Not Downloaded)
- `https://example.com/watermarked-gallery` (skipped per watermark policy)

## Sample Closing Prompt

> Quick feedback: tell me anything to tweak in tone, pacing, clip choices, or captions (and add "always" if you want it saved permanently).
